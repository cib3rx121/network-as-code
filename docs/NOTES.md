# Notes

## Step 0: containerlab and first lab (in progress)

### What I did
- Checked the machine: Ubuntu 26.04 on WSL2, 12 CPUs, 7.6 GiB of RAM visible to WSL, native Docker Engine.
- Installed containerlab 0.83.0 from its apt repository.
- Created the Git repository.

### What I learned
- containerlab describes a network lab in a YAML file and runs each node as a container.
- In spine-leaf, a leaf is roughly the access layer and a spine roughly the core, with no distribution layer. Every leaf connects to every spine, spines are not connected to each other, and those links are routed (no STP).
- Cloud providers use this kind of design underneath, but as a cloud customer you work with virtual networks.
- The containerlab apt repository is added with `trusted=yes`, so package signatures are not verified. Acceptable in a lab, not in production.

### What went wrong
- I started on the topology file before understanding which network I was building and what spine-leaf means. Design comes first.
- RAM may be too short for all 6 nodes. To be measured once nodes are running.
