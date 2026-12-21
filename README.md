# Network as Code

*[Versão em português](README.pt.md)*

A spine-leaf data center network built and managed as code: a
[containerlab](https://containerlab.dev) lab running Nokia SR Linux, configured
with Ansible and Jinja2 templates from YAML data, validated by automated tests
in GitHub Actions.

> **Status:** step 0 of 9, in progress. The lab is not deployed yet.

## Target topology

Each `●` is a link between a leaf and a spine.

```
              leaf1     leaf2     leaf3     leaf4
                │         │         │         │
spine1 ─────────●─────────●─────────●─────────●
                │         │         │         │
spine2 ─────────●─────────●─────────●─────────●
```

## Roadmap

- [ ] 0. containerlab and two connected SR Linux nodes
- [ ] 1. Manual interface and IP configuration on the SR Linux CLI
- [ ] 2. Spine-leaf topology (2 spines, 4 leaves) and addressing plan
- [ ] 3. Routed underlay (BGP or OSPF), configured by hand
- [ ] 4. Ansible inventory and playbook
- [ ] 5. Jinja2 templates generated from YAML variables
- [ ] 6. Validation tests (BGP sessions, leaf-to-leaf reachability)
- [ ] 7. CI: deploy the lab, apply the configuration and run the tests
- [ ] 8. Telemetry: gNMI, Prometheus and Grafana
- [ ] 9. Optional: NetBox as source of truth

## Notes

A log of what was done, learned and what went wrong: [docs/NOTES.md](docs/NOTES.md).
