# Network as Code: uma fabric spine-leaf com Nokia SR Linux

[English](README.md) | **Português**

Uma rede de datacenter virtual, descrita, configurada e testada como código.

Estou a construir este projeto passo a passo para aprender na prática automação de redes e práticas
DevOps: infraestrutura descrita em ficheiros, gestão de configuração, testes automáticos, CI e
monitorização. Cada etapa, incluindo os problemas que encontrei e como os resolvi, está documentada em
[docs/NOTES.pt.md](docs/NOTES.pt.md).

## Arquitetura

Dois spines e dois leaves, com cada leaf ligado aos dois spines. Cada nó tem também uma loopback.

```mermaid
flowchart TB
    spine1["spine1"] --- leaf1 & leaf2
    spine2["spine2"] --- leaf1 & leaf2
```

| Papel | Quantidade | Função                                          |
|-------|------------|-------------------------------------------------|
| Spine | 2          | Transporta o tráfego entre leaves               |
| Leaf  | 2          | Onde ligam os hosts; liga aos dois spines       |

Os endereços, as portas e as regras por trás deles estão em [docs/ADDRESSING.md](docs/ADDRESSING.md).

| Ferramenta      | Função                                                            |
|-----------------|-------------------------------------------------------------------|
| containerlab    | Cria o lab: um contentor por nó, mais as ligações                 |
| Nokia SR Linux  | Sistema operativo de rede nos spines e leaves                     |
| Ansible, Jinja2 | Geram e aplicam a configuração a partir de dados em YAML          |
| GitHub Actions  | Lança o lab e corre os testes (planeado)                          |

### Porquê o SR Linux

A imagem de contentor é pública, sem conta nem licença, por isso qualquer pessoa consegue reproduzir o lab
e o CI consegue descarregá-la. A abordagem (dados em YAML, templates, testes automáticos) aplica-se a
outros fabricantes.

## Como a configuração é gerada

```
ansible/inventory.yml        que nós existem e como chegar a cada um
ansible/group_vars/all.yml   variáveis de ligação comuns a todos os nós
ansible/host_vars/<nó>.yml   loopback e interfaces de cada nó (os dados que mudam)
ansible/templates/srlinux.j2 um template para todos os nós: interfaces, loopback, BGP
ansible/apply.yml            o playbook que os envia com o nokia.srlinux.config
```

O playbook usa o módulo `nokia.srlinux.config`, que fala com a API JSON-RPC do SR Linux. Ao contrário de
enviar comandos de CLI, é idempotente: uma segunda execução não altera nada. Usa `replace` e não `update`:
o `update` só acrescenta o que falta, por isso algo retirado do template ficava no nó.

## Objetivos de desenho

- Cada leaf liga a todos os spines, por isso há dois caminhos iguais entre quaisquer dois leaves.
- As ligações entre leaves e spines são routed, por isso não há spanning tree.
- Configurar uma ligação à mão para perceber, depois automatizar para não haver mais configuração manual.
- Aplicar a configuração duas vezes dá o mesmo resultado (idempotente).
- Cada nó anuncia só a sua loopback. Os spines passam também as que aprendem.
- Uma alteração só conta como funcional quando os testes automáticos o confirmam.

## Progresso

- [x] containerlab e dois nós SR Linux ligados, configurados à mão e com ping
- [x] Topologia spine-leaf e plano de endereçamento
- [x] Inventário e playbook Ansible
- [x] Template Jinja2 gerado a partir de variáveis YAML (interfaces e loopbacks)
- [x] Underlay eBGP, descrito em YAML: todas as loopbacks alcançáveis a partir de cada leaf
- [ ] Testes de validação: sessões BGP e conectividade entre leaves
- [ ] Pipeline de CI que lança, configura e testa o lab
- [ ] Telemetria: gNMI, Prometheus e Grafana
- [ ] Opcional: NetBox como fonte de verdade

## Requisitos

- Docker Engine e containerlab, desenvolvido com o containerlab 0.83.0 em Ubuntu 26.04 no WSL2.
- Ansible, instalado com `pipx install --include-deps ansible`.
- A coleção Ansible `nokia.srlinux`: `ansible-galaxy collection install nokia.srlinux`.
- Cerca de 8 GiB de RAM para os quatro nós (uns 1,7 GiB cada). No WSL2 isto exige um limite acima do valor
  por omissão, em `%UserProfile%\.wslconfig`.

## Como correr

```
containerlab deploy -t lab.clab.yml --reconfigure
cd ansible
ansible-playbook apply.yml            # aplica a configuração
ansible-playbook apply.yml            # segunda execução: changed=0 em todos
```

Um lab não sobrevive a um reinício do WSL: é preciso voltar a correr o `deploy`.

## Trabalho com IA

Este foi um trabalho conjunto. Usei um assistente de IA (Claude) do princípio ao fim como tutor e colega
de trabalho: explicou conceitos, reviu o meu trabalho e escreveu partes dele comigo. As decisões de
desenho foram minhas, e fui eu que revi e corri tudo.

