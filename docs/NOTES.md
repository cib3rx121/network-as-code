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

I installed containerlab, wrote the topology, configured and tested the link and fixed the problems above,
with hints from the assistant. The assistant explained the concepts and wrote the README and these notes.
