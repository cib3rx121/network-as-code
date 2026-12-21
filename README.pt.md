# Network as Code

*[English version](README.md)*

Uma rede de datacenter spine-leaf construída e gerida como código: um lab
[containerlab](https://containerlab.dev) com Nokia SR Linux, configurado com
Ansible e templates Jinja2 a partir de dados em YAML, e validado por testes
automáticos no GitHub Actions.

> **Estado:** passo 0 de 9, em curso. O lab ainda não foi lançado.

## Topologia final

Cada `●` é uma ligação entre um leaf e um spine.

```
              leaf1     leaf2     leaf3     leaf4
                │         │         │         │
spine1 ─────────●─────────●─────────●─────────●
                │         │         │         │
spine2 ─────────●─────────●─────────●─────────●
```

## Plano

- [ ] 0. containerlab e dois nós SR Linux ligados
- [ ] 1. Configuração manual de interfaces e IPs na CLI do SR Linux
- [ ] 2. Topologia spine-leaf (2 spines, 4 leaves) e plano de endereçamento
- [ ] 3. Underlay com routing (BGP ou OSPF), configurado à mão
- [ ] 4. Inventário e playbook Ansible
- [ ] 5. Templates Jinja2 gerados a partir de variáveis YAML
- [ ] 6. Testes de validação (sessões BGP, conectividade entre leaves)
- [ ] 7. CI: lançar o lab, aplicar a configuração e correr os testes
- [ ] 8. Telemetria: gNMI, Prometheus e Grafana
- [ ] 9. Opcional: NetBox como fonte de verdade

## Notas

Registo do que foi feito, aprendido e do que correu mal: [docs/NOTES.pt.md](docs/NOTES.pt.md).
