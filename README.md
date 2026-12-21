# Network as Code: a spine-leaf fabric with Nokia SR Linux

**English** | [Português](README.pt.md)

A virtual data center network, described, configured and tested as code.

I am building this project step by step to learn network automation and DevOps practices hands-on:
infrastructure described in files, configuration management, automated tests, CI and monitoring. Every
step, including the problems I hit and how I solved them, is documented in
[docs/NOTES.md](docs/NOTES.md).

## Architecture

The target topology. None of it is deployed yet.

```mermaid
flowchart TB
    spine1["spine1"] --- leaf1 & leaf2 & leaf3 & leaf4
    spine2["spine2"] --- leaf1 & leaf2 & leaf3 & leaf4
```

| Role  | Count | What it does                                   |
|-------|-------|------------------------------------------------|
| Spine | 2     | Carries traffic between leaves                 |
| Leaf  | 4     | Where hosts connect; links to both spines      |

| Tool           | Role                                                  |
|----------------|-------------------------------------------------------|
| containerlab   | Creates the lab: one container per node, plus links   |
| Nokia SR Linux | Network operating system on spines and leaves         |
| Ansible, Jinja2 | Generate and apply the configuration from YAML data (planned) |
| GitHub Actions | Deploys the lab and runs the tests (planned)          |

### Why SR Linux

Its container image is public, with no account or license needed, so anyone can reproduce the lab and CI
can pull it. The approach (data in YAML, templates, automated tests) carries over to other vendors.

## Design goals

- Every leaf connects to every spine, so there are two equal paths between any pair of leaves.
- Links between leaves and spines are routed, so no spanning tree.
- Configure by hand first to understand it, then automate so that nothing is configured by hand.
- A change counts as working only when automated tests say so.

## Progress

- [ ] containerlab and two connected SR Linux nodes (in progress)
- [ ] Manual interface and IP configuration on the SR Linux CLI
- [ ] Spine-leaf topology and addressing plan
- [ ] Routed underlay (BGP or OSPF), configured by hand
- [ ] Ansible inventory and playbook
- [ ] Jinja2 templates generated from YAML variables
- [ ] Validation tests: BGP sessions and leaf-to-leaf reachability
- [ ] CI pipeline that deploys, configures and tests the lab
- [ ] Telemetry: gNMI, Prometheus and Grafana
- [ ] Optional: NetBox as source of truth

## Requirements

Docker Engine and containerlab. Developed with containerlab 0.83.0 on Ubuntu 26.04 running under WSL2.

## Working with AI

I am building this project with an AI assistant (Claude) as a tutor. I make the decisions and write the
topology and network configuration. The assistant explains concepts, reviews what I write and gives hints
when I am stuck. It drafts this README and the notes from what I did and learned, and I review them.
Test scripts and the CI workflow are outside what I set out to learn here, so the assistant may write
those, with me reviewing them.
