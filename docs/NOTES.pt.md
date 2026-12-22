# Registo de Aprendizagem

[English](NOTES.md) | **Português**

Notas sobre cada etapa do projeto: o que fiz, o que aprendi e os problemas que encontrei.

## Etapa 0: containerlab e o primeiro lab

Ambiente: Windows com WSL2, Ubuntu 26.04 LTS, com systemd ativo, 12 CPUs, 7,6 GiB de RAM visíveis no
WSL, Docker Engine nativo.

### O que fiz

1. Verifiquei que a máquina consegue correr o SR Linux (x86_64 com a instrução de CPU `ssse3`).
2. Instalei o containerlab 0.83.0 pelo repositório apt.
3. Criei o repositório Git e publiquei-o no GitHub com o `gh`.
4. Escrevi o `lab.clab.yml`: dois nós SR Linux (`spine1`, `leaf1`, imagem `26.7.2`) e uma ligação entre
   as portas `e1-1`.
5. Lancei-o com `containerlab deploy` e abri a CLI do SR Linux com `docker exec -it <nó> sr_cli`.
6. Configurei à mão `172.16.0.0/30` na ligação (`.1` no spine1, `.2` no leaf1) e fiz ping de um lado ao
   outro. Os comandos estão guardados em `notes/cli-spine1.txt`.

### O que aprendi

O containerlab lê um ficheiro YAML com os nós e as ligações, corre cada nó num contentor e liga-os entre
si.

Numa rede spine-leaf, o leaf é mais ou menos a camada de access e o spine a de core, sem distribution
pelo meio. Cada leaf liga a todos os spines, os spines não ligam entre si, e essas ligações são routed,
por isso não há spanning tree. Os fornecedores de cloud constroem sobre desenhos deste tipo, mas um
cliente de cloud só trabalha com as redes virtuais por cima.

No SR Linux, um endereço IP precisa de três coisas:

- uma interface (`ethernet-1/1`), a parte física;
- uma subinterface (`ethernet-1/1.0`), que guarda o endereço IPv4;
- uma network-instance (`default`) a que a subinterface pertence. Uma network-instance é uma VRF, uma
  tabela de routing separada. A `default` é a global, e a porta de gestão está na `mgmt`.

A CLI usa uma configuração candidate: `enter candidate`, `set`, `diff` e `commit now`. Nada muda no nó
antes do commit. Os comandos `show` leem a configuração em execução, não o candidate.

Numa ligação ponto a ponto também funciona um /31 (RFC 3021), que poupa dois endereços por ligação. Aqui
usei um /30. Os intervalos IPv4 privados são 10.0.0.0/8, 172.16.0.0/12 (de 172.16 a 172.31) e
192.168.0.0/16.

O repositório apt do containerlab é adicionado com `trusted=yes`, o que desliga a verificação das
assinaturas dos pacotes. É aceitável num lab, não em produção.

Memória: dois nós SR Linux gastaram cerca de 3,5 GiB, uns 1,7 GiB cada, por isso seis nós precisariam de
cerca de 12 GiB.

### Problemas

- Comecei pelo ficheiro de topologia antes de perceber que rede ia construir e o que é spine-leaf. O
  desenho vem primeiro.
- A minha primeira topologia tinha dois spines, mas os spines não ligam entre si. Um passou a `leaf1`.
- Um espaço dentro do endpoint de uma ligação (`"spine1: e1-1"`) faz parte do nome da interface e estraga-o.
- Depois de o PC reiniciar, a ligação entre os nós desapareceu: a `ethernet-1/1` mostrava
  `lower-layer-down`. O containerlab só cria as ligações no deploy, por isso um lab não sobrevive a um
  reinício. Resolvi com `containerlab deploy -t lab.clab.yml --reconfigure`, que também apaga a
  configuração.
- A subinterface ficou `down` com `no-ip-config` apesar de o endereço estar lá, porque o `admin-state` do
  IPv4 é `disable` por omissão. O `info detail` mostrou-o. O caminho é
  `subinterface 0 ipv4 admin-state enable`: a ordem das palavras num `set` importa.
- Uma gralha (`defautl`) no nome da network-instance criou uma segunda instância em vez de dar erro, e o
  commit falhou com "2 present but requires at most 1". Corrigi com `delete` no mesmo candidate.

### Decisão

Configurar à mão é lento e um reinício apaga tudo. Vou configurar à mão só este primeiro cabo e passar
aos dados em YAML, ao Ansible e aos templates Jinja2 para o underlay e o BGP, em vez de fazer primeiro o
BGP à mão. Os comandos guardados servem de guia aos templates.

### Quem fez o quê

Eu instalei o containerlab, escrevi a topologia, configurei e testei a ligação e resolvi os problemas
acima, com pistas do assistente. O assistente explicou-me os conceitos e escreveu o README e estas notas.
