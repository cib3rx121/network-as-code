# Registo de Aprendizagem

[English](NOTES.md) | **Português**

Notas sobre cada etapa do projeto: o que fiz, o que aprendi e os problemas que encontrei.

## Etapa 0: containerlab e o primeiro lab (em curso)

Ambiente: Windows com WSL2, Ubuntu 26.04 LTS, com systemd ativo, 12 CPUs, 7,6 GiB de RAM visíveis no
WSL, Docker Engine nativo.

### O que fiz

1. Verifiquei que a máquina consegue correr o SR Linux (x86_64 com a instrução de CPU `ssse3`).
2. Instalei o containerlab 0.83.0 pelo repositório apt.
3. Criei o repositório Git e publiquei-o no GitHub com o `gh`.

### O que aprendi

O containerlab lê um ficheiro YAML com os nós e as ligações, corre cada nó num contentor e liga-os entre
si.

Numa rede spine-leaf, o leaf é mais ou menos a camada de access e o spine a de core, sem distribution
pelo meio. Cada leaf liga a todos os spines, os spines não ligam entre si, e essas ligações são routed,
por isso não há spanning tree. Os fornecedores de cloud constroem sobre desenhos deste tipo, mas um
cliente de cloud só trabalha com as redes virtuais por cima.

O repositório apt do containerlab é adicionado com `trusted=yes`, o que desliga a verificação das
assinaturas dos pacotes. É aceitável num lab, não em produção.

### Problemas

Comecei pelo ficheiro de topologia antes de perceber que rede ia construir e o que é spine-leaf. O
desenho vem primeiro.

A RAM pode não chegar para os seis nós. Fica por medir quando houver nós a correr.

### Quem fez o quê

Eu instalei o containerlab e criei o repositório. O assistente explicou-me o spine-leaf e escreveu o
README e estas notas.
