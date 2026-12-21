# Notas

## Passo 0: containerlab e primeiro lab (em curso)

### O que fiz
- Verifiquei a máquina: Ubuntu 26.04 em WSL2, 12 CPUs, 7,6 GiB de RAM visíveis no WSL, Docker Engine nativo.
- Instalei o containerlab 0.83.0 pelo repositório apt.
- Criei o repositório Git.

### O que aprendi
- O containerlab descreve um lab de rede num ficheiro YAML e corre cada nó num contentor.
- Em spine-leaf, o leaf é mais ou menos a camada de access e o spine a de core, sem distribution. Cada leaf liga a todos os spines, os spines não ligam entre si, e essas ligações são routed (sem STP).
- Os fornecedores de cloud usam este tipo de desenho por baixo, mas como cliente trabalha-se com redes virtuais.
- O repositório apt do containerlab é adicionado com `trusted=yes`, ou seja, as assinaturas dos pacotes não são verificadas. Aceitável num lab, não em produção.

### O que correu mal
- Comecei pelo ficheiro de topologia antes de perceber que rede ia construir e o que é spine-leaf. O desenho vem primeiro.
- A RAM pode não chegar para os 6 nós. Fica por medir quando houver nós a correr.
