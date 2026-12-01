# Guia de trabalho no robô

Do robô desligado até a patrulha completa. Siga na ordem: cada fase só começa quando a anterior passou. Se algo falhar, o problema está na fase atual.

| Fase | O que faz | O robô se mexe? | Fios dos sensores |
|---|---|---|---|
| 0. Preparação no PC | Código atualizado e material | — | — |
| 1. Ambiente do robô | Acesso, versões, instalação | Não | Desconectados |
| 2. Primeiras validações e controle USB | Comunicação, servos, música e **o controle movendo o robô** | **Sim** (a partir de 2.5) | **Desconectados** |
| 3. Dança e diagnóstico completo | Dança, giro e braço direito | Sim | **Desconectados** |
| 4. Modo livre | Ajustar caminhada e dança | Sim | Desconectados |
| 5. Sensores | Ligar e calibrar | Não | Ligando |
| 6. Testes de fato | Missão completa | Sim | Conectados |

---

## Não editar nada no robô

Todo ajuste é feito no computador e enviado ao GitHub; no robô, só `git pull`. Onde este guia mandar mudar o `config.py`, faça a mudança no computador.

- O modo de entrada se escolhe no comando: `sudo python3 main.py web`.
- A caminhada e o giro já vêm liberados em `MOVIMENTOS_LIBERADOS`.
- Se o `git pull` recusar porque um arquivo foi mexido no robô: `git checkout config.py` (descarta a mudança local) e puxe de novo.

---

## Detecção, parada e giro

1. `sudo python3 testar_deteccao.py`: mostre o cartão vermelho de frente para a câmera e confira `CARTAO!`. Teste distâncias e iluminação, e confira que sem o cartão ele não aparece.
2. `sudo python3 calibrar_giro.py`: teste números de repetições até dar 90°, para cada lado.
3. Na patrulha, o cartão só conta enquanto o display mostra `OLHANDO`.
4. Parar: KEY1/KEY2 da placa, START/SELECT do controle ou Ctrl+C.

---

## Regras que valem sempre

1. **O braço direito nunca pode se mexer.** Os fios dos sensores passam por ele.
2. **Desligue o robô antes de mexer em qualquer fio.**
3. **Chão plano e livre**, 2 m em volta, nunca em cima de mesa.
4. Uma pessoa fica ao lado do robô, pronta para segurá-lo; outra no terminal, com o dedo no **Ctrl+C**.
5. O robô **não se levanta sozinho** depois de cair (o programa desliga essa função, porque ela usa os braços). Levante com a mão, sem forçar os servos.
6. Não rode movimentos pela `YanAPI` direto no terminal: assim não há trava nem vigia.

### Como a proteção funciona

| Camada | Onde | O que faz |
|---|---|---|
| Recusa de comando | `robo.py` | Não aceita comando para servo do braço direito |
| Lista de liberados | `config.py` | Movimento pré-gravado só roda se o diagnóstico aprovou |
| Vigia | `seguranca.py` | Lê o braço direito o tempo todo e para tudo se ele sair mais de 5° |

O vigia **reage** depois que o braço já se mexeu; ele não impede o primeiro movimento. Por isso o diagnóstico é feito com os fios soltos.

---

## Fase 0: Preparação no PC

### 0.1 Enviar o código atualizado

O robô baixa o projeto do GitHub. **O que não foi enviado não chega nele.**

```bash
git status
git add -A
git commit -m "sua mensagem"
git push
```

### 0.2 Música da dança (opcional)

Coloque um `.mp3` ou `.wav` em `musica/danca.mp3` dentro do projeto. Sem ele, o programa usa a primeira música que já estiver no robô.

### 0.3 Levar

- Robô com bateria carregada, e o carregador.
- Notebook com terminal (no Windows, o PowerShell já tem `ssh` e `scp`).
- Celular.
- Controle e o cabo ou receptor USB dele.
- Sensor de som (KY-037/038), PIR (HC-SR501) e jumpers.

---

## Fase 1: Ambiente do robô

### O ambiente esperado

| Item | Versão / valor |
|---|---|
| Placa | Raspberry Pi 3 |
| Sistema | Raspbian Stretch (Debian 9) |
| Python | **3.5** (3.5.3) |
| `YanAPI`, `RPi.GPIO` | Já instalados no robô |
| `evdev` | Instalar (pacote `python3-evdev`) |

A versão do sistema e do Python vem do que a equipe registrou em um projeto anterior neste robô. Confirme no passo 1.3.

### 1.1 Rede

1. Pelo app do Yanshee, conecte o robô à mesma rede Wi-Fi do notebook.
2. Anote o IP que o app mostra.

> Se a rede da faculdade bloquear a comunicação entre aparelhos, use o **hotspot do celular** para o robô e o notebook.

### 1.2 Acesso

```bash
ssh pi@IP_DO_ROBO
```

O usuário costuma ser `pi` e a senha padrão `raspberry`. Se não entrar, confirme com o professor.

### 1.3 Conferir as versões

```bash
python3 --version
cat /etc/os-release
python3 -c "import YanAPI, RPi.GPIO; print('YanAPI e GPIO OK')"
df -h /
```

Esperado: `Python 3.5.x`, `stretch`, a mensagem de OK e algum espaço livre. Se o Python for outro, anote e siga: o código também roda em versões mais novas, mas as instruções de instalação mudam.

**Não atualize o sistema** (`apt upgrade`, `dist-upgrade`) **nem o `pip`.** O robô é compartilhado e o software da UBTECH depende das versões instaladas.

### 1.4 Baixar o projeto

```bash
git clone https://github.com/GabrielBiasolli/yanshee-patrulha.git
cd yanshee-patrulha
```

Já clonou antes: `cd yanshee-patrulha && git pull`.

Sem internet no robô, copie do notebook (rode **no notebook**):

```bash
scp -r CAMINHO/DO/PROJETO pi@IP_DO_ROBO:~/yanshee-patrulha
```

### 1.5 Instalar as dependências

```bash
sh instalar.sh
```

No fim devem aparecer `evdev OK`, `YanAPI OK` e `RPi.GPIO OK`.

**Se o `apt` der erro 404 ou "Unable to locate package":** o Stretch saiu dos servidores principais. Rode `sudo apt-get update`. Se ele também der 404, **com a autorização do professor**, aponte para o repositório de versões antigas:

```bash
sudo cp /etc/apt/sources.list /etc/apt/sources.list.bak
sudo sed -i 's|raspbian.raspberrypi.org|legacy.raspbian.org|' /etc/apt/sources.list
sudo apt-get update
sh instalar.sh
```

Se o `apt` falhar, o script tenta `pip3 install evdev==1.3.0`, que precisa compilar (`gcc` e `python3-dev`). Se nada funcionar, **siga mesmo assim**: sem `evdev` o programa usa o celular no lugar do controle.

### 1.7 Controle 8BitDo (a cada vez que o robô ligar)

```bash
sh controle_8bitdo.sh
```

Se o `lsusb` mostrar `2dc8:301c`, o receptor está **sem controle**: ligue o controle até o código virar `2dc8:310a`.

> Se você editou o `config.py` no robô, o `git pull` pode recusar. Guarde com `git stash`, atualize e reaplique os valores à mão.

### 1.6 Conferir o código no Python do robô

```bash
python3 -m py_compile *.py && echo CODIGO OK
```

---

## Fase 2: Primeiras validações e controle USB

De 2.1 a 2.4 o robô não se mexe. Em 2.5 e 2.6 ele anda: **fios dos sensores desconectados**.

### 2.1 Comunicação com o robô e bateria

```bash
python3 -c "import YanAPI; YanAPI.yan_api_init('127.0.0.1'); print(YanAPI.get_robot_battery_info())"
```

Esperado: `'code': 0` e o percentual da bateria. Abaixo de uns 50%, carregue antes de testar caminhada.

### 2.2 Leitura do braço direito

O vigia depende disso:

```bash
python3 -c "
import robo, seguranca, time
robo.iniciar()
for i in range(10):
    print(seguranca.ler_braco_direito()); time.sleep(0.5)"
```

Esperado: três ângulos, quase sem variar (1 ou 2 graus de ruído). Se vier `None`, **pare aqui**: sem leitura, o programa não deixa o robô se mexer.

### 2.3 Música

```bash
python3 -c "
import robo, time
robo.iniciar()
m = robo.preparar_musica()
print('musica:', m)
robo.tocar_musica(m); time.sleep(8); robo.parar_musica()"
```

Deve dar para ouvir. Volume: `VOLUME_MUSICA` no `config.py`.

### 2.4 Controle USB: calibrar e conferir

Conecte o controle no robô:

```bash
sudo python3 teste_controle.py calibrar
sudo python3 teste_controle.py
```

Todos os comandos precisam aparecer (andar, girar, START, dançar, sair e soco). Detalhes e problemas em [MODOS_DE_TESTE.md](MODOS_DE_TESTE.md).

### 2.5 Liberar a caminhada

O controle só faz o robô andar depois que o diagnóstico confirmar que a caminhada não mexe o braço direito.

> ⚠️ **Fios dos sensores DESCONECTADOS.** Robô de pé, no chão, com alguém ao lado.

```bash
sudo python3 diagnostico.py
```

Digite `SIM`. Teste o `reset` e a **caminhada** (ENTER); pule o giro e a dança (`p`). **Aqui as travas estão desligadas**, de propósito: olhe o braço direito, além do número. Copie para o `config.py` (`nano config.py`; salvar com Ctrl+O, Enter, Ctrl+X) a linha sugerida, por exemplo:

```python
MOVIMENTOS_LIBERADOS = ['reset', 'passo']
```

Se `passo` for reprovado, **pare aqui**. Não libere à mão: leve o resultado ao grupo.

### 2.6 Mover o robô somente pelo controle

```bash
sudo python3 livre.py controle
```

Este modo aceita **só o controle**: sem ele, o programa encerra. Não use o botão de dançar ainda (a dança é conferida na Fase 3).

- [ ] **Segurar** ↑ anda para a frente; soltar para.
- [ ] ↓ anda de ré.
- [ ] ← vai para a esquerda e → para a direita (passos laterais).
- [ ] Soltar o direcional sempre para o robô.
- [ ] **Ctrl+C** no terminal para o robô no meio de uma caminhada.
- [ ] O botão de sair encerra o programa.
- [ ] O braço direito não se mexeu.

Se algum item falhar, resolva antes de continuar.

---

### 2.7 Placa de expansão (LED e display)

Encaixe a placa com o robô **desligado**. O robô não se mexe neste teste:

```bash
sh instalar.sh
sudo i2cdetect -y 1        # deve aparecer 3c
sudo python3 placa.py
```

- [ ] LED verde e `PATRULHA` no display.
- [ ] LED vermelho piscando, `ALERTA!` e `SOM`.
- [ ] LED vermelho piscando, `ALERTA!` e `MOVIMENTO`.

Texto deslocado ou ilegível: `sudo python3 placa.py SH1106` e, se melhorar, ajuste `PLACA_OLED_MODELO`.

---

## Fase 3: Dança e diagnóstico completo

> ⚠️ **Fios dos sensores DESCONECTADOS.** Robô de pé, no chão, com alguém ao lado.

### 3.1 Dança com metade da amplitude

No `config.py`:

```python
AMPLITUDE_DANCA = 0.5
```

```bash
sudo python3 coreografia.py
```

Confira:

- [ ] O braço esquerdo levanta **para o lado** (se for para o sentido errado: `SENTIDO_LEVANTAR_BRACO = -1`).
- [ ] O cotovelo dobra para o lado natural (senão: `SENTIDO_DOBRAR_COTOVELO = -1`).
- [ ] O braço não bate no corpo.
- [ ] O braço direito ficou parado, e o desvio impresso no fim é de até 5°.

Depois volte para `AMPLITUDE_DANCA = 1.0` e repita.

### 3.2 Diagnóstico completo

```bash
sudo python3 diagnostico.py
```

Agora teste **todos** os itens: `reset`, caminhada, giro (a cópia sem o braço direito) e dança. ENTER testa, `p` pula, `q` encerra. A linha sugerida no fim só contém o que foi testado nesta rodada, e substitui a anterior no `config.py`.

| Resultado | Consequência |
|---|---|
| `passo` aprovado | Pode seguir |
| `passo` reprovado | **A patrulha não roda.** Não libere à mão: leve o resultado ao grupo |
| `giro` aprovado | Analógico direito gira |
| `giro` reprovado | Não libere. A volta da patrulha será de ré |
| `reset` reprovado | O robô não volta à postura padrão entre os testes |

Se o robô for trocado, repita o diagnóstico.

---

## Fase 4: Modo livre

Ainda com os fios soltos.

```bash
sudo python3 livre.py controle
```

O básico do controle já foi validado em 2.6; aqui o objetivo é **ajustar**. Comandos em [MODOS_DE_TESTE.md](MODOS_DE_TESTE.md). Faça nesta ordem e anote os ajustes:

- [ ] **Frente**: anda sem tropeçar. Quanto ele avança por toque?
- [ ] **Ré**: idem.
- [ ] **Esquerda e direita**: vão para o lado certo (se invertidos nos passos laterais, `VELOCIDADE_LATERAL = -3`).
- [ ] **Ida e volta**: 3 toques para a frente e 3 de ré. Quanto ele se desviou do ponto inicial?
- [ ] **Dança** completa, e interromper no meio.
- [ ] **Ctrl+C** durante uma caminhada: o robô para.
- [ ] **Sair** encerra o programa.

| Se... | Ajuste |
|---|---|
| Tropeça ou cai | `VELOCIDADE_FRENTE` e `VELOCIDADE_LATERAL` para 2 |
| Anda demais ou de menos por toque (patrulha) | `PASSOS_POR_COMANDO` |
| Soco vai para o lado errado | `SENTIDO_LEVANTAR_BRACO` / `SENTIDO_DOBRAR_COTOVELO` |
| Ritmo da passada ruim | `PERIODO_PASSO` (1 a 5) |

### 4.1 Calibrar a meia-volta (só com `giro` liberado)

No modo livre, conte quantos giros curtos dão cerca de 180° e coloque o número em `REPEAT_GIRO_180`.

### Como o giro funciona

O `turn around` e o `TurnLeft`/`TurnRight` originais mexem o braço direito. O programa lê os dois últimos em `/opt/yanshee/lib/move/hts`, cria cópias sem os comandos dos servos 1, 2 e 3, envia ao robô e **apaga as cópias ao encerrar**. Os originais não são alterados. Se a conexão cair, as cópias sobram e são substituídas na próxima execução.

---

## Fase 5: Sensores

### 5.1 Ligar (robô **desligado**)

> ⚠️ **Com a placa de expansão encaixada**, confira onde os fios entram. O BCM 17 está no conector U11 (pino 3), mas o **BCM 27 não aparece na documentação da placa**. Os nomes `GPIO22`, `GPIO23` e `GPIO27` impressos nela seguem outra numeração e são os LEDs: não ligue o PIR no `GPIO27` da placa.

| Sensor | Pino do sensor | Pino da placa (físico) |
|---|---|---|
| Som KY-037/KY-038 | VCC | **3.3 V** (pino 1) |
| | GND | GND (pino 6) |
| | DO | GPIO 17 (pino 11) |
| PIR HC-SR501 | VCC | 5 V (pino 2) |
| | GND | GND (pino 9) |
| | OUT | GPIO 27 (pino 13) |

> ⚠️ **O sensor de som vai no 3.3 V, nunca no 5 V.** Em 5 V a saída DO manda 5 V para o GPIO e pode queimar o pino.

Passe os fios com folga pelo braço direito, sem prender nas juntas. Confira a ligação duas vezes antes de ligar o robô. **Depois de ligar, não mexa no braço direito**: o vigia usa a posição em que ele estiver quando o programa começar.

### 5.2 Ajustar

- **Som:** em silêncio, gire o trimpot azul até o LED "DO" do módulo apagar. Uma palma deve fazê-lo piscar.
- **PIR:** jumper em **L**, trimpot de tempo no mínimo, sensibilidade no meio. Espere **1 minuto** depois de ligar.

### 5.3 Conferir os sinais

```bash
sudo python3 -c "
import RPi.GPIO as G, time
G.setmode(G.BCM); G.setup(17, G.IN); G.setup(27, G.IN)
for i in range(50):
    print('som', G.input(17), '| pir', G.input(27)); time.sleep(0.2)
G.cleanup()"
```

O repouso deve ser `0` e o estímulo, `1`. O pulso do som é curto e nem toda palma aparece aqui. Se for o contrário (repouso `1`), use `SOM_ATIVO_EM_ALTO = False` ou `PIR_ATIVO_EM_ALTO = False`.

---

## Fase 6: Testes de fato

### Como a missão funciona

1. **Gravação:** você guia o robô (frente, passos laterais e, com `giro` liberado, giros) e aperta START.
2. **Patrulha:** do fim do trajeto ele vira 180°, volta ao início, vira de novo e refaz a gravação, parando cerca de 1,8 s depois de cada passo para escutar.
3. **Reação:** som ou movimento durante a pausa fazem o LED piscar vermelho e o robô dançar.
4. Ele encerra.

```bash
sudo python3 main.py
```

O que os sensores captam **enquanto o robô anda** é descartado. Espere ele parar antes de bater palma.

### Roteiro de testes

T1 a T4 são feitos **pelo celular** (`MODO_ENTRADA = "web"`), porque a página tem botões que simulam os sensores e um **PARAR PATRULHA**. De T5 em diante, volte para `MODO_ENTRADA = "controle"` (T6 e T7 podem usar qualquer um). A ré não existe na gravação.

| # | Teste | Como | Passa se | OK? |
|---|---|---|---|---|
| T1 | Gravação | ↑ ↑ ← ↑ e START | Cada toque move e aparece no trajeto | |
| T2 | Patrulha | Deixar uma ida e volta | Repete o caminho sem cair nem perder o rumo de forma grave | |
| T3 | Reação simulada | Botão **Som** | Termina o passo, LED vermelho, dança com música, encerra | |
| T4 | Parada | **PARAR PATRULHA** | Para sem dançar | |
| T5 | Falso positivo | Sensores ligados, silêncio, ninguém por perto, 2 idas e voltas | **Não** dança | |
| T6 | Som real | Palma durante uma pausa | Dança | |
| T7 | Movimento real | Passar na frente do PIR durante uma pausa | Dança | |
| T8 | Controle | Gravar e iniciar pelo controle | Igual ao T1 e T2 | |
| T9 | Braço direito | Observar em todos os testes | Nunca se mexeu; o vigia não disparou | |
| T10 | Repetição | T6 três vezes seguidas | Funciona nas três | |

Com o controle não há botão PARAR: use **Ctrl+C**.

### Registrar cada rodada

Anote data, bateria, `config.py` usado, piso, resultado de T1 a T10 e o que o terminal mostrou quando algo falhou. Para guardar a saída:

```bash
sudo python3 main.py 2>&1 | tee teste_$(date +%d%m_%H%M).log
```

No modo `teclado`, rode sem o `tee`.

### Encerrar o dia

```bash
sudo shutdown -h now
```

Espere desligar antes de tirar a energia. Se você ajustou o `config.py` no robô, copie os valores para o projeto no notebook (rode **no notebook**: `scp pi@IP_DO_ROBO:~/yanshee-patrulha/config.py .`), confira e faça o commit.

---

## Problemas comuns

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| `A caminhada ('passo') nao esta em MOVIMENTOS_LIBERADOS` | Diagnóstico não feito ou linha não copiada | Fase 3.2 |
| `Nao consegui ler os angulos do braco direito` | Serviço do robô não respondeu | Reinicie o robô; refaça 2.1 e 2.2 |
| `PARADA DE EMERGENCIA` | O braço direito se mexeu mais que o limite | Desligue, confira os fios, descubra o movimento. Não aumente o limite para contornar |
| Robô ficou agachado depois de um Ctrl+C | Saiu sem encerrar o modo de caminhada | `python3 -c "import robo; robo.iniciar(); robo.sair_da_caminhada()"` (alguém segurando) |
| A página não abre no celular | Redes diferentes ou rede isolada | Hotspot do celular |
| `Address already in use` | Execução anterior ainda aberta | `sudo pkill -f main.py; sudo pkill -f livre.py` |
| `Nenhum controle USB encontrado` | `xpad` não avisado, ou controle desligado | Fase 1.7; depois [MODOS_DE_TESTE.md](MODOS_DE_TESTE.md), item 1.3 |
| Botão faz a coisa errada | Mapeamento de outro controle ou modo | `sudo python3 teste_controle.py calibrar` |
| `Permission denied` em GPIO ou `/dev/input` | Faltou `sudo` | Use `sudo` |
| Dispara sozinho | Som sensível demais ou PIR estabilizando | Recalibre; aumente `TEMPO_ESTABILIZACAO` |
| Nunca dispara | Fio errado ou lógica invertida | Fase 5.3 |
| Dança sem som | Nenhuma música no robô | Fase 0.2 e 2.3 |
| `UnicodeEncodeError` | Acento em um `print` | Tire os acentos dos textos impressos (Python 3.5) |
| `SyntaxError` depois de editar | Recurso novo do Python (ex.: f-string) | O robô é 3.5: use `"{}".format()` |

---

## Parâmetros do `config.py`

| Parâmetro | Padrão | Para que serve |
|---|---|---|
| `MODO_ENTRADA` | `"controle"` | `"web"`, `"teclado"` ou `"fixo"` |
| `MOVIMENTOS_LIBERADOS` | `[]` | Preenchido pelo diagnóstico |
| `VELOCIDADE_FRENTE` / `VELOCIDADE_LATERAL` | 4 / 5 | 1 a 5 |
| `PASSOS_MAXIMOS` | 20 | Limite por vez ao segurar |
| `PASSOS_SOCO` | 4 poses | Soco |
| `PASSOS_POR_COMANDO` | 4 | Passos por toque |
| `PERIODO_PASSO` | 1 | Ritmo da caminhada |
| `REPEAT_GIRO_180` | 6 | Giro de meia-volta |
| `TEMPO_ESCUTA` | 1.5 s | Pausa escutando |
| `TEMPO_ESTABILIZACAO` | 0.3 s | Espera antes de escutar |
| `DURACAO_DANCA` / `AMPLITUDE_DANCA` | 20 s / 1.0 | Dança |
| `VOLUME_MUSICA` | 80 | 0 a 100 |
| `PORTA_WEB` | 8000 | Página do celular |
