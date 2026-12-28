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

Trabalho conjunto: o assistente foi tutor e colega de trabalho. Eu tomei as decisões e revi e corri tudo.

## Etapa 1: Plano de endereçamento, dados Ansible, template e playbook

Ambiente: a mesma máquina, com o limite de memória do WSL2 aumentado para correr quatro nós SR Linux
(`memory=12884901888` (12 GiB) em `%UserProfile%\.wslconfig`).

### O que fiz

1. Escrevi o plano de endereçamento em `docs/ADDRESSING.md`: ligações em `172.16.4.0/24` como /30,
   loopbacks em `172.16.5.0/24` como /32, e regras para numerar as ligações, as portas e as loopbacks.
2. Mudei a topologia para 2 spines e 2 leaves com 4 ligações, e verifiquei a cablagem com o LLDP
   (`show system lldp neighbor`).
3. Escrevi o `ansible/inventory.yml` (grupos `spines` e `leaves`, com `ansible_host` a apontar para os nomes
   dos contentores) e o `ansible/group_vars/all.yml` com as variáveis de ligação.
4. Escrevi o `ansible/host_vars/leaf1.yml` (loopback e uma lista de interfaces). Os ficheiros dos outros
   três nós seguem o mesmo formato.
5. Escolhi o módulo `nokia.srlinux.config` em vez de comandos de CLI, e o assistente escreveu o template
   `templates/srlinux.j2` e o playbook `apply.yml` a partir dessa decisão.
6. Validei a configuração gerada em cada nó com o método `validate` do JSON-RPC, corri o playbook com
   `--check --diff` e depois apliquei-o duas vezes.

### O que aprendi

- Um inventário Ansible tem grupos e hosts. As variáveis iguais para todos ficam no `group_vars/all.yml`, e
  as que mudam ficam em `host_vars/<nó>.yml`.
- O `ansible_connection` é o canal (aqui uma API HTTPS) e o `ansible_network_os` é o tipo de equipamento do
  outro lado. Os switches não correm Python, por isso o Ansible não usa SSH com eles.
- A API autentica com utilizador e password. As chaves SSH não se aplicam.
- Um ciclo Jinja2 corre uma vez por item de uma lista das variáveis do próprio nó, por isso o mesmo template
  dá um resultado diferente em cada nó.
- O `nokia.srlinux.config` recebe pares caminho e valor. A documentação diz que o módulo `cli` também
  configura, mas não é idempotente. A segunda execução do meu playbook deu `changed=0` nos quatro nós, e a
  primeira deu `changed=1`.
- O `--check` mostra o que mudaria sem mudar nada.
- Um /30 usa dois endereços de quatro, um /31 funciona em ligações ponto a ponto (RFC 3021), e as loopbacks
  dão ao nó um endereço que não depende de nenhuma ligação em particular.
- As quatro ligações respondem ao ping, mas um leaf ainda não chega à loopback do outro. Falta routing.

### Problemas

- O Galaxy estava em baixo (HTTP 503) quando tentei, por isso o `ansible-galaxy collection install
  nokia.srlinux` falhava. Instalei a coleção a partir do repositório Git, na tag `v1.1.1` e com `--no-deps`,
  depois de verificar que a organização (`nokia-steward`) se descreve como a responsável pelo código aberto da
  Nokia e que a documentação da própria Nokia liga a ela. As dependências `ansible.netcommon` e `ansible.utils` vêm incluídas no
  pacote `ansible`. A coleção indica a versão 1.1.0, embora a tag seja `v1.1.1`.
- Depois de um reinício do WSL, o lab perdeu as ligações e os nomes dos contentores desapareceram do
  `/etc/hosts`. O containerlab cria ambos no deploy, por isso corro
  `containerlab deploy -t lab.clab.yml --reconfigure`.
- Quatro nós não cabiam na memória por omissão do WSL2, por isso aumentei o limite.
- No SR Linux, o `admin-state` do IPv4 de uma subinterface está desligado por omissão. A primeira versão do
  comentário do `group_vars` sugeria que as chaves SSH eram uma opção, o que está errado para a ligação por
  API. Corrigi o comentário.

### Quem fez o quê

Trabalho conjunto: o assistente foi tutor e colega de trabalho. Eu tomei as decisões e revi e corri tudo.

## Etapa 2: underlay eBGP

### O que fiz

1. Decidi usar eBGP entre cada leaf e cada spine, uma sessão por ligação: os dois spines no AS 65000, o
   leaf1 no 65001 e o leaf2 no 65002 (escrito em `docs/ADDRESSING.md`).
2. Decidi que cada nó anuncia só a sua loopback.
3. Acrescentei `asn` a cada ficheiro `host_vars` e, em cada interface, `peer_ip` e `peer_as`. Um script
   verificou que as duas pontas de cada ligação concordam nos endereços e nos números de AS.
4. Acrescentei a policy de routing e a configuração BGP ao `templates/srlinux.j2`, e testei a configuração
   gerada em todos os nós com o método `validate` antes de a aplicar.
5. Apliquei com o playbook e verifiquei as sessões, as rotas anunciadas e um ping entre todos os pares de
   loopbacks.

### O que aprendi

- eBGP quer dizer que cada lado tem um AS diferente. Numa fabric, uma sessão por ligação com eBGP não precisa
  de outro protocolo de routing por baixo.
- No SR Linux, o BGP não anuncia nada sem uma policy: `export-reject-all: true` mais uma policy que aceita
  um prefix-set de loopbacks.
- Uma sessão em `active` ainda está a tentar ligar. Chegou a `established` pouco depois do apply.
- O `update` só acrescenta o que falta. Quando mudei o prefix-set, a entrada antiga ficou, por isso um leaf
  continuava a anunciar todas as loopbacks. A operação `replace` faz do template a verdade completa para essa
  parte da configuração. Verifiquei-a primeiro no leaf1: o ensaio mostrou só o prefixo antigo a ser removido,
  as sessões BGP não caíram e uma segunda execução não alterou nada.
- Uma condição Jinja2 (`{% if 'spines' in group_names %}`) permite que um só template dê prefix-sets
  diferentes a spines e leaves.
- Os dois spines não conseguem fazer ping à loopback um do outro. Partilham o AS 65000, e uma rota que traga
  esse AS é rejeitada como loop. É uma consequência do desenho e não afeta o tráfego entre leaves.

### Problemas

- A minha primeira policy apanhava todas as loopbacks em todos os nós, por isso os leaves anunciavam também as
  loopbacks dos outros. Era inofensivo, porque os spines as rejeitavam como loops, mas ia contra a decisão de
  anunciar só a loopback do próprio nó. Os contadores `Tx` dos leaves mostraram-no, e corrigi o template.
- A primeira correção não resultou, por causa do comportamento do `update` descrito acima. Ver o prefix-set a
  correr no nó mostrou as duas entradas.

### Quem fez o quê

Trabalho conjunto: o assistente foi tutor e colega de trabalho. Eu tomei as decisões e revi e corri tudo.

## Etapa 3: Verificações automáticas e CI

### O que fiz

1. Escolhi o que verificar: os dados, as sessões BGP, a conectividade entre os nós e a idempotência. Deixei a
   resiliência (desligar um spine) para mais tarde.
2. Escrevi o `tests/check_fabric.py`. Lê os mesmos ficheiros YAML que o Ansible, pergunta a cada nó o seu
   estado pela API JSON-RPC, e termina com erro se alguma verificação falhar.
3. Corri as verificações contra uma cópia dos ficheiros com um AS errado e um nó que não existe, para ter a
   certeza de que falham quando devem.
4. Acrescentei o `ansible/requirements.yml` para fixar a coleção, e o workflow `.github/workflows/ci.yml`.
5. Fiz push. O workflow construiu o lab numa máquina limpa do GitHub e as 24 verificações passaram em
   3 min 20 s.

### O que aprendi

- Uma verificação que nunca falha não prova nada, por isso vale a pena experimentá-la contra algo
  propositadamente avariado.
- O código de saída é o que torna um script utilizável no CI: 0 se tudo passou, 1 caso contrário.
- Um lab novo precisa de tempo: as sessões BGP e as rotas aparecem alguns segundos depois de aplicar a
  configuração, por isso as verificações repetem durante até três minutos. O workflow também espera até todos
  os nós responderem na API.
- Limpar com `if: always()` destrói o lab mesmo que um passo falhe, e o `if: failure()` mostra o estado BGP de
  cada nó para ajudar a perceber porquê.
- A execução numa máquina sem nada instalado é a prova real de que o projeto se reproduz: constrói o lab,
  aplica a configuração com `replace` e passa todas as verificações.
- O pacote `ansible` inclui as coleções de que a coleção do SR Linux depende, por isso o `--no-deps` evita
  depender de o Ansible Galaxy estar no ar, o que durante um tempo não aconteceu.

### Problemas

- Nada falhou na primeira execução do CI, mas não o podia saber antes: não consegui testar o workflow fora do
  GitHub.
- Os dois spines não conseguem fazer ping à loopback um do outro porque partilham um AS, por isso deixei isso
  fora das verificações.

### Quem fez o quê

Trabalho conjunto: o assistente foi tutor e colega de trabalho. Eu tomei as decisões e revi e corri tudo.

## Etapa 4: Verificação de resiliência

### O que fiz

1. Vi como o leaf1 enxerga a loopback do leaf2: dois caminhos BGP, um por spine, mas só um é usado.
2. Decidi provocar a falha pela API, desativando as interfaces de um spine, em vez de parar o contentor.
3. Acrescentei `--resilience` ao `tests/check_fabric.py`. Para cada spine, à vez, desativa as interfaces do
   spine, verifica que as sessões BGP para ele caem e que os leaves continuam a chegar à loopback um do outro,
   volta a ativar as interfaces e verifica que as sessões e a conectividade regressam.
4. Corri-o no lab (40 verificações passaram em cerca de dois minutos) e depois desliguei os dois spines ao
   mesmo tempo para ver que os leaves realmente se perdem: 100% de perda de pacotes. Depois de voltar a ativar
   as interfaces, as 24 verificações normais passaram.
5. Fiz o CI correr também as verificações de resiliência.

### O que aprendi

- Ter dois caminhos BGP não é o mesmo que usar os dois. Sem multipath, o BGP usa o melhor caminho e guarda o
  outro de reserva. Quando um spine falha, o de reserva passa a ser o melhor, e o tráfego continua.
- Um teste de falha tem de arrumar o que desarrumou. O spine volta a ser ligado num bloco `finally`, por isso o
  lab não fica avariado se uma verificação falhar a meio.
- Uma verificação que passa prova pouco até se ter visto falhar: com os dois spines em baixo, os leaves não se
  chegam um ao outro.
- Depois de uma falha, as verificações esperam pelo novo estado (sessões em baixo e depois outra vez em cima)
  em vez de o assumirem.

### Problemas

- Ligar o multipath faria os leaves usarem os dois spines ao mesmo tempo. Ainda não está ligado, por isso o
  README não deve sugerir que os dois caminhos repartem o tráfego. É uma melhoria possível.

### Quem fez o quê

Trabalho conjunto: o assistente foi tutor e colega de trabalho. Eu tomei as decisões e revi e corri tudo.

## Etapa 5: Telemetria com gNMI, Prometheus e Grafana

### O que fiz

1. Decidi que a monitorização corre dentro do lab, como nós extra do `lab.clab.yml`, para que um só `deploy`
   arranque tudo e o CI possa fazer o mesmo.
2. Fixei os endereços de gestão dos nós (`mgmt-ipv4`) e escrevi-os em `docs/ADDRESSING.md`.
3. Escolhi o que monitorizar (estado e tráfego das interfaces, sessões e prefixos BGP, CPU e memória) e li cada
   caminho de um nó pela API antes de o usar.
4. Escrevi o `monitoring/gnmic.yml`, o `monitoring/prometheus.yml` e os ficheiros do Grafana: a fonte de dados,
   o provider de dashboards e o dashboard "Spine-leaf fabric overview", com 16 painéis.
5. Acrescentei quatro verificações de telemetria ao `tests/check_fabric.py`, e experimentei-as contra uma cópia
   com o endereço do Prometheus errado para ver que falham.

### O que aprendi

- O gNMI é uma subscrição: em vez de perguntar de N em N segundos, o nó envia os valores. O gnmic é o cliente
  que subscreve e expõe os dados ao Prometheus.
- O Prometheus só guarda números, por isso um estado como `established` tem de passar a `1` (e os outros
  estados a `0`) para poder ser desenhado. O gnmic faz isso com processors.
- O caminho proposto para o CPU e a memória (`/platform/control-plane`) não existia. O certo é
  `/platform/control[slot=A]`. Verificar o caminho primeiro no nó evitou uma subscrição estragada.
- Os contentores do lab não chegam aos nós pelos nomes que funcionam no host (`/etc/hosts`), por isso os nós
  passaram a ter endereços fixos em vez de DHCP.
- Os nomes das métricas em bruto são muito compridos, por isso o Prometheus encurta-os com
  `metric_relabel_configs`.
- A telemetria confirmou algo que os testes já tinham mostrado: cada leaf envia um prefixo, a sua loopback.
  Agora há uma verificação que o pede ao Prometheus.
- O Grafana carrega a fonte de dados e o dashboard a partir de ficheiros, por isso a monitorização é tão
  reproduzível como o resto.

### Problemas

- Os nomes das métricas em bruto e o caminho errado da plataforma, como acima.
- A memória está apertada: cerca de 9 GiB dos 11 dados ao WSL estão em uso com os nós e a monitorização a
  correr.
- O dashboard foi verificado a carregá-lo e a correr as suas consultas; a aparência foi revista no browser.
- A password do Grafana é a do lab (`admin`), com o porto publicado só em `127.0.0.1`.
- A execução do CI com os contentores de monitorização ainda não está confirmada.

### Quem fez o quê

Trabalho conjunto: o assistente foi tutor e colega de trabalho. Eu tomei as decisões e revi e corri tudo.
