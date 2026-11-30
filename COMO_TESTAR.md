# Como testar a patrulha no Yanshee

Um roteiro do zero até o teste completo, dividido em etapas. Cada etapa testa uma coisa nova sobre a anterior: se algo falhar, você sabe onde procurar.

| Etapa | O que testa | Precisa de |
|---|---|---|
| 1. Preparar | Acesso ao robô, instalação | PC, robô no Wi-Fi |
| 2. Checagens paradas | Dança e giro, sem patrulha | Só o robô |
| 3. Teste pelo celular | Gravação, patrulha, reação | Celular |
| 4. Sensores reais | Som, PIR, anti-falso positivo | Sensores ligados |
| 5. Controle 8-bit | A versão final | Controle USB |

Dá para parar a qualquer momento com **Ctrl+C** no terminal: o robô volta à posição padrão e o GPIO é liberado.

---

## Antes de começar

- Robô com bateria carregada.
- Um PC ou notebook com terminal. No Windows, o PowerShell já tem `ssh` e `scp`.
- Um celular, para as etapas 3 e 4.
- **Chão plano e livre**, com uns 2 metros em volta e longe de beiradas de mesa. O robô vai andar sozinho.

---

## Etapa 1: Preparar o robô

### 1.1 Conectar no Wi-Fi e descobrir o IP

1. Pelo app do Yanshee, conecte o robô na mesma rede Wi-Fi do PC.
2. Anote o **IP do robô**, que aparece no app (ex.: `192.168.0.42`).

> Se a rede da faculdade bloquear a comunicação entre aparelhos, use o **hotspot do celular**: conecte o robô e o PC (e depois o celular) nele.

### 1.2 Entrar no robô por SSH

```bash
ssh pi@192.168.0.42
```

O usuário costuma ser `pi` e a senha padrão costuma ser `raspberry`. Se não funcionar, confira com o professor ou no manual do robô.

### 1.3 Baixar o projeto

**Com internet no robô:**

```bash
git clone https://github.com/GabrielBiasolli/yanshee-patrulha.git
cd yanshee-patrulha
```

**Sem internet no robô:** copie do PC. Rode isto **no PC**, não no robô:

```bash
scp -r C:/caminho/para/yanshee-patrulha pi@192.168.0.42:~/yanshee-patrulha
```

Depois, no robô: `cd ~/yanshee-patrulha`

**Já clonou antes?** Só atualize: `git pull`

### 1.4 Instalar as dependências

```bash
./instalar.sh
```

No fim, ele mostra:

```
[+] evdev OK
[+] YanAPI OK
[+] RPi.GPIO OK
```

- Se aparecer `Permission denied`, rode `sh instalar.sh`.
- Se o `evdev` não instalar (sem internet, por exemplo), **pode seguir**: sem ele o programa usa o celular no lugar do controle. Só a etapa 5 depende dele.

---

## Etapa 2: Checagens com o robô parado

Antes de deixar o robô patrulhar, confira as duas coisas que mais variam de robô para robô.

### 2.1 Nome da dança

Liste os movimentos salvos no robô:

```bash
python3 -c "import YanAPI; YanAPI.yan_api_init('127.0.0.1'); print(YanAPI.get_motion_list_value())"
```

Procure a dança da Shakira na lista e teste-a sozinha, trocando `NOME` pelo nome exato:

```bash
python3 -c "import YanAPI; YanAPI.yan_api_init('127.0.0.1'); print(YanAPI.sync_play_motion(name='NOME'))"
```

Se o nome for diferente de `WakaWaka`, ajuste no `config.py`:

```bash
nano config.py
```

Altere a linha `NOME_DANCA_SHAKIRA = "WakaWaka"`. Para salvar: **Ctrl+O**, **Enter**, **Ctrl+X**.

> Se você esquecer, o programa procura sozinho um nome com "waka" ou "shakira" e avisa no terminal qual escolheu.

### 2.2 Calibrar o giro de 180°

Com o robô no chão, rode:

```bash
python3 -c "import YanAPI; YanAPI.yan_api_init('127.0.0.1'); YanAPI.sync_play_motion(name='turn around', direction='left', repeat=6)"
```

- Girou menos de 180°: aumente o `repeat`.
- Girou mais: diminua.

Repita até acertar e coloque o valor em `REPEAT_GIRO_180` no `config.py`.

---

## Etapa 3: Teste completo pelo celular

O primeiro teste do programa inteiro, sem sensores e sem controle. Os sensores são simulados por botões na página.

### 3.1 Rodar

**Deixe o controle USB desconectado.** Sem ele, o programa abre a página do celular sozinho.

```bash
sudo python3 main.py
```

O terminal mostra algo assim:

```
[+] Danca de alerta: 'WakaWaka'
[!] Nenhum controle USB encontrado. Ele esta conectado?
[!] Usando o modo web (celular) no lugar do controle.
[+] Modo web: abra no celular  http://192.168.0.42:8000
    (o celular precisa estar na mesma rede Wi-Fi do robo)
```

As duas linhas com `[!]` são esperadas aqui.

### 3.2 Abrir a página

No navegador do celular, abra o endereço mostrado no terminal. A página tem:

- **Status** no topo: a fase, o passo atual e o trajeto, atualizados a cada segundo.
- **Setas** (↑ frente, ← esquerda, → direita) e **START**.
- **Som** e **Movimento**: simulam os sensores.
- **PARAR PATRULHA**: encerra sem dançar.

### 3.3 Gravar o trajeto

1. Aperte, por exemplo, **↑ ↑ ← ↑**. A cada toque o robô executa o passo e o status mostra o trajeto crescendo.
2. Espere o robô terminar um passo antes de apertar o próximo. O que for apertado durante o movimento é descartado de propósito.
3. Aperte **START**.

### 3.4 Observar a patrulha

O robô deve:

1. Refazer o trajeto. Depois de **cada passo**, ele para por cerca de 1,8 s: é a pausa em que escuta os sensores.
2. No fim, girar 180°.
3. Fazer o caminho de volta, com a ordem invertida e esquerda e direita trocadas.
4. Repetir a ida e a volta indefinidamente.

Deixe rodar pelo menos uma ida e uma volta completas.

### 3.5 Testar a reação

Aperte **Som** (ou **Movimento**). No fim do passo em andamento, o robô deve:

1. Piscar o LED do peito em vermelho.
2. Dançar.
3. Voltar à posição padrão.
4. Encerrar o programa. O terminal mostra `Missao concluida` e `GPIO liberado`.

### 3.6 Testar o PARAR

Rode `sudo python3 main.py` de novo, grave um trajeto curto, aperte START e, durante a patrulha, aperte **PARAR PATRULHA**. O robô deve terminar o passo, voltar à posição padrão **sem dançar** e encerrar.

✅ Se tudo isso funcionou, a lógica do programa está certa no robô.

---

## Etapa 4: Sensores reais

### 4.1 Ligar os sensores

**Desligue o robô antes de mexer nos fios.**

| Sensor | Pino do sensor | Pino da placa (físico) |
|---|---|---|
| Som KY-037/KY-038 | VCC | **3.3 V** (pino 1) |
| | GND | GND (pino 6) |
| | DO | GPIO 17 (pino 11) |
| PIR HC-SR501 | VCC | 5 V (pino 2) |
| | GND | GND (pino 9) |
| | OUT | GPIO 27 (pino 13) |

> ⚠️ **O sensor de som vai no 3.3 V, nunca no 5 V.** Em 5 V a saída DO manda 5 V para o GPIO e pode queimar o pino. O PIR pode ir no 5 V, porque a saída dele já é 3.3 V.

### 4.2 Ajustar os sensores

- **KY-037 (som):** com o ambiente em silêncio, gire o parafuso do trimpot azul até o LED "DO" do módulo **apagar**. Depois bata palma: ele deve **piscar**. Se ficar sempre aceso, o sensor dispara o tempo todo.
- **HC-SR501 (PIR):**
  - Coloque o jumper na posição **L** (disparo único).
  - Gire o trimpot de **tempo** todo no mínimo e deixe o de sensibilidade no meio.
  - Depois de ligado, ele leva **cerca de 1 minuto** para estabilizar. Nesse tempo dispara sozinho, e é normal.

### 4.3 Conferir os sinais sem o robô andar

Este comando mostra os dois sinais por 10 segundos (`som` e `pir`, 0 ou 1):

```bash
sudo python3 -c "
import RPi.GPIO as G, time
G.setmode(G.BCM); G.setup(17, G.IN); G.setup(27, G.IN)
for _ in range(50):
    print('som', G.input(17), '| pir', G.input(27)); time.sleep(0.2)
G.cleanup()"
```

- Passe a mão na frente do PIR: o `pir` deve virar 1 por alguns segundos.
- Bata palmas seguidas: o `som` deve piscar 1. O pulso dele é curto, então nem toda palma aparece aqui. No programa principal não tem esse problema.
- **Se o sinal ficar 1 em repouso e cair para 0 com o estímulo**, o seu sensor é ativo em nível baixo. Coloque `SOM_ATIVO_EM_ALTO = False` (ou `PIR_ATIVO_EM_ALTO = False`) no `config.py`.

### 4.4 Testar com a patrulha

Rode `sudo python3 main.py`, grave um trajeto pelo celular e aperte START.

1. **Teste de falso positivo:** deixe o robô patrulhar umas 2 idas e voltas **sem ninguém por perto e em silêncio**. Ele **não** pode dançar. Se dançar sozinho, veja "Dispara sozinho" na tabela de problemas.
2. **Teste de som:** durante uma pausa, bata uma palma forte. O robô deve dançar.
3. **Teste de movimento:** rode de novo e, durante uma pausa, passe na frente do PIR. O robô deve dançar.

> Os sensores só contam **durante as pausas**. O que acontece enquanto o robô anda é descartado, porque o barulho dos próprios servos dispararia o sensor de som. Então espere o robô parar antes de bater palma.

---

## Etapa 5: Controle 8-bit (versão final)

### 5.1 Conferir os códigos dos botões

Conecte o controle USB no robô e rode:

```bash
sudo evtest
```

1. Escolha o número do controle na lista (algo como "USB Gamepad").
2. Aperte cada botão e anote o que aparece. Por exemplo:

```
type 3 (EV_ABS), code 1 (ABS_Y), value 0      <- seta para cima
type 3 (EV_ABS), code 0 (ABS_X), value 0      <- seta para a esquerda
type 3 (EV_ABS), code 0 (ABS_X), value 255    <- seta para a direita
type 1 (EV_KEY), code 297 (BTN_BASE4), value 1  <- START
```

3. Saia com **Ctrl+C**.

Compare com o `config.py`:

| Se o seu controle mostrar... | Ajuste no config.py |
|---|---|
| START com código diferente de 297 | `BOTAO_START` |
| Setas como `ABS_HAT0X` / `ABS_HAT0Y` com valores -1 / 1 | `EIXO_HORIZONTAL = 16`, `EIXO_VERTICAL = 17`, `VALOR_EIXO_MIN = -1`, `VALOR_EIXO_MAX = 1` |
| Seta para cima com valor 255 em vez de 0 | Troque os valores de `VALOR_EIXO_MIN` e `VALOR_EIXO_MAX` |

### 5.2 Rodar

```bash
sudo python3 main.py
```

O terminal deve mostrar `[+] Controle: USB Gamepad (/dev/input/eventX)`. Grave o trajeto com o direcional, aperte START e repita os testes da etapa 4.

> Sem o controle, o botão PARAR do celular não existe. Para interromper, use **Ctrl+C** no terminal.

---

## Ajustes no config.py

| Parâmetro | Padrão | Quando mudar |
|---|---|---|
| `TEMPO_ESCUTA` | 1.5 s | Mais tempo de pausa escutando a cada passo |
| `TEMPO_ESTABILIZACAO` | 0.3 s | Aumente se dispara logo depois de cada passo |
| `VELOCIDADE` | `"normal"` | Use `"slow"` se o robô tropeçar |
| `REPEAT_PASSO` | 1 | Mais passos por comando |
| `REPEAT_GIRO_180` | 6 | Calibrado na etapa 2.2 |
| `NOME_DANCA_SHAKIRA` | `"WakaWaka"` | Conferido na etapa 2.1 |
| `MODO_ENTRADA` | `"controle"` | `"web"` força o celular mesmo com o controle ligado |
| `PORTA_WEB` | 8000 | Se a porta estiver ocupada |

---

## Problemas comuns

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| A página não abre no celular | Celular e robô em redes diferentes, ou a rede isola os aparelhos | Use o hotspot do celular (etapa 1.1) |
| `Address already in use` | Uma execução anterior ainda está rodando | `sudo pkill -f main.py` e rode de novo |
| `Nenhum controle USB encontrado` | Controle desconectado ou não reconhecido | Reconecte; `ls /dev/input/by-id/` deve listar algo com "joystick" |
| `evdev nao instalado` | `instalar.sh` não rodou ou falhou | Rode `./instalar.sh` com internet; ou siga pelo celular |
| `Permission denied` em GPIO ou `/dev/input` | Rodou sem `sudo` | `sudo python3 main.py` |
| Dispara sozinho durante a patrulha | Sensor de som sensível demais, ou o PIR ainda estabilizando | Recalibre o trimpot (4.2), aumente `TEMPO_ESTABILIZACAO`, espere 1 min após ligar o PIR |
| Nunca dispara com o sensor real | Fio no pino errado ou nível lógico invertido | Teste da etapa 4.3; ajuste `SOM_ATIVO_EM_ALTO` / `PIR_ATIVO_EM_ALTO` |
| O PIR demora para disparar de novo | Tempo de retenção do HC-SR501 | Trimpot de tempo no mínimo e jumper em L |
| `Danca 'WakaWaka' nao encontrada` | Nome diferente no robô | Etapa 2.1 |
| Uma seta faz o passo errado | Códigos do controle diferentes | Etapa 5.1 |
| O robô tropeça ou cai | Chão irregular ou velocidade alta | Chão liso e firme; `VELOCIDADE = "slow"` |
| Erro `UnicodeEncodeError` | Texto com acento num `print` que você editou | Tire os acentos dos textos impressos (limitação do Python 3.5 do robô) |
