# yanshee-patrulha

Patrulha autônoma com detecção de intrusos para o robô humanoide **UBTECH Yanshee**.

Projeto da disciplina **Robótica Humanoide e Inteligência Artificial Aplicada**, eletiva do curso de **Engenharia da Computação** da **UNIFTEC**, semestre **2026/2**.

---

## O que é

O robô aprende um trajeto quando alguém o guia com um controle de videogame. Depois ele percorre esse trajeto sozinho, de ida e volta, como um vigia, e para a cada passo para observar. Se alguém mostrar um **cartão vermelho** à câmera, ele "descobre o intruso": acende o LED vermelho, mostra o alerta no display e dança uma coreografia com música.

### Objetivos

1. **Aprendizado por demonstração (teach-in):** o trajeto é ensinado ao robô na prática, sem programar coordenadas.
2. **Navegação autônoma:** o robô repete o caminho nos dois sentidos, girando 180° nas pontas.
3. **Percepção:** ele reconhece uma cor pela câmera. Sensores de som e de presença são opcionais.
4. **Reação:** ele dá um alerta visual e faz uma coreografia própria.

---

## O ambiente

### O robô: UBTECH Yanshee

O Yanshee é um humanoide educacional de cerca de 37 cm, com 17 servomotores. Ele tem um **Raspberry Pi 3B** dentro, além de câmera, alto-falante, LED no botão do peito e giroscópio.

| Item | Valor |
|---|---|
| Computador | Raspberry Pi 3B |
| Sistema | Raspbian Stretch (Debian 9) |
| Python | **3.5.3**: sem f-strings e sem acentos nos textos impressos |
| SDK | `YanAPI`, já instalada: caminhada, servos, movimentos `.hts`, LED, música e visão |
| GPIO | `RPi.GPIO`, já instalado |

O programa roda **no próprio robô**, acessado por SSH. Todo ajuste é feito no computador e enviado ao GitHub. No robô, só se usa `git pull`.

### A placa de expansão

A [Yanshee Expansion Board Rev. 1.0](https://github.com/brunonunesbr/yanshee_expansion_board) é encaixada no robô. O projeto usa:

| Recurso | Conexão | Uso |
|---|---|---|
| LED RGB | BCM 6, 13 e 16 | Verde: patrulhando. Vermelho piscando: alerta |
| Display OLED | I²C `0x3C` (SSD1306 ou SH1106) | Fase atual (`PATRULHA`, `OLHANDO`, `ALERTA!`) e o que foi detectado |
| KEY1 e KEY2 | BCM 5 e 4 | Param a patrulha |

Sem a placa, use `PLACA_EXPANSAO = False` no `config.py`.

### Controle e sensores

- **Controle 8BitDo** pelo receptor USB, lido com `evdev`. Controles genéricos também servem, depois de calibrados. Sem controle, o robô pode ser guiado por uma página no celular.
- **Sensores opcionais:** som KY-037/038 (BCM 17) e presença PIR HC-SR501 (BCM 27). Sem eles ligados, nada dispara por esse caminho.

---

## Como funciona

```
 GRAVAÇÃO            PATRULHA (repete)                          REAÇÃO
 ────────            ─────────────────                          ──────
 guia o robô   →   gira 180° → volta ao início           →   LED vermelho
 com o controle    gira 180° → refaz o trajeto               display ALERTA!
 START encerra     a cada passo: para e observa              dança com música
                   cartão vermelho? ─── sim ──────────────►  e encerra
```

1. **Gravação.** O operador guia o robô com o controle: frente, passos laterais e giros de 90°. Cada comando é executado e anotado. **START** encerra a gravação, com o robô no ponto final do trajeto.
2. **Patrulha.** O robô gira 180° e faz o caminho inverso até o ponto de partida. Lá ele gira de novo e refaz a gravação, e assim por diante.
   - Na volta, a ordem dos comandos é invertida e os giros trocam de lado. Os passos laterais continuam iguais, porque o robô está virado ao contrário.
   - Sem o giro liberado, ele volta de ré, e aí os passos laterais trocam de lado.
3. **Observação.** Depois de cada passo, o robô espera 0,5 s para parar de balançar e observa por 2 s (`TEMPO_ESTABILIZACAO` e `TEMPO_ESCUTA`). O display mostra `OLHANDO`. O que acontece enquanto ele anda é descartado, para que o barulho dos próprios servos não dispare o alarme.
4. **Detecção.** A câmera procura a cor vermelha, pelo reconhecimento de cor da `YanAPI`. Os sensores de som e PIR, se ligados, também disparam.
5. **Reação.** O LED pisca em vermelho, o display mostra `ALERTA!` e o motivo, e o robô dança por 20 s com música, mexendo só o braço esquerdo e a cabeça. Então o programa encerra.

Para interromper sem dançar, use KEY1/KEY2 da placa, START/SELECT do controle, o botão **PARAR** da página do celular ou Ctrl+C. As teclas da placa, os botões do controle e o Ctrl+C param na hora, mesmo no meio de um passo. O botão da página só é lido nas pausas.

### O giro de 90°

O Yanshee não gira um ângulo exato: cada repetição do movimento `TurnLeft` gira um pouco, e esse pouco muda com o piso e a bateria. Por isso o número de repetições para 90° é **calibrado no robô**, uma vez, com `calibrar_giro.py`. O giro de 180° é calibrado à parte, porque o dobro do de 90° pode passar do ponto. Os valores ficam em `calibracao.json`, no robô.

---

## Segurança

Os fios dos sensores passam pelo braço direito, e o robô é da instituição. Três camadas impedem que o braço se mexa:

| Camada | Onde | O que faz |
|---|---|---|
| Recusa de comando | `robo.py` | Não aceita comando para os servos do braço direito |
| Lista de liberados | `config.py` | Caminhada, giro e movimentos prontos só rodam se estiverem em `MOVIMENTOS_LIBERADOS`, depois de testados com o `diagnostico.py` |
| Vigia | `seguranca.py` | Lê o braço direito o tempo todo e para tudo se ele sair mais de 5° do lugar |

Além disso:

- **Giro e chute sem o braço direito.** Os movimentos originais mexem os dois braços. O programa cria **cópias temporárias** dos arquivos `.hts` sem os comandos dos servos 1, 2 e 3 (o braço direito) e as apaga ao encerrar. Os originais não são tocados.
- **Levantar sozinho.** Essa função do robô usa os braços, então o programa a desliga e ela continua desligada depois que ele encerra. Para religar, use o app do Yanshee.
- **Sem esperas infinitas.** As funções `sync_*` da `YanAPI` não têm tempo limite e já travaram no robô, então o projeto usa esperas próprias com limite.
- **Nada é instalado no sistema** além do `evdev` (controle) e do `smbus2` (display). O sistema e o `pip` não são atualizados.

---

## Uso rápido

No terminal do robô, por SSH:

```bash
git clone https://github.com/GabrielBiasolli/yanshee-patrulha.git
cd yanshee-patrulha
sh instalar.sh                    # uma vez: evdev e biblioteca do display
sh controle_8bitdo.sh             # a cada vez que o robô ligar
sudo python3 testar_deteccao.py   # o que a câmera vê (o robô não se mexe)
sudo python3 calibrar_giro.py     # uma vez: repetições para 90° e 180°
sudo python3 main.py              # a missão
```

Rode sempre de dentro da pasta do projeto e com `sudo`. Se o controle não for encontrado, o programa mostra um endereço para abrir no celular.

| Comando | Para quê |
|---|---|
| `sudo python3 main.py` | Missão com o controle |
| `sudo python3 main.py web` | Missão pelo celular, com botões que simulam a detecção |
| `sudo python3 livre.py` | Andar, girar, socar e dançar à vontade, sem patrulha |
| `sudo python3 teste_controle_simples.py` | Teste do controle num arquivo só, sem instalar o projeto |
| `sudo python3 placa.py` | Testa só o LED e o display |
| `sudo python3 girar.py 90` | Gira 90° com a calibração atual (`-90` para a direita, `180` para o giro da patrulha) |

### Controle 8BitDo

| Botão | Gravação e patrulha | Modo livre |
|---|---|---|
| Direcional ↑ ← → | Frente e passos laterais | Segure para andar (↓ é ré) |
| Analógico direito ← → | Giro de 90° | Gira enquanto segurar |
| START | Encerra a gravação; na patrulha, para | — |
| SELECT | Para a patrulha | Sai |
| Y / B / X | — | Soco para o lado / jab / chute (braço esquerdo) |
| A | — | Dança |

No `teste_controle_simples.py`, **LT/RT**, **LB/RB** e **L3/R3** movem as juntas do braço esquerdo, e **A** agacha e levanta.

---

## Estrutura

| Arquivo | Responsabilidade |
|---|---|
| `main.py` | Ponto de entrada da missão |
| `patrulha.py` | As fases: gravar, patrulhar, observar e reagir |
| `config.py` | Todas as constantes ajustáveis |
| `robo.py` | `YanAPI`: caminhada, giro, servos, LED e música |
| `seguranca.py` | Vigia do braço direito e parada de emergência |
| `giro.py` | Cópias do giro e do chute sem o braço direito |
| `camera.py` | Detecção do cartão vermelho |
| `sensores.py` | Observação nas pausas: câmera, som e PIR |
| `parada.py` | Teclas da placa e botões do controle que param a patrulha |
| `placa.py` | LED RGB e display OLED da placa de expansão |
| `coreografia.py` | Dança com música e golpes do braço esquerdo |
| `braco.py` | Investigação: confere se o robô aceita desligar o braço direito (não executa movimento) |
| `controle.py` | Leitura do controle USB (`evdev`) e mapeamento |
| `web.py` / `estado.py` | Página do celular e o estado que ela mostra |
| `teclado.py` | Comandos pelo terminal, no lugar do controle |
| `terminal.py` | Evita erro ao imprimir textos em chinês do robô |
| `livre.py` | Modo livre |
| `diagnostico.py` | Mede quais movimentos mexem o braço direito |
| `girar.py` | Teste de giro: 90°, -90° ou 180° com a calibração atual |
| `calibrar_giro.py` | Calibra as repetições do giro de 90° e de 180° (`calibrar_giro.py 180`: só o 180°) |
| `testar_deteccao.py` | Mostra o que a câmera e os sensores detectam |
| `teste_controle.py` | Confere e calibra o controle |
| `teste_controle_simples.py` | Teste do controle independente do resto |
| `instalar.sh` / `controle_8bitdo.sh` | Instalação e driver do controle |

---

## Documentação

- [COMO_TESTAR.md](COMO_TESTAR.md): roteiro de trabalho no robô, do primeiro acesso à missão completa. **Comece por aqui.**
- [MODOS_DE_TESTE.md](MODOS_DE_TESTE.md): calibração do controle, modo livre e dança.

## Situação

Validados no robô: caminhada e giro sem o braço direito, com o controle 8BitDo. A detecção do cartão e a missão completa devem ser conferidas com o roteiro da Fase 6 do [guia](COMO_TESTAR.md).
