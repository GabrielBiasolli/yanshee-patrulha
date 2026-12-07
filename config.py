# -*- coding: utf-8 -*-
"""Todas as constantes configuraveis do projeto. Ajuste aqui, nao no codigo."""

ROBO_IP = "127.0.0.1"

# --- Modo de entrada da Fase 1 (gravacao do trajeto) --------------------------
#  "controle" -> controle USB 8-bit via evdev (modo final)
#  "web"      -> pagina no celular com setas, START, simulacao dos sensores
#                e botao PARAR (melhor modo para testar andando junto)
#  "teclado"  -> digita os comandos no terminal/SSH (teste sem controle)
#                w = frente | a = esquerda | d = direita | p = START
#                (modo livre: s = tras | m = dancar | q = sair)
#  "fixo"     -> pula a gravacao e patrulha direto o TRAJETO_FIXO
# Se o controle (ou o evdev) nao for encontrado, o programa cai sozinho no
# modo "web" em vez de travar.
MODO_ENTRADA = "controle"
TRAJETO_FIXO = ["frente", "frente", "esquerda", "frente"]
PORTA_WEB = 8000   # modo web: http://<IP_DO_ROBO>:8000 no celular

# --- Sensores (numeracao BCM) -----------------------------------------------
# ATENCAO: o GPIO do Raspberry Pi aceita no maximo 3.3 V.
#  - KY-037/KY-038: alimente em 3.3 V (pino fisico 1). Em 5 V a saida DO sai
#    em 5 V e pode queimar o pino. Calibre o limiar no trimpot azul.
#  - HC-SR501: pode ser alimentado em 5 V; a saida OUT ja e 3.3 V.
#    Use o jumper em "L" (disparo unico) e o trimpot de tempo no minimo.
#    Ele precisa de ~1 min apos ligar para estabilizar: a fase de
#    teach-in costuma cobrir esse tempo.
PINO_SOM = 17   # pino fisico 11
PINO_PIR = 27   # pino fisico 13
SOM_ATIVO_EM_ALTO = True   # alguns clones do KY-037 sao ativos em LOW: use False
PIR_ATIVO_EM_ALTO = True

# --- Controle USB (8BitDo ou generico, via evdev) ----------------------------
# None = procura sozinho o primeiro joystick/gamepad conectado.
# Se tiver mais de um, fixe o caminho, ex.: "/dev/input/event2"
# (descubra com "sudo python3 teste_controle.py").
DEVICE_PATH = None

# NAO ADIVINHE OS CODIGOS: rode "sudo python3 teste_controle.py calibrar".
# A calibracao grava o controle_mapa.json, que tem prioridade sobre os valores
# abaixo. Estes so valem sem calibracao (o HAT 16/17 tambem e aceito).
EIXO_HORIZONTAL = 0     # ABS_X   (esquerda / direita)
EIXO_VERTICAL = 1       # ABS_Y   (cima / baixo)
BOTAO_START = 297       # inicia a patrulha
BOTAO_DANCA = 289       # modo livre: dancar
BOTAO_SAIR = 296        # modo livre: sair
BOTAO_SOCO = 308        # modo livre: soco para o lado (Y no xpad)
BOTAO_JAB = 305         # modo livre: jab para a frente (B no xpad)
BOTAO_CHUTE = 307       # modo livre: chute (X no xpad)
EIXO_GIRO = 3           # analogico direito, horizontal (8BitDo no xpad)

# --- Tempos ------------------------------------------------------------------
TEMPO_ESCUTA = 2.0          # s parado observando a cada passo
TEMPO_ESTABILIZACAO = 0.5   # s de espera apos o passo, para o robo parar de balancar
INTERVALO_LEITURA = 0.02    # s entre leituras dos sensores durante a escuta

# --- Deteccao ----------------------------------------------------------------
USAR_CAMERA = True          # cartao vermelho mostrado para a camera do robo
COR_DO_CARTAO = "red"       # nome da cor na YanAPI
LEITURAS_CARTAO = 1         # leituras seguidas com a cor; 2 se houver alarme falso
TEMPO_MAXIMO_LEITURA = 3.0  # s de espera por cada leitura da camera

# --- SEGURANCA DO BRACO DIREITO ---------------------------------------------
# O braco direito NUNCA pode se mexer (os fios dos sensores passam por ali).
# Tres camadas de protecao:
#  1. robo.py recusa qualquer comando de servo do braco direito.
#  2. Caminhada, giro e movimentos pre-gravados so rodam se estiverem em
#     MOVIMENTOS_LIBERADOS. Para incluir outro, rode
#     "sudo python3 diagnostico.py" (com os fios DESCONECTADOS).
#  3. Um vigia le os angulos do braco direito o tempo todo; se ele sair do
#     lugar mais que LIMITE_DESVIO_GRAUS, para tudo na hora (sem resetar).
BRACO_DIREITO = ("RightShoulderRoll", "RightShoulderFlex", "RightElbowFlex")

# Valores possiveis: "passo" (caminhada por passos, sem balancar os bracos),
# "giro" e "chute" (copias sem o braco direito) e "reset" (posicao padrao).
# "passo" e "giro" foram validados no robo com o teste_controle_simples.py.
# "reset" fica de fora: mexe o robo inteiro e nao foi testado.
# Se trocar de robo, volte para [] e rode o diagnostico.
MOVIMENTOS_LIBERADOS = ["passo", "giro"]

LIMITE_DESVIO_GRAUS = 5     # tolerancia para o ruido de leitura do servo
INTERVALO_VIGIA = 0.1       # s entre leituras do braco direito

# --- Caminhada (YanAPI.sync_do_motion_gait, sempre com wave=False) ---------------
VELOCIDADE_FRENTE = 2       # 1 a 5
VELOCIDADE_LATERAL = 3      # 1 a 5; se o passo lateral sair invertido, use -3
PASSOS_POR_COMANDO = 16     # passos por toque (patrulha e gravacao)
PASSOS_MAXIMOS = 20         # modo livre, segurando: limite por vez
DESCANSO_MARCHA = 3.0       # s parado ate sair do modo de caminhada
PERIODO_PASSO = 1           # 1 a 5 (ritmo da caminhada)

# Giro: so e usado se "giro" estiver em MOVIMENTOS_LIBERADOS (analogico
# direito, ou botoes de girar). Sem ele, a volta da patrulha e feita de re.
GIRO_90_PADRAO = 2          # repeticoes por giro SEM calibracao
# CALIBRE no robo (grava sozinho): sudo python3 calibrar_giro.py
PASTAS_HTS = ["/opt/yanshee/lib/move/hts", "/mnt/1xrobot/res/hts",
              "/home/pi/Documents/motions"]

# Chute (botao X): primeiro movimento da lista que existir em PASTAS_HTS.
CHUTES = ["Football_LKick", "ShootLeft", "Football_RKick", "ShootRight"]

# --- Danca de alerta (coreografia propria: so braco ESQUERDO e cabeca) -------
DURACAO_DANCA = 20          # s
AMPLITUDE_DANCA = 1.0       # 0.5 = metade dos angulos (use no primeiro teste)
# O braco esquerdo levanta para o LADO. Se for para o sentido errado, use -1.
SENTIDO_LEVANTAR_BRACO = 1
# Se o cotovelo esquerdo dobrar para o lado errado, use -1.
SENTIDO_DOBRAR_COTOVELO = 1

# --- Soco (braco ESQUERDO, botao Y no modo livre) ----------------------------
# (ombro, cotovelo, ms): graus a partir da pose atual. Usa os mesmos
# SENTIDO_* da danca.
PASSOS_SOCO = [(30, 60, 400), (90, 0, 200), (90, 0, 300), (0, 0, 600)]

# Jab para a frente (botao B).
# (ombro, cotovelo, ms): angulos ABSOLUTOS do LeftShoulderRoll e LeftElbowFlex.
# Ombro: 90 = repouso, 180 = para a frente. Cotovelo: 15 = esticado.
PASSOS_JAB = [(115, 100, 300), (170, 15, 200), (170, 15, 200), (115, 100, 250)]

# --- Musica da danca -----------------------------------------------------------
# Coloque o arquivo .mp3 ou .wav em ARQUIVO_MUSICA (pasta musica/ do projeto):
# na primeira vez ele e enviado para o robo. Se nao achar, usa a primeira
# musica que ja estiver no robo.
NOME_MUSICA = "danca.mp3"
ARQUIVO_MUSICA = "musica/danca.mp3"
VOLUME_MUSICA = 80          # 0 a 100

# --- Yanshee Expansion Board Rev. 1.0 (placa.py) -----------------------------
PLACA_EXPANSAO = True        # False se o robo estiver sem a placa
PLACA_LED_R = 6              # numeracao BCM
PLACA_LED_G = 13
PLACA_LED_B = 16
PLACA_TECLAS = (5, 4)        # KEY1 e KEY2: param a patrulha
PLACA_OLED_ENDERECO = 0x3C   # confira com: sudo i2cdetect -y 1
PLACA_OLED_MODELO = "SSD1306"   # ou "SH1106" se a imagem sair errada

# LED do botao do peito: (cor, modo)
LED_ALERTA = ("red", "blink")
LED_NORMAL = ("green", "on")
