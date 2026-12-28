# Learning Log

**English** | [Português](NOTES.pt.md)

Notes on each step of the project: what I did, what I learned and the problems I ran into.

## Step 0: containerlab and the first lab

Environment: Windows with WSL2, Ubuntu 26.04 LTS, systemd enabled, 12 CPUs, 7.6 GiB of RAM visible to
WSL, native Docker Engine.

### What I did

1. Checked that the machine can run SR Linux (x86_64 with the `ssse3` CPU instruction).
2. Installed containerlab 0.83.0 from its apt repository.
3. Created the Git repository and published it on GitHub with `gh`.
4. Wrote `lab.clab.yml`: two SR Linux nodes (`spine1`, `leaf1`, image `26.7.2`) and one link between
   their `e1-1` ports.
5. Deployed it with `containerlab deploy` and opened the SR Linux CLI with `docker exec -it <node> sr_cli`.
6. Configured `172.16.0.0/30` on the link by hand (`.1` on spine1, `.2` on leaf1) and pinged across it.
   The commands are saved in `notes/cli-spine1.txt`.

### What I learned

containerlab reads a YAML file that lists nodes and links, runs each node as a container and wires them
together.

In a spine-leaf network a leaf is roughly the access layer and a spine roughly the core, with no
distribution layer in between. Every leaf connects to every spine, spines do not connect to each other,
and those links are routed, so there is no spanning tree. Cloud providers build on designs like this, but
a cloud customer only works with the virtual networks on top.

On SR Linux an IP address needs three things:

- an interface (`ethernet-1/1`) for the physical part;
- a subinterface (`ethernet-1/1.0`) that holds the IPv4 address;
- a network-instance (`default`) that the subinterface belongs to. A network-instance is a VRF, a
  separate routing table. `default` is the global one, and the management port lives in `mgmt`.

The CLI uses a candidate configuration: `enter candidate`, `set`, `diff`, then `commit now`. Nothing
changes on the node until the commit. `show` commands read the running configuration, not the candidate.

On a point-to-point link a /31 works too (RFC 3021), saving two addresses per link. I used a /30 here.
Private IPv4 ranges are 10.0.0.0/8, 172.16.0.0/12 (172.16 to 172.31) and 192.168.0.0/16.

The containerlab apt repository is added with `trusted=yes`, which turns off package signature checks.
That is acceptable in a lab, not in production.

Memory: two SR Linux nodes took about 3.5 GiB, roughly 1.7 GiB each, so six nodes would need around 12 GiB.

### Problems

- I started on the topology file before I understood which network I was building or what spine-leaf
  means. Design comes first.
- My first topology had two spines, but spines do not link to each other. One became `leaf1`.
- A space inside a link endpoint (`"spine1: e1-1"`) is part of the interface name and breaks it.
- After my PC restarted, the link between the nodes was gone: `ethernet-1/1` showed `lower-layer-down`.
  containerlab only creates the links at deploy time, so a lab does not survive a restart. Fixed with
  `containerlab deploy -t lab.clab.yml --reconfigure`, which also discards the configuration.
- The subinterface stayed down with `no-ip-config` although the address was there, because the IPv4
  `admin-state` is `disable` by default. `info detail` showed it. The path is
  `subinterface 0 ipv4 admin-state enable`: the order of the words in a `set` matters.
- A typo (`defautl`) in the network-instance name created a second instance instead of an error, and the
  commit failed with "2 present but requires at most 1". I fixed it with `delete` in the same candidate.

### Decision

Configuring by hand is slow and a restart erases it. I will configure only this first cable by hand and
move on to YAML data, Ansible and Jinja2 templates for the underlay and BGP, instead of doing BGP by hand
first. The saved commands will guide the templates.

### Who did what

Joint work: the assistant acted as tutor and co-worker. I made the decisions and reviewed and ran everything.

## Step 1: Addressing plan, Ansible data, template and playbook

Environment: the same machine, with the WSL2 memory limit raised to run four SR Linux nodes
(`memory=12884901888` (12 GiB) in `%UserProfile%\.wslconfig`).

### What I did

1. Wrote the addressing plan in `docs/ADDRESSING.md`: links in `172.16.4.0/24` as /30, loopbacks in
   `172.16.5.0/24` as /32, and rules for numbering the links, the ports and the loopbacks.
2. Changed the topology to 2 spines and 2 leaves with 4 links, and checked the cabling with LLDP
   (`show system lldp neighbor`).
3. Wrote `ansible/inventory.yml` (groups `spines` and `leaves`, with `ansible_host` pointing to the
   container names) and `ansible/group_vars/all.yml` with the connection variables.
4. Wrote `ansible/host_vars/leaf1.yml` (loopback and a list of interfaces). The files for the other three
   nodes follow the same format.
5. Chose the `nokia.srlinux.config` module over CLI commands, and the assistant wrote the template
   `templates/srlinux.j2` and the playbook `apply.yml` from that decision.
6. Validated the generated configuration against each node with the JSON-RPC `validate` method, ran the
   playbook with `--check --diff`, and then applied it twice.

### What I learned

- An Ansible inventory has groups and hosts. Variables that are the same for everyone go in
  `group_vars/all.yml`, and the ones that differ go in `host_vars/<node>.yml`.
- `ansible_connection` is the channel (here an HTTPS API) and `ansible_network_os` is the kind of device at
  the other end. Switches cannot run Python, so Ansible does not use SSH for them.
- The API authenticates with user and password. SSH keys do not apply to it.
- A Jinja2 loop runs once per item of a list from the node's own variables, so the same template gives a
  different result for each node.
- `nokia.srlinux.config` takes path and value pairs. The documentation says the `cli` module can configure
  too, but is not idempotent. A second run of my playbook reported `changed=0` on all four nodes, the first
  had `changed=1`.
- `--check` shows what would change without changing it.
- A /30 uses two addresses of four, a /31 works on point-to-point links (RFC 3021), and loopbacks give a node
  an address that does not depend on any single link.
- The four links answer ping, but a leaf cannot reach the loopback of the other leaf yet. That needs routing.

### Problems

- Galaxy was down (HTTP 503) when I tried, so `ansible-galaxy collection install nokia.srlinux` failed. I
  installed the collection from its Git repository at tag `v1.1.1` with `--no-deps`, after checking that the
  organisation (`nokia-steward`) describes itself as Nokia's open source steward and that Nokia's own
  documentation links to it. The dependencies `ansible.netcommon` and `ansible.utils` come bundled with
  the `ansible` package. The collection reports version 1.1.0 although the tag is `v1.1.1`.
- After a restart of WSL the lab lost its links and the container names disappeared from `/etc/hosts`.
  containerlab creates both at deploy time, so I run `containerlab deploy -t lab.clab.yml --reconfigure`.
- Four nodes did not fit in the default WSL2 memory, so I raised the limit.
- On SR Linux the IPv4 `admin-state` of a subinterface is disabled by default. The first version of
  the comment in `group_vars/all.yml` said SSH keys were an option, which is wrong for the API connection.
  I fixed the comment.

### Who did what

Joint work: the assistant acted as tutor and co-worker. I made the decisions and reviewed and ran everything.

## Step 2: eBGP underlay

### What I did

1. Decided on eBGP between each leaf and each spine, one session per link: both spines in AS 65000, leaf1
   in 65001 and leaf2 in 65002 (written in `docs/ADDRESSING.md`).
2. Decided that each node advertises only its own loopback.
3. Added `asn` to each `host_vars` file and, for each interface, `peer_ip` and `peer_as`. A script checked
   that the two ends of every link agree on addresses and AS numbers.
4. Added the routing policy and the BGP configuration to `templates/srlinux.j2`, and tested the generated
   configuration on every node with the `validate` method before applying it.
5. Applied it with the playbook and checked the sessions, the advertised routes and a ping between every pair
   of loopbacks.

### What I learned

- eBGP means each side has a different AS. In a fabric, one session per link with eBGP needs no other
  routing protocol underneath.
- On SR Linux, BGP advertises nothing without a policy: `export-reject-all: true` plus a policy that accepts
  a prefix-set of loopbacks.
- A session in `active` state is still trying to connect. It reached `established` a little after the apply.
- `update` only adds what is missing. When I changed the prefix-set, the old entry stayed, so a leaf kept
  advertising every loopback. The `replace` operation makes the template the complete truth for that part of
  the configuration. I checked it on leaf1 first: the dry run showed only the old prefix being removed, the
  BGP sessions did not drop and a second run changed nothing.
- A Jinja2 condition (`{% if 'spines' in group_names %}`) lets one template give spines and leaves a
  different prefix-set.
- The two spines cannot ping each other's loopback. They share AS 65000, so a route that carries that AS is
  rejected as a loop. This is a consequence of the design and does not affect traffic between leaves.

### Problems

- My first policy matched every loopback on every node, so the leaves advertised the other nodes' loopbacks
  too. It was harmless because the spines rejected them as loops, but it went against the decision to
  advertise only the node's own loopback. The `Tx` counters of the leaves showed it, and I fixed the template.
- The first fix did not work because of the `update` behaviour above. Looking at the prefix-set running on the
  node showed both entries.

### Who did what

Joint work: the assistant acted as tutor and co-worker. I made the decisions and reviewed and ran everything.

## Step 3: Automated checks and CI

### What I did

1. Chose what to check: the data, the BGP sessions, reachability between the nodes and idempotency. I left
   resilience (taking a spine down) for later.
2. Wrote `tests/check_fabric.py`. It reads the same YAML files as Ansible, asks every node for its state
   through the JSON-RPC API, and exits with an error if any check fails.
3. Ran the checks against a copy of the files with a wrong AS number and a node that does not exist, to be sure
   they fail when they should.
4. Added `ansible/requirements.yml` to pin the collection, and the workflow `.github/workflows/ci.yml`.
5. Pushed it. The workflow built the lab on a clean GitHub machine and all 24 checks passed in 3 min 20 s.

### What I learned

- A check that never fails proves nothing, so a check is worth trying against something deliberately broken.
- The exit code is what makes a script usable in CI: 0 if everything passed, 1 otherwise.
- A fresh lab needs time: BGP sessions and routes appear some seconds after the configuration is applied, so
  the checks retry for up to three minutes. The workflow also waits until every node answers on the API.
- Cleaning up with `if: always()` destroys the lab even when a step fails, and `if: failure()` prints the BGP
  state of every node to help find out why.
- The run on a machine with nothing installed is the real proof that the project can be reproduced: it
  builds the lab, applies the configuration with `replace` and passes every check.
- The `ansible` package bundles the collections the SR Linux collection depends on, so `--no-deps` avoids
  depending on Ansible Galaxy being up, which it was not for a while.

### Problems

- Nothing failed in the first CI run, but I could not know that beforehand: I could not test the workflow
  outside GitHub.
- The two spines cannot ping each other's loopback because they share an AS, so I left that out of the checks.

### Who did what

Joint work: the assistant acted as tutor and co-worker. I made the decisions and reviewed and ran everything.

## Step 4: Resilience check

### What I did

1. Looked at how leaf1 sees the loopback of leaf2: two BGP paths, one per spine, but only one is used.
2. Decided to cause the failure through the API, by disabling the interfaces of a spine, instead of stopping
   its container.
3. Added `--resilience` to `tests/check_fabric.py`. For each spine in turn it disables the spine's interfaces,
   checks that the BGP sessions to it go down and that the leaves still reach each other's loopback, then
   enables the interfaces again and checks that the sessions and the reachability come back.
4. Ran it on the lab (40 checks passed in about two minutes), and then took both spines down at once to see
   that the leaves really lose each other: 100% packet loss. After enabling the interfaces again, the 24
   normal checks passed.
5. Made the CI run the resilience checks too.

### What I learned

- Having two BGP paths is not the same as using both. Without multipath, BGP uses the best path and keeps the
  other as a spare. When a spine fails, the spare becomes the best path, so traffic keeps flowing.
- A failure test has to clean up after itself. The spine is brought back in a `finally` block, so the lab is
  not left broken if a check fails in the middle.
- A check that passes proves little until you have seen it fail: with both spines down, the leaves cannot
  reach each other.
- After a failure the checks wait for the new state (sessions down, then up again) instead of assuming it.

### Problems

- Enabling multipath would make the leaves use both spines at once. It is not enabled yet, so the README
  should not suggest that the two paths share the traffic. This is a possible improvement.

### Who did what

Joint work: the assistant acted as tutor and co-worker. I made the decisions and reviewed and ran everything.

## Step 5: Telemetry with gNMI, Prometheus and Grafana

### What I did

1. Decided that the monitoring stack runs inside the lab, as extra nodes of `lab.clab.yml`, so one `deploy` starts
   everything and the CI can do the same.
2. Fixed the management addresses of the nodes (`mgmt-ipv4`) and wrote them in `docs/ADDRESSING.md`.
3. Chose what to monitor (interface state and traffic, BGP sessions and prefixes, CPU and memory) and read each
   path from a node through the API before using it.
4. Wrote `monitoring/gnmic.yml`, `monitoring/prometheus.yml` and the Grafana files: the data source, the
   dashboard provider and the "Spine-leaf fabric overview" dashboard with 16 panels.
5. Added four telemetry checks to `tests/check_fabric.py`, and tried them against a copy with a wrong Prometheus
   address to see that they fail.

### What I learned

- gNMI is a subscription: instead of asking every N seconds, the node sends the values. gnmic is the client that
  subscribes and exposes the data to Prometheus.
- Prometheus only stores numbers, so a state such as `established` has to become `1` (and the other states `0`)
  before it can be drawn. gnmic does it with processors.
- The path proposed for CPU and memory (`/platform/control-plane`) did not exist. The right one is
  `/platform/control[slot=A]`. Checking a path on the node first avoided a broken subscription.
- The containers of the lab cannot reach the nodes by the names that work on the host (`/etc/hosts`), so the
  nodes got fixed addresses instead of DHCP ones.
- The raw metric names are very long, so Prometheus shortens them with `metric_relabel_configs`.
- The telemetry confirmed something the tests had shown before: each leaf sends one prefix, its own loopback.
  Now a check asks Prometheus for it.
- Grafana loads the data source and the dashboard from files, so the monitoring is as reproducible as the rest.

### Problems

- The raw metric names, and the wrong platform path, as above.
- Memory is tight: about 9 GiB of the 11 given to WSL are used with the nodes and the monitoring running.
- The dashboard was checked by loading it and running its queries; its appearance was reviewed in the browser.
- The Grafana password is the lab default (`admin`), with the port published on `127.0.0.1` only.
- The CI run with the monitoring containers is not confirmed yet.

### Who did what

Joint work: the assistant acted as tutor and co-worker. I made the decisions and reviewed and ran everything.
