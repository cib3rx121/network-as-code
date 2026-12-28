# Addressing plan

Topology: 2 spines, 2 leaves, 4 links (every leaf connects to both spines), one loopback per node.

## Rules

1. Leaf-spine links use the block `172.16.4.0/24` (private range).
2. Each link is a /30 (two usable addresses), as in step 0.
3. Links are numbered by spine, then by leaf: the first two /30 go to the spine1 downlinks, the last two to the spine2 downlinks.
4. In every link the spine gets the lower usable address and the leaf the higher one (for 172.16.4.0/30: spine .1, leaf .2).
5. Loopbacks use the block `172.16.5.0/24`, one /32 per node.
6. Loopback addresses are numbered in order, spines first: spine1 172.16.5.1/32, spine2 172.16.5.2/32, leaf1 172.16.5.3/32, leaf2 172.16.5.4/32.
7. Ports: on a spine, `e1-1` goes to leaf1 and `e1-2` to leaf2. On a leaf, `e1-1` goes to spine1 and `e1-2` to spine2.

## Links

| Link | Spine port | Leaf port | Network | Spine IP | Leaf IP |
|---|---|---|---|---|---|
| spine1 - leaf1 | spine1:e1-1 | leaf1:e1-1 | 172.16.4.0/30 | 172.16.4.1 | 172.16.4.2 |
| spine1 - leaf2 | spine1:e1-2 | leaf2:e1-1 | 172.16.4.4/30 | 172.16.4.5 | 172.16.4.6 |
| spine2 - leaf1 | spine2:e1-1 | leaf1:e1-2 | 172.16.4.8/30 | 172.16.4.9 | 172.16.4.10 |
| spine2 - leaf2 | spine2:e1-2 | leaf2:e1-2 | 172.16.4.12/30 | 172.16.4.13 | 172.16.4.14 |

## Loopbacks

| Node | Loopback |
|---|---|
| spine1 | 172.16.5.1/32 |
| spine2 | 172.16.5.2/32 |
| leaf1 | 172.16.5.3/32 |
| leaf2 | 172.16.5.4/32 |

## BGP

Underlay design: eBGP between each leaf and each spine, one session per link, using the link addresses.

| Node | AS |
|---|---|
| spine1 | 65000 |
| spine2 | 65000 |
| leaf1 | 65001 |
| leaf2 | 65002 |

Both spines share one AS and every leaf has its own, using the private range 64512 to 65534.

## Management network

The lab management network is `172.20.20.0/24`. The addresses are fixed in `lab.clab.yml`, so that the
monitoring stack can find the nodes without depending on DHCP.

| Node | Management address |
|---|---|
| spine1 | 172.20.20.11 |
| spine2 | 172.20.20.12 |
| leaf1 | 172.20.20.13 |
| leaf2 | 172.20.20.14 |
| gnmic | 172.20.20.21 |
| prometheus | 172.20.20.22 |
| grafana | 172.20.20.23 |
