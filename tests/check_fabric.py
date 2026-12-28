#!/usr/bin/env python3
"""Checks the spine-leaf fabric.

Usage:
    python3 tests/check_fabric.py [path-to-ansible-folder]
    python3 tests/check_fabric.py --resilience [path-to-ansible-folder]

Without options it checks data, BGP sessions, reachability, idempotency and telemetry.
With --resilience it also takes each spine down in turn (by disabling its interfaces) and checks that
the leaves still reach each other, then brings the spine back. That one is disruptive, so it is opt-in.

Exit code 0 if every check passes, 1 otherwise, so a CI job can use it directly.
"""
import argparse
import base64
import json
import os
import re
import ssl
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import yaml

parser = argparse.ArgumentParser()
parser.add_argument("ansible_dir", nargs="?", default=Path(__file__).parent.parent / "ansible")
parser.add_argument("--resilience", action="store_true", help="also take each spine down in turn")
args = parser.parse_args()

ANSIBLE_DIR = Path(args.ansible_dir)
NODES = ["spine1", "spine2", "leaf1", "leaf2"]

# A freshly deployed lab needs time: BGP sessions and routes appear some seconds after the
# configuration is applied. Waiting checks retry for up to this many seconds (0 = try once).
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


def prometheus_value(expression):
    """Ask Prometheus for a single number (None if there is no data yet)."""
    topology = yaml.safe_load((ANSIBLE_DIR.parent / "lab.clab.yml").read_text())
    address = topology["topology"]["nodes"]["prometheus"]["mgmt-ipv4"]
    url = f"http://{address}:9090/api/v1/query?" + urllib.parse.urlencode({"query": expression})
    try:
        with urllib.request.urlopen(url, timeout=20) as response:
            result = json.load(response)["data"]["result"]
        return float(result[0]["value"][1]) if result else None
    except Exception:
        return None


def ip_of(interface):
    return interface["ip"].split("/")[0]


def loopback_of(node):
    return ip_of({"ip": host_vars[node]["loopback"]})


def bgp_state(node, peer):
    """Return the BGP session state of node towards peer, or an error text."""
    try:
        return rpc(node, "get", {"commands": [{
            "path": f"/network-instance[name=default]/protocols/bgp/neighbor[peer-address={peer}]/session-state",
            "datastore": "state",
        }]})[0]
    except Exception as error:  # node unreachable, no such neighbour...
        return f"error: {error}"


def ping(source, address):
    """Ping address from source. Return (True if there was no loss, description)."""
    try:
        output = rpc(source, "cli", {
            "commands": [f"ping {address} network-instance default -c 3"],
            "output-format": "text",
        })[0]
        loss = re.search(r"(\d+)% packet loss", output)
        return bool(loss) and loss.group(1) == "0", f"{loss.group(1)}% loss" if loss else "no answer"
    except Exception as error:
        return False, f"error: {error}"


def leaves_reach_each_other(description):
    """Check that every leaf reaches the loopback of every other leaf."""
    for source in ("leaf1", "leaf2"):
        for target in ("leaf1", "leaf2"):
            if target != source:
                ok, detail = eventually(lambda: ping(source, loopback_of(target)))
                check(ok, f"{description}: {source} to loopback of {target}: {detail}")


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

addresses = [loopback_of(n) for n in NODES]
addresses += [ip_of(i) for d in host_vars.values() for i in d["interfaces"]]
check(len(addresses) == len(set(addresses)), "data: no address is used twice")

# 2. BGP: every session is established
for node, data in host_vars.items():
    for iface in data["interfaces"]:
        peer = iface["peer_ip"]
        ok, state = eventually(lambda: (bgp_state(node, peer) == "established", bgp_state(node, peer)))
        check(ok, f"bgp: {node} to {peer} is {state}")

# 3. Reachability: every leaf reaches the loopback of every other node
for source in ("leaf1", "leaf2"):
    for target in NODES:
        if target != source:
            ok, detail = eventually(lambda: ping(source, loopback_of(target)))
            check(ok, f"reachability: {source} to loopback of {target} ({loopback_of(target)}): {detail}")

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

# 4. Telemetry: what Prometheus has collected over gNMI matches the real state of the network
for expression, expected, description in (
    ('count(up{job="gnmic"} == 1)', 1, "gnmic is being scraped"),
    ("count(count by (source) (srl_memory_utilization))", 4, "all 4 nodes report"),
    ("sum(srl_bgp_neighbor_session_state)", 8, "all 8 BGP sessions are established"),
    ('max(srl_bgp_neighbor_sent_routes{source=~"leaf.*"})', 1, "each leaf advertises only its own loopback"),
):
    ok, value = eventually(lambda: (prometheus_value(expression) == expected, prometheus_value(expression)))
    check(ok, f"telemetry: {description} (expected {expected}, got {value})")


# 5. Resilience: with either spine down, the leaves still reach each other
def set_spine_interfaces(spine, state):
    """Enable or disable every fabric interface of a spine, through the API."""
    rpc(spine, "set", {"commands": [
        {"action": "update", "path": f"/interface[name={i['name']}]/admin-state", "value": state}
        for i in host_vars[spine]["interfaces"]
    ]})


if args.resilience:
    for spine in ("spine1", "spine2"):
        others = {n: [i for i in host_vars[n]["interfaces"] if i["neighbor"] == spine] for n in ("leaf1", "leaf2")}
        try:
            set_spine_interfaces(spine, "disable")
            for leaf, ifaces in others.items():
                peer = ifaces[0]["peer_ip"] if ifaces else None
                ok, state = eventually(lambda: (bgp_state(leaf, peer) != "established", bgp_state(leaf, peer)))
                check(ok, f"resilience: with {spine} down, the session {leaf} to {spine} is {state}")
            leaves_reach_each_other(f"resilience: with {spine} down")
        finally:
            set_spine_interfaces(spine, "enable")  # always put the spine back, even if a check broke

        for leaf, ifaces in others.items():
            peer = ifaces[0]["peer_ip"]
            ok, state = eventually(lambda: (bgp_state(leaf, peer) == "established", bgp_state(leaf, peer)))
            check(ok, f"resilience: after {spine} is back, the session {leaf} to {spine} is {state}")
        leaves_reach_each_other(f"resilience: after {spine} is back")

failed = [d for ok, d in results if not ok]
print(f"\n{len(results) - len(failed)} passed, {len(failed)} failed")
sys.exit(1 if failed else 0)
