#!/usr/bin/env python3
"""Checks the spine-leaf fabric: data, BGP sessions, reachability and idempotency.

Usage: python3 tests/check_fabric.py [path-to-ansible-folder]

Exit code 0 if every check passes, 1 otherwise, so a CI job can use it directly.
"""
import base64
import json
import os
import re
import ssl
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import yaml

ANSIBLE_DIR = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent.parent / "ansible")
NODES = ["spine1", "spine2", "leaf1", "leaf2"]

# A freshly deployed lab needs time: BGP sessions and routes appear some seconds after the
# configuration is applied. Checks 2 and 3 retry for up to this many seconds (0 = try once).
WAIT_SECONDS = int(os.environ.get("WAIT_SECONDS", "180"))

results = []  # (passed, description)


def check(passed, description):
    results.append((passed, description))
    print(("PASS  " if passed else "FAIL  ") + description)


def eventually(measure):
    """Call measure() until it returns (True, detail) or WAIT_SECONDS have passed."""
    deadline = time.monotonic() + WAIT_SECONDS
    while True:
        ok, detail = measure()
        if ok or time.monotonic() >= deadline:
            return ok, detail
        time.sleep(5)


def load(path):
    return yaml.safe_load((ANSIBLE_DIR / path).read_text())


inventory = load("inventory.yml")["all"]["children"]
hosts = {n: h for group in inventory.values() for n, h in group["hosts"].items()}
creds = load("group_vars/all.yml")
host_vars = {n: load(f"host_vars/{n}.yml") for n in NODES}


def rpc(node, method, params):
    """Send one JSON-RPC request to a node and return its 'result' list."""
    url = f"https://{hosts[node]['ansible_host']}/jsonrpc"
    token = base64.b64encode(f"{creds['ansible_user']}:{creds['ansible_password']}".encode()).decode()
    request = urllib.request.Request(
        url,
        data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Basic {token}"},
    )
    context = ssl.create_default_context()
    context.check_hostname = False  # self-signed lab certificates
    context.verify_mode = ssl.CERT_NONE
    with urllib.request.urlopen(request, timeout=20, context=context) as response:
        reply = json.load(response)
    if "error" in reply:
        raise RuntimeError(reply["error"]["message"])
    return reply["result"]


def ip_of(interface):
    return interface["ip"].split("/")[0]


# 1. Data: both ends of every link agree on addresses and AS numbers
for node, data in host_vars.items():
    for iface in data["interfaces"]:
        other = host_vars[iface["neighbor"]]
        back = [j for j in other["interfaces"] if ip_of(j) == iface["peer_ip"]]
        ok = (
            len(back) == 1
            and back[0]["neighbor"] == node
            and back[0]["peer_ip"] == ip_of(iface)
            and other["asn"] == iface["peer_as"]
            and back[0]["peer_as"] == data["asn"]
        )
        check(ok, f"data: {node} {iface['name']} agrees with {iface['neighbor']}")

addresses = [ip_of({"ip": d["loopback"]}) for d in host_vars.values()]
addresses += [ip_of(i) for d in host_vars.values() for i in d["interfaces"]]
check(len(addresses) == len(set(addresses)), "data: no address is used twice")

# 2. BGP: every session is established
for node, data in host_vars.items():
    for iface in data["interfaces"]:
        peer = iface["peer_ip"]

        def session_state(node=node, peer=peer):
            try:
                state = rpc(node, "get", {"commands": [{
                    "path": f"/network-instance[name=default]/protocols/bgp/neighbor[peer-address={peer}]/session-state",
                    "datastore": "state",
                }]})[0]
            except Exception as error:  # node unreachable, no such neighbour...
                state = f"error: {error}"
            return state == "established", state

        ok, state = eventually(session_state)
        check(ok, f"bgp: {node} to {peer} is {state}")

# 3. Reachability: every leaf reaches the loopback of every other node
for source in ("leaf1", "leaf2"):
    for target in NODES:
        if target == source:
            continue
        address = ip_of({"ip": host_vars[target]["loopback"]})

        def ping(source=source, address=address):
            try:
                output = rpc(source, "cli", {
                    "commands": [f"ping {address} network-instance default -c 3"],
                    "output-format": "text",
                })[0]
                loss = re.search(r"(\d+)% packet loss", output)
                return bool(loss) and loss.group(1) == "0", f"{loss.group(1)}% loss" if loss else "no answer"
            except Exception as error:
                return False, f"error: {error}"

        ok, detail = eventually(ping)
        check(ok, f"reachability: {source} to loopback of {target} ({address}): {detail}")

# 6. Idempotency: a dry run of the playbook must change nothing
run = subprocess.run(
    ["ansible-playbook", "apply.yml", "--check"],
    cwd=ANSIBLE_DIR, capture_output=True, text=True,
)
changed = [int(c) for c in re.findall(r"changed=(\d+)", run.stdout)]
check(
    run.returncode == 0 and len(changed) == len(NODES) and sum(changed) == 0,
    f"idempotency: dry run of the playbook reports changed={sum(changed)} on {len(changed)} nodes",
)

failed = [d for ok, d in results if not ok]
print(f"\n{len(results) - len(failed)} passed, {len(failed)} failed")
sys.exit(1 if failed else 0)
