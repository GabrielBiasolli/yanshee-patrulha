#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Teste simples: o controle USB movendo o robo. Arquivo independente.

    sudo python3 teste_controle_simples.py          # so anda
    sudo python3 teste_controle_simples.py girar    # analogico direito gira

SEGURE o direcional para andar e solte para parar. Ctrl+C encerra.
Botao Y: soco para o lado. Botao B: jab para a frente (braco esquerdo).
Botao X: chute (movimento pronto do robo, copiado sem o braco direito).

Braco ESQUERDO, segurando (o botao da esquerda gira num sentido, o da direita
no oposto):
    LT / RT   ombro (LeftShoulderFlex: levanta para o lado)
    LB / RB   cotovelo
    L3 / R3   rotacao do ombro (LeftShoulderRoll: frente / tras)
No 8BitDo, programe L4 = L3 e R4 = R3 no proprio controle.

Botao A: agacha; A de novo levanta. Agachado, o resto fica bloqueado.

DESCONECTE os fios dos sensores: este teste nao passa pelo diagnostico do
braco direito. O teste para se o braco direito sair do lugar.

Modo "girar": usa uma COPIA do giro do proprio robo (TurnLeft/TurnRight) em
que os tres servos do braco direito sao marcados como "nao mexer" (0xFF no
arquivo .hts). O original nao e alterado, e a copia e apagada do robo ao
encerrar: nada fica desativado depois do teste. O braco continua vigiado e o
movimento e interrompido se ele sair do lugar. Ainda precisa ser confirmado
no robo.

Python 3.5. Textos sem acento de proposito.
"""

import io
import os
import sys
import tempfile
import time

try:
    from evdev import InputDevice, ecodes, list_devices
except ImportError:
    sys.exit("evdev nao instalado: sudo apt-get install python3-evdev")

import YanAPI

# o robo responde em chines: nao deixar um print() derrubar o programa
if hasattr(sys.stdout, "buffer"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding=sys.stdout.encoding,
                                  errors="backslashreplace", line_buffering=True)

VELOCIDADE_FRENTE = 4    # 1 a 5 (se tropecar, use 3)
VELOCIDADE_LATERAL = 5   # 1 a 5
PASSOS_MAXIMOS = 20      # por vez; limita a caminhada se o programa morrer
DESCANSO = 3.0           # s parado ate sair do modo de caminhada
LIMITE_GRAUS = 5
BOTAO_SOCO = 308         # Y no 8BitDo (xpad)
# Se o braco esquerdo for para tras, ou o cotovelo dobrar ao contrario: -1.
SENTIDO_OMBRO = 1
SENTIDO_COTOVELO = 1
# (ombro, cotovelo, ms): graus a partir da pose em que o braco esta
SOCO = [(30, 60, 200), (90, 0, 200), (0, 0, 300)]
EIXO_GIRO = 3            # analogico direito, horizontal (ABS_RX no xpad)
VELOCIDADE_GIRO = "normal"  # "slow", "normal", "fast" ou "very fast"
BRACO_DIREITO = ["RightShoulderRoll", "RightShoulderFlex", "RightElbowFlex"]

# direcao -> (velocidade para frente, velocidade lateral)
MARCHA = {
    "frente": (VELOCIDADE_FRENTE, 0),
    "tras": (-VELOCIDADE_FRENTE, 0),
    "esquerda": (0, VELOCIDADE_LATERAL),
    "direita": (0, -VELOCIDADE_LATERAL),
}
# comando -> (movimento original do robo, nome da copia sem o braco direito)
GIRO = {"girar_esquerda": ("TurnLeft", "TurnLeft_semBD"),
        "girar_direita": ("TurnRight", "TurnRight_semBD")}
PASTAS_HTS = ["/opt/yanshee/lib/move/hts", "/mnt/1xrobot/res/hts",
              "/home/pi/Documents/motions"]
REGISTRO = 33            # bytes por registro do arquivo .hts

# Direcional enviado como botoes (BTN_DPAD_*), usado por alguns controles.
BOTOES_DPAD = {544: "frente", 545: "tras", 546: "esquerda", 547: "direita"}


# (ombro, cotovelo, ms): angulos ABSOLUTOS do LeftShoulderRoll e LeftElbowFlex.
# Ombro: 90 = repouso, 180 = para a frente. Cotovelo: 15 = esticado.
BOTAO_JAB = 305          # B no 8BitDo (xpad)
JAB = [(115, 100, 200), (170, 15, 200), (115, 100, 200)]
BOTAO_CHUTE = 307        # X no 8BitDo (xpad)
VELOCIDADE_CHUTE = "fast"  # "slow", "normal" ou "fast"
# primeiro que existir no robo
CHUTES = ["Football_LKick", "ShootLeft", "Football_RKick", "ShootRight"]
COPIA_CHUTE = "Chute_semBD"
# botao -> (servo do braco esquerdo, sentido)
JUNTAS_BOTOES = {310: ("LeftElbowFlex", -1), 311: ("LeftElbowFlex", 1),      # LB RB
                 317: ("LeftShoulderRoll", -1), 318: ("LeftShoulderRoll", 1)}  # L3 R3
# gatilhos sao eixos: ABS_Z (LT) e ABS_RZ (RT)
JUNTAS_GATILHOS = {2: ("LeftShoulderFlex", -1), 5: ("LeftShoulderFlex", 1)}
GRAUS_POR_PASSO = 8      # velocidade do braco enquanto segura
BOTAO_AGACHAR = 304      # A no 8BitDo (xpad)
# primeiro que existir no robo
AGACHAMENTOS = ["Crouch", "crouch", "EnterEnergySavingSquat"]
COPIA_AGACHAR = "Agachar_semBD"
PERNAS = ["RightHipLR", "RightHipFB", "RightKneeFlex", "RightAnkleFB",
          "RightAnkleUD", "LeftHipLR", "LeftHipFB", "LeftKneeFlex",
          "LeftAnkleFB", "LeftAnkleUD"]


def achar_controle():
    for caminho in list_devices():
        dispositivo = InputDevice(caminho)
        botoes = dispositivo.capabilities().get(ecodes.EV_KEY, [])
        if any(0x120 <= codigo < 0x140 for codigo in botoes):
            return dispositivo
    sys.exit("Nenhum controle USB encontrado. Rodou com sudo? Esta conectado?")


def atualizar(evento, faixas, apertados):
    """Guarda em `apertados` o que esta sendo segurado no direcional."""
    if evento.type == ecodes.EV_KEY and evento.code in BOTOES_DPAD:
        chave = ("botao", evento.code)
        sentido = BOTOES_DPAD[evento.code] if evento.value else None
    elif (evento.type == ecodes.EV_ABS and evento.code in (0, 1, 16, 17)
          and evento.code in faixas):
        # 0/1 = eixo analogico principal; 16/17 = HAT
        chave = ("eixo", evento.code)
        minimo, maximo = faixas[evento.code]
        posicao = ((evento.value - (minimo + maximo) / 2.0)
                   / ((maximo - minimo) / 2.0))
        if abs(posicao) < 0.6:
            sentido = None
        elif evento.code in (1, 17):
            sentido = "frente" if posicao < 0 else "tras"
        else:
            sentido = "esquerda" if posicao < 0 else "direita"
    elif (evento.type == ecodes.EV_ABS and evento.code == EIXO_GIRO
          and evento.code in faixas):
        chave = ("eixo", evento.code)
        minimo, maximo = faixas[evento.code]
        posicao = ((evento.value - (minimo + maximo) / 2.0)
                   / ((maximo - minimo) / 2.0))
        if abs(posicao) < 0.6:
            sentido = None
        else:
            sentido = "girar_esquerda" if posicao < 0 else "girar_direita"
    else:
        return
    if sentido:
        apertados[chave] = sentido
    else:
        apertados.pop(chave, None)


def angulos_braco():
    dados = YanAPI.get_servos_angles(BRACO_DIREITO)["data"]
    return [int(dados[nome]) for nome in BRACO_DIREITO]


def estado_marcha():
    return YanAPI.get_motion_gait_state().get("data", {}).get("status")


def esperar(condicao, limite):
    """Espera com limite de tempo (a espera da YanAPI nao tem limite)."""
    fim = time.time() + limite
    while time.time() < fim:
        if condicao():
            return
        time.sleep(0.2)
    print("  (sem confirmacao do robo em {} s; seguindo)".format(limite))


def comecar_marcha(comando):
    frente, lado = MARCHA[comando]
    resposta = YanAPI.control_motion_gait(
        speed_v=frente, speed_h=lado, steps=PASSOS_MAXIMOS, period=1,
        wave=False)
    if resposta.get("code") != 0:
        print("  o robo recusou: {}".format(resposta))


def parar_marcha():
    YanAPI.control_motion_gait(period=0)


def sair_da_marcha():
    YanAPI.exit_motion_gait()
    esperar(lambda: estado_marcha() in (7, 8), 8)


def sem_braco_direito(dados):
    """Copia de um .hts com os servos 1, 2 e 3 (braco direito) em 0xFF.

    Formato: cabecalho de 33 bytes, um registro de 33 bytes por quadro e um
    final de 33 bytes. No quadro: FB BF ... angulos dos servos 1 a 17 nos
    bytes 8 a 24, soma dos bytes 2 a 30 no byte 31 e ED no byte 32.
    """
    if len(dados) < 3 * REGISTRO or len(dados) % REGISTRO:
        raise ValueError("tamanho inesperado")
    novo = bytearray(dados)
    for inicio in range(REGISTRO, len(novo) - REGISTRO, REGISTRO):
        quadro = novo[inicio:inicio + REGISTRO]
        if (quadro[0], quadro[1], quadro[32]) != (0xFB, 0xBF, 0xED) \
                or sum(quadro[2:31]) & 0xFF != quadro[31]:
            raise ValueError("quadro em formato desconhecido")
        quadro[8:11] = b"\xff\xff\xff"
        quadro[31] = sum(quadro[2:31]) & 0xFF
        novo[inicio:inicio + REGISTRO] = quadro
    return bytes(novo)


def achar_hts(nome):
    for pasta in PASTAS_HTS:
        caminho = os.path.join(pasta, nome + ".hts")
        if os.path.exists(caminho):
            return caminho
    return None


def preparar_copia(candidatos, copia, rotulo):
    """Envia a copia do primeiro movimento encontrado, sem o braco direito."""
    for original in candidatos:
        caminho = achar_hts(original)
        if caminho is None:
            continue
        try:
            with open(caminho, "rb") as arquivo:
                dados = sem_braco_direito(arquivo.read())
        except (IOError, ValueError) as erro:
            print("Nao consegui copiar {}: {}".format(caminho, erro))
            continue
        novo = os.path.join(tempfile.mkdtemp(), copia + ".hts")
        with open(novo, "wb") as arquivo:
            arquivo.write(dados)
        YanAPI.delete_motion(copia)
        resposta = YanAPI.upload_motion(novo)
        if resposta.get("code") != 0:
            print("O robo recusou o envio ({}): {}".format(rotulo, resposta))
            return False
        print("{} pronto (copia de {} sem o braco direito)".format(rotulo,
                                                                   original))
        return True
    print("{}: nenhum arquivo encontrado entre {}.".format(rotulo, candidatos))
    return False


def preparar_giros():
    """Cria e envia as copias dos giros. Devolve True se as duas deram certo."""
    for original, copia in GIRO.values():
        caminho = achar_hts(original)
        if caminho is None:
            print("Nao achei {}.hts em {}".format(original, PASTAS_HTS))
            return False
        try:
            with open(caminho, "rb") as arquivo:
                dados = sem_braco_direito(arquivo.read())
        except (IOError, ValueError) as erro:
            print("Nao consegui copiar {}: {}".format(caminho, erro))
            return False
        novo = os.path.join(tempfile.mkdtemp(), copia + ".hts")
        with open(novo, "wb") as arquivo:
            arquivo.write(dados)
        YanAPI.delete_motion(copia)     # versao de uma execucao anterior
        resposta = YanAPI.upload_motion(novo)
        if resposta.get("code") != 0:
            print("O robo recusou o envio: {}".format(resposta))
            return False
        print("Giro sem o braco direito pronto: {}".format(copia))
    return True


def remover_giros():
    """Apaga as copias: a exclusao do braco vale so durante este teste."""
    for copia in [c for _, c in GIRO.values()] + [COPIA_CHUTE, COPIA_AGACHAR]:
        try:
            YanAPI.delete_motion(copia)
        except Exception as erro:
            print("Nao consegui apagar {}: {}".format(copia, erro))


def braco_mexeu(inicial):
    desvio = max(abs(a - b) for a, b in zip(angulos_braco(), inicial))
    return desvio if desvio > LIMITE_GRAUS else 0


def tocar_copia(nome, inicial, velocidade="normal"):
    """Toca uma copia vigiando o braco o tempo todo. Devolve False se ele se
    mexeu."""
    resposta = YanAPI.start_play_motion(name=nome, speed=velocidade, repeat=1)
    if resposta.get("code") != 0:
        print("  o robo recusou: {}".format(resposta))
        return True
    inicio = time.time()
    while time.time() - inicio < 10:
        desvio = braco_mexeu(inicial)
        if desvio:
            YanAPI.stop_play_motion()
            print("PARANDO: o braco direito mexeu {} graus.".format(desvio))
            return False
        estado = YanAPI.get_current_motion_play_state().get("data", {})
        if time.time() - inicio > 1 and estado.get("status") != "run":
            break
        time.sleep(0.05)
    return True


def socar():
    """Soco com o braco ESQUERDO. Nenhum servo do braco direito e comandado."""
    nomes = ["LeftShoulderFlex", "LeftElbowFlex"]
    dados = YanAPI.get_servos_angles(nomes)["data"]
    base = [int(dados[nome]) for nome in nomes]
    for ombro, cotovelo, ms in SOCO:
        alvo = (base[0] + ombro * SENTIDO_OMBRO,
                base[1] + cotovelo * SENTIDO_COTOVELO)
        YanAPI.set_servos_angles(
            dict((n, max(0, min(180, a))) for n, a in zip(nomes, alvo)), ms)
        time.sleep(ms / 1000.0)


def jab():
    """Jab para a frente com o braco ESQUERDO; volta a pose em que estava."""
    nomes = ["LeftShoulderRoll", "LeftElbowFlex"]
    dados = YanAPI.get_servos_angles(nomes)["data"]
    base = [int(dados[nome]) for nome in nomes]
    for ombro, cotovelo, ms in JAB + [(base[0], base[1], 300)]:
        YanAPI.set_servos_angles({nomes[0]: ombro, nomes[1]: cotovelo}, ms)
        time.sleep(ms / 1000.0)


def atualizar_juntas(evento, faixas, juntas):
    """Guarda em `juntas` os botoes do braco esquerdo que estao segurados."""
    if evento.type == ecodes.EV_KEY and evento.code in JUNTAS_BOTOES:
        chave, apertado = JUNTAS_BOTOES[evento.code], evento.value != 0
    elif (evento.type == ecodes.EV_ABS and evento.code in JUNTAS_GATILHOS
          and evento.code in faixas):
        minimo, maximo = faixas[evento.code]
        chave = JUNTAS_GATILHOS[evento.code]
        apertado = (evento.value - minimo) > (maximo - minimo) * 0.4
    else:
        return
    if apertado:
        juntas.add(chave)
    else:
        juntas.discard(chave)


def mover_juntas(juntas, alvo):
    """Um passo de cada junta segurada. `alvo` guarda os angulos pedidos."""
    sentidos = {}
    for nome, sentido in juntas:
        sentidos[nome] = sentidos.get(nome, 0) + sentido   # os dois = parado
    novos = [nome for nome in sentidos if nome not in alvo]
    if novos:
        dados = YanAPI.get_servos_angles(novos)["data"]
        alvo.update((nome, int(dados[nome])) for nome in novos)
    comando = {}
    for nome, sentido in sentidos.items():
        if sentido:
            alvo[nome] = max(0, min(180, alvo[nome] + sentido * GRAUS_POR_PASSO))
            comando[nome] = alvo[nome]
    if comando:
        print("  " + "  ".join("{}={}".format(n, a)
                               for n, a in sorted(comando.items())))
        YanAPI.set_servos_angles(comando, 200)
        time.sleep(0.2)


def levantar(postura):
    """Volta as pernas aos angulos de antes de agachar, devagar."""
    if postura:
        print("> levantar")
        YanAPI.set_servos_angles(postura.pop(), 1500)
        time.sleep(1.5)


def conduzir(controle, faixas, inicial, modo_giro, tem_chute, tem_agachar,
             postura):
    apertados = {}      # o que esta sendo segurado
    juntas = set()      # botoes do braco esquerdo segurados
    alvo = {}           # angulos pedidos ao braco esquerdo
    andando = None      # comando da caminhada em andamento
    na_marcha = False   # o robo esta no modo de caminhada
    parado_desde = 0
    inicio = 0

    while True:
        evento = controle.read_one()
        golpe = None
        chute = False
        agachar = False
        while evento is not None:
            if evento.type == ecodes.EV_KEY and evento.value == 1:
                golpe = {BOTAO_SOCO: socar, BOTAO_JAB: jab}.get(
                    evento.code, golpe)
                chute = chute or (tem_chute and evento.code == BOTAO_CHUTE)
                agachar = agachar or (tem_agachar
                                      and evento.code == BOTAO_AGACHAR)
            atualizar(evento, faixas, apertados)
            atualizar_juntas(evento, faixas, juntas)
            evento = controle.read_one()
        # o giro tem prioridade sobre a caminhada
        comando = next((c for c in apertados.values() if c in GIRO), None)
        if comando is None or not modo_giro:
            comando = next((c for c in apertados.values() if c in MARCHA), None)

        if agachar and not postura:
            if na_marcha:
                parar_marcha()
                sair_da_marcha()
                andando, na_marcha = None, False
            dados = YanAPI.get_servos_angles(PERNAS)["data"]
            postura.append(dict((n, int(dados[n])) for n in PERNAS))
            print("> agachar")
            if not tocar_copia(COPIA_AGACHAR, inicial):
                return
            continue
        if agachar:
            levantar(postura)
            continue
        if postura:          # agachado: nada mais se mexe
            time.sleep(0.05)
            continue

        if not juntas:
            alvo.clear()     # na proxima vez, le a posicao atual de novo

        if juntas:
            # o braco so e movido com o robo fora do modo de caminhada
            if na_marcha:
                parar_marcha()
                sair_da_marcha()
                andando, na_marcha = None, False
            mover_juntas(juntas, alvo)
        elif chute:
            if na_marcha:
                parar_marcha()
                sair_da_marcha()
                andando, na_marcha = None, False
            print("> chute")
            if not tocar_copia(COPIA_CHUTE, inicial, VELOCIDADE_CHUTE):
                return
        elif golpe:
            # para de andar antes: o soco desloca o peso do robo
            if na_marcha:
                parar_marcha()
                sair_da_marcha()
                andando, na_marcha = None, False
            print("> {}".format(golpe.__name__))
            golpe()
        elif comando in GIRO:
            if na_marcha:
                parar_marcha()
                sair_da_marcha()
                andando, na_marcha = None, False
            print("> {}".format(comando))
            if not tocar_copia(GIRO[comando][1], inicial, VELOCIDADE_GIRO):
                return
        elif comando != andando:
            if andando:
                parar_marcha()
                time.sleep(0.5)
                print("> parou")
                parado_desde = time.time()
            if comando:
                print("> {}".format(comando))
                comecar_marcha(comando)
                na_marcha = True
                inicio = time.time()
            andando = comando
        elif andando and time.time() - inicio > 1.5:
            # acabaram os passos e o direcional continua apertado: recomeca
            if estado_marcha() in (3, 5, 8):
                comecar_marcha(andando)
                inicio = time.time()
        elif na_marcha and not andando and time.time() - parado_desde > DESCANSO:
            sair_da_marcha()
            na_marcha = False

        desvio = max(abs(a - b) for a, b in zip(angulos_braco(), inicial))
        if desvio > LIMITE_GRAUS:
            print("PARANDO: o braco direito mexeu {} graus.".format(desvio))
            return
        time.sleep(0.05)


def main():
    modo_giro = sys.argv[1:2] == ["girar"]
    controle = achar_controle()
    print("Controle encontrado: {}".format(controle.name))
    faixas = dict((codigo, (info.min, info.max)) for codigo, info
                  in controle.capabilities().get(ecodes.EV_ABS, []))

    print("O robo vai ANDAR. Deixe-o de pe, no chao, com espaco em volta.")
    if modo_giro:
        print("Modo GIRAR (em teste): segure o robo, o giro pode desequilibrar.")
    if input("Fios dos sensores DESCONECTADOS? Digite SIM: ").strip().upper() != "SIM":
        return

    YanAPI.yan_api_init("127.0.0.1")
    YanAPI.set_robot_fall_management_state(False)  # levantar sozinho usa os bracos
    if modo_giro and not preparar_giros():
        remover_giros()
        print("Giro cancelado.")
        return
    tem_chute = preparar_copia(CHUTES, COPIA_CHUTE, "Chute")
    tem_agachar = preparar_copia(AGACHAMENTOS, COPIA_AGACHAR, "Agachamento")
    postura = []     # pernas de antes de agachar (vazio = de pe)
    inicial = angulos_braco()
    print("Pronto. SEGURE o direcional para andar. Ctrl+C encerra.")

    try:
        conduzir(controle, faixas, inicial, modo_giro, tem_chute,
                 tem_agachar, postura)
    except KeyboardInterrupt:
        print("\nEncerrado.")
    finally:
        # tambem vale se o controle desconectar (erro de leitura)
        copias = modo_giro or tem_chute or tem_agachar
        if copias:
            YanAPI.stop_play_motion()
        parar_marcha()
        YanAPI.exit_motion_gait()
        levantar(postura)
        if copias:
            remover_giros()


if __name__ == "__main__":
    main()
