# Modos de teste: controle e movimento livre

| Programa | Para quê | O robô se mexe? |
|---|---|---|
| `teste_controle.py` | Conferir e calibrar o controle | **Não** |
| `livre.py` | Andar à vontade e testar a dança | Sim |
| `coreografia.py` | Testar só a dança | Só braço esquerdo e cabeça |
| `teste_controle_simples.py` | Testar o controle e o robô num arquivo só | Sim |
| `calibrar_giro.py` | Calibrar o giro de 90° | Gira no lugar |
| `testar_deteccao.py` | Ver o que a câmera e os sensores detectam | **Não** |

Rode sempre de dentro da pasta do projeto, com `sudo`.

---

## 1. Teste e calibração do controle

Funciona com 8BitDo e controles genéricos ligados por USB (cabo ou receptor). Cada modelo, e cada **modo** do mesmo modelo, manda códigos diferentes. Por isso, calibre antes de usar.

### 1.1 Calibrar

```bash
sudo python3 teste_controle.py calibrar
```

O programa pede, um por um: cima, baixo, esquerda, direita, o analógico direito para os dois lados, START e os botões de **dançar**, **sair**, **soco**, **jab** e **chute**. Aperte e solte. No fim ele grava o `controle_mapa.json`.

- **Ctrl+C** cancela sem gravar.
- O arquivo é específico do controle: ele fica no robô e não vai para o git.
- **Recalibre** se trocar de controle ou mudar o modo dele.
- Para voltar ao padrão do `config.py`: `rm controle_mapa.json`.

### 1.2 Conferir

```bash
sudo python3 teste_controle.py
```

Cada aperto mostra o código recebido e o comando entendido:

```
tipo 3  codigo   1 (ABS_Y)  valor      0   comando: frente
tipo 1  codigo 289 (BTN_THUMB)  valor      1   comando: danca
```

Linhas com `comando: -` são normais ao soltar o botão. **Ctrl+C** mostra o resumo do que foi reconhecido e do que faltou.

### 1.3 Se o controle não aparecer

O programa lista os dispositivos que o robô enxerga.

1. O controle não está na lista: confira o cabo ou receptor e rode `lsusb` antes e depois de conectar.
2. Aparece no `lsusb`, mas não na lista: o sistema do robô pode não ter driver para o modo atual. Muitos 8BitDo têm mais de um modo (D-input, X-input, Switch). **Veja no manual do seu modelo como trocar** e teste outro; o D-input costuma ser o mais compatível com Linux antigo.
3. Há mais de um joystick: fixe `DEVICE_PATH` no `config.py` (ex.: `"/dev/input/event2"`).

---

## 2. Modo livre

Move o robô sem sensores e sem patrulha.

```bash
sudo python3 livre.py              # usa MODO_ENTRADA do config.py
sudo python3 livre.py controle     # só o controle; sem ele, encerra
sudo python3 livre.py web          # botões no celular
sudo python3 livre.py teclado      # pelo SSH
```

Sem argumento e sem controle conectado, o programa cai sozinho no `web`.

### Comandos

| Ação | Controle 8BitDo | Celular | Teclado (+ ENTER) |
|---|---|---|---|
| Frente / ré | direcional ou analógico esquerdo ↑ ↓ | ↑ ↓ | `w` / `s` |
| Passo lateral | ← → | ← → | `a` / `d` |
| **Girar** | analógico **direito** ← → | Girar | `z` / `c` |
| **Soco para o lado** (braço esquerdo) | **Y** | SOCO | `f` |
| **Jab para a frente** (braço esquerdo) | **B** | JAB | `j` |
| **Chute** (exige `"chute"` liberado) | **X** | CHUTE | `k` |
| Dançar / parar a dança | A | DANÇAR / PARAR | `m` |
| Sair | SELECT | SAIR | `q` |

- **No controle, segure** para andar e solte para parar. No celular e no teclado, cada toque dá `PASSOS_POR_COMANDO` passos.
- O giro é em blocos: segurando, repete; ao soltar, termina o bloco em andamento.
- Apertar Y ou B andando faz o robô parar antes do soco.
- A dança dura `DURACAO_DANCA` segundos. Apertar dançar ou sair encerra antes.

### Parar

- **Sair**: encerra normalmente.
- **Ctrl+C** no terminal: para na hora. Mantenha o terminal SSH à mão.

### Travas de segurança

As mesmas da missão:

- Andar exige `"passo"` em `MOVIMENTOS_LIBERADOS` (veja o `diagnostico.py`). Sem isso, as setas só avisam no terminal.
- Girar exige `"giro"` na mesma lista.
- A dança e o soco funcionam sem liberação, porque não comandam o braço direito.
- O vigia interrompe tudo se o braço direito sair do lugar. Se isso acontecer com o robô parado esperando comando, os movimentos param na hora, mas o programa só encerra no próximo comando.

---

## 3. Só a dança

```bash
sudo python3 coreografia.py
```

No primeiro teste, use `AMPLITUDE_DANCA = 0.5` no `config.py`. Se o braço esquerdo ou o cotovelo forem para o lado errado, troque `SENTIDO_LEVANTAR_BRACO` ou `SENTIDO_DOBRAR_COTOVELO` para `-1`. No fim, o programa mostra o maior desvio medido no braço direito.

---

## 4. Teste simples do controle

```bash
sudo python3 teste_controle_simples.py
sudo python3 teste_controle_simples.py girar   # com o giro no analógico direito
```

Um arquivo só, que não depende do resto do projeto nem da calibração. Serve para conferir o controle e o robô antes de qualquer outra coisa. **Desconecte os fios dos sensores.**

| Botão (segurando) | Ação |
|---|---|
| Direcional | Anda; esquerda e direita são passos laterais |
| Analógico direito | Gira (só com `girar` no comando) |
| Y / B / X | Soco para o lado / jab / chute |
| LT / RT | Ombro esquerdo |
| LB / RB | Cotovelo esquerdo |
| L3 / R3 | Rotação do ombro esquerdo (programe L4 = L3 e R4 = R3 no controle) |
| A | Agacha; de novo, levanta |

Se aparecer `evdev nao instalado`: `sudo apt-get install python3-evdev`. Como os outros programas, ele desliga o levantar-sozinho.
