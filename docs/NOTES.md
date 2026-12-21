# Learning Log

**English** | [Português](NOTES.pt.md)

Notes on each step of the project: what I did, what I learned and the problems I ran into.

## Step 0: containerlab and the first lab (in progress)

Environment: Windows with WSL2, Ubuntu 26.04 LTS, systemd enabled, 12 CPUs, 7.6 GiB of RAM visible to
WSL, native Docker Engine.

### What I did

1. Checked that the machine can run SR Linux (x86_64 with the `ssse3` CPU instruction).
2. Installed containerlab 0.83.0 from its apt repository.
3. Created the Git repository and published it on GitHub with `gh`.

### What I learned

containerlab reads a YAML file that lists nodes and links, runs each node as a container and wires them
together.

In a spine-leaf network a leaf is roughly the access layer and a spine roughly the core, with no
distribution layer in between. Every leaf connects to every spine, spines do not connect to each other,
and those links are routed, so there is no spanning tree. Cloud providers build on designs like this, but
a cloud customer only works with the virtual networks on top.

The containerlab apt repository is added with `trusted=yes`, which turns off package signature checks.
That is acceptable in a lab, not in production.

### Problems

I started on the topology file before I understood which network I was building or what spine-leaf
means. Design comes first.

RAM may be too short for all six nodes. To be measured once nodes are running.

### Who did what

I installed containerlab and created the repository. The assistant explained spine-leaf and wrote the
README and these notes.
