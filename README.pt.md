# Network as Code: uma fabric spine-leaf com Nokia SR Linux

[English](README.md) | **Português**

Uma rede de datacenter virtual, descrita, configurada e testada como código.

Estou a construir este projeto passo a passo para aprender na prática automação de redes e práticas
DevOps: infraestrutura descrita em ficheiros, gestão de configuração, testes automáticos, CI e
monitorização. Cada etapa, incluindo os problemas que encontrei e como os resolvi, está documentada em
[docs/NOTES.pt.md](docs/NOTES.pt.md).

## Arquitetura

A topologia final. Ainda não há nada lançado.

```mermaid
flowchart TB
    spine1["spine1"] --- leaf1 & leaf2 & leaf3 & leaf4
    spine2["spine2"] --- leaf1 & leaf2 & leaf3 & leaf4
```

| Papel | Quantidade | Função                                          |
|-------|------------|-------------------------------------------------|
| Spine | 2          | Transporta o tráfego entre leaves               |
| Leaf  | 4          | Onde ligam os hosts; liga aos dois spines       |

| Ferramenta      | Função                                                 |
|-----------------|--------------------------------------------------------|
| containerlab    | Cria o lab: um contentor por nó, mais as ligações      |
| Nokia SR Linux  | Sistema operativo de rede nos spines e leaves          |
| Ansible, Jinja2 | Geram e aplicam a configuração a partir de YAML (planeado) |
| GitHub Actions  | Lança o lab e corre os testes (planeado)               |

### Porquê o SR Linux

A imagem de contentor é pública, sem conta nem licença, por isso qualquer pessoa consegue reproduzir o lab
e o CI consegue descarregá-la. A abordagem (dados em YAML, templates, testes automáticos) aplica-se a
outros fabricantes.

## Objetivos de desenho

- Cada leaf liga a todos os spines, por isso há dois caminhos iguais entre quaisquer dois leaves.
- As ligações entre leaves e spines são routed, por isso não há spanning tree.
- Primeiro configurar à mão para perceber, depois automatizar até não haver configuração manual.
- Uma alteração só conta como funcional quando os testes automáticos o confirmam.

## Progresso

- [ ] containerlab e dois nós SR Linux ligados (em curso)
- [ ] Configuração manual de interfaces e IPs na CLI do SR Linux
- [ ] Topologia spine-leaf e plano de endereçamento
- [ ] Underlay com routing (BGP ou OSPF), configurado à mão
- [ ] Inventário e playbook Ansible
- [ ] Templates Jinja2 gerados a partir de variáveis YAML
- [ ] Testes de validação: sessões BGP e conectividade entre leaves
- [ ] Pipeline de CI que lança, configura e testa o lab
- [ ] Telemetria: gNMI, Prometheus e Grafana
- [ ] Opcional: NetBox como fonte de verdade

## Requisitos

Docker Engine e containerlab. Desenvolvido com o containerlab 0.83.0 em Ubuntu 26.04 no WSL2.

## Trabalho com IA

Estou a construir este projeto com um assistente de IA (Claude) como tutor. Sou eu que tomo as decisões e
escrevo a topologia e a configuração de rede. O assistente explica os conceitos, revê o que escrevo e dá
pistas quando fico bloqueado. Redige este README e as notas a partir do que fiz e aprendi, e eu revejo.
Os scripts de teste e o workflow de CI estão fora do que me propus aprender aqui, por isso pode ser o
assistente a escrevê-los, com revisão minha.
