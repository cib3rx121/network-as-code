# Network as Code: a spine-leaf fabric with Nokia SR Linux

[![CI](https://github.com/cib3rx121/network-as-code/actions/workflows/ci.yml/badge.svg)](https://github.com/cib3rx121/network-as-code/actions/workflows/ci.yml)

**English** | [Português](README.pt.md)

A virtual data center network, described, configured and tested as code.

I am building this project step by step to learn network automation and DevOps practices hands-on:
infrastructure described in files, configuration management, automated tests, CI and monitoring. Every
step, including the problems I hit and how I solved them, is documented in
[docs/NOTES.md](docs/NOTES.md).

## Architecture

Two spines and two leaves, with every leaf connected to both spines. Each node also has a loopback.

```mermaid
flowchart TB
    spine1["spine1"] --- leaf1 & leaf2
    spine2["spine2"] --- leaf1 & leaf2
```

| Role  | Count | What it does                                   |
|-------|-------|------------------------------------------------|
| Spine | 2     | Carries traffic between leaves                 |
| Leaf  | 2     | Where hosts connect; links to both spines      |

The addresses, ports and the rules behind them are in [docs/ADDRESSING.md](docs/ADDRESSING.md).

| Tool            | Role                                                                  |
|-----------------|-----------------------------------------------------------------------|
| containerlab    | Creates the lab: one container per node, plus links                   |
| Nokia SR Linux  | Network operating system on spines and leaves                         |
| Ansible, Jinja2 | Generate and apply the configuration from YAML data                   |
| gnmic, Prometheus, Grafana | Collect the telemetry over gNMI, store it and show it |
| GitHub Actions  | Deploys the lab on a clean machine, applies the configuration and runs the checks |

### Why SR Linux

Its container image is public, with no account or license needed, so anyone can reproduce the lab and CI
can pull it. The approach (data in YAML, templates, automated tests) carries over to other vendors.

## Monitoring

The monitoring stack is part of the lab: `lab.clab.yml` starts three more containers on the management network.

```
switches --gNMI--> gnmic --/metrics--> Prometheus <--queries-- Grafana
```

| Piece | Address | What it does |
|---|---|---|
| gnmic | `172.20.20.21` | subscribes to the nodes every 10 seconds and exposes the data to Prometheus |
| Prometheus | http://localhost:9090 | stores the metrics |
| Grafana | http://localhost:3000 | shows the "Spine-leaf fabric overview" dashboard, already loaded |

The dashboard shows BGP sessions and prefixes, traffic and errors on every link, and CPU and memory of every
node. The Grafana login is `admin` / `admin`: a lab default, with the port open on `127.0.0.1` only.

The nodes have fixed management addresses (see [docs/ADDRESSING.md](docs/ADDRESSING.md)) because the
containers cannot find the nodes by name. What gnmic collects is in [monitoring/gnmic.yml](monitoring/gnmic.yml).

## How the configuration is generated

```
ansible/inventory.yml        which nodes exist, and how to reach each one
ansible/group_vars/all.yml   connection settings shared by all nodes
ansible/host_vars/<node>.yml loopback and interfaces of each node (the data that differs)
ansible/templates/srlinux.j2 one template for all nodes: interfaces, loopback, BGP
ansible/apply.yml            the playbook that sends them with nokia.srlinux.config
```

The playbook uses the `nokia.srlinux.config` module, which talks to the SR Linux JSON-RPC API. Unlike
sending CLI commands, it is idempotent: a second run changes nothing. It uses `replace` and not `update`:
`update` only adds what is missing, so something removed from the template would stay on the node.

## Design goals

- Every leaf connects to every spine, so there are two paths between any pair of leaves, and one survives the loss of a spine.
- Links between leaves and spines are routed, so no spanning tree.
- Configure one link by hand to understand it, then automate so that nothing else is configured by hand.
- Applying the configuration twice gives the same result (idempotent).
- Each node advertises only its own loopback. Spines also pass on the loopbacks they learn.
- A change counts as working only when automated tests say so.

## Progress

- [x] containerlab and two connected SR Linux nodes, configured by hand and pinging
- [x] Spine-leaf topology and addressing plan
- [x] Ansible inventory and playbook
- [x] Jinja2 template generated from YAML variables (interfaces and loopbacks)
- [x] eBGP underlay, described in YAML: every loopback reachable from every leaf
- [x] Validation tests: data, BGP sessions, reachability and idempotency
- [x] CI pipeline that deploys, configures and tests the lab
- [x] Telemetry: gNMI, Prometheus and Grafana
- [ ] Optional: NetBox as source of truth

## Requirements

- Docker Engine and containerlab, developed with containerlab 0.83.0 on Ubuntu 26.04 under WSL2.
- Ansible, installed with `pipx install --include-deps ansible`.
- The `nokia.srlinux` Ansible collection, pinned in `ansible/requirements.yml`:
  `ansible-galaxy collection install -r ansible/requirements.yml --no-deps`.
- About 10 GiB of RAM: roughly 1.7 GiB for each of the four nodes, and 1 GiB for the monitoring. On WSL2 this
  needs a higher limit than the
  default in `%UserProfile%\.wslconfig`.

## Running it

```
containerlab deploy -t lab.clab.yml --reconfigure
cd ansible
ansible-playbook apply.yml            # applies the configuration
ansible-playbook apply.yml            # second run: changed=0 everywhere
```

A lab does not survive a restart of WSL: run the `deploy` command again.

## Tests

`tests/check_fabric.py` checks the running lab and exits with an error if anything fails:

- **data:** both ends of every link agree on addresses and AS numbers, and no address is used twice;
- **BGP:** every session is `established`;
- **reachability:** every leaf reaches the loopback of every other node;
- **idempotency:** a dry run of the playbook changes nothing;
- **telemetry:** what Prometheus has collected matches the real state: 4 nodes reporting, 8 sessions established,
  and each leaf advertising only its own loopback.

With `--resilience` it also takes each spine down in turn, by disabling its interfaces, checks that the leaves
still reach each other, and brings the spine back. That check is disruptive, so it is opt-in. The CI runs it.

```
python3 tests/check_fabric.py
python3 tests/check_fabric.py --resilience
```

The two spines cannot reach each other's loopback, because they share one AS. That is a consequence of the
design, so it is not tested.

## CI

[.github/workflows/ci.yml](.github/workflows/ci.yml) runs on every push and pull request to `main`. On a clean
machine it installs containerlab and Ansible, deploys the lab, waits for the nodes, applies the configuration
and runs the checks. If something fails it prints the BGP state of every node, and it always destroys the lab
at the end.

## Working with AI

This was a joint effort. I used an AI assistant (Claude) throughout as a tutor and co-worker: it explained
concepts, reviewed my work and wrote parts of it with me. I made the design decisions and reviewed and ran
everything.

