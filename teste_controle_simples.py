#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Teste simples: o controle USB movendo o robo. Arquivo independente.

    sudo python3 teste_controle_simples.py          # so anda
    sudo python3 teste_controle_simples.py girar    # analogico direito gira

SEGURE o direcional para andar e solte para parar. Ctrl+C encerra.

DESCONECTE os fios dos sensores: este teste nao passa pelo diagnostico do
braco direito. O teste para se o braco direito sair do lugar.

Modo "girar": o braco direito e DESLIGADO (servos sem energia) antes de
comecar. Se ele nao desligar, nao ha giro. Se o giro religar ou mexer o
braco, o movimento e interrompido e o programa encerra. Ainda e um teste:
nao esta confirmado que o giro respeita o braco desligado.

Python 3.5. Textos sem acento de proposito.
"""

import sys
import time

try:
    from evdev import InputDevice, ecodes, list_devices
except ImportError:
    sys.exit("evdev nao instalado: sudo apt-get install python3-evdev")

import YanAPI

VELOCIDADE_FRENTE = 4    # 1 a 5 (se tropecar, use 3)
VELOCIDADE_LATERAL = 5   # 1 a 5
PASSOS_MAXIMOS = 20      # por vez; limita a caminhada se o programa morrer
DESCANSO = 3.0           # s parado ate sair do modo de caminhada
LIMITE_GRAUS = 5
EIXO_GIRO = 3            # analogico direito, horizontal (ABS_RX no xpad)
BRACO_DIREITO = ["RightShoulderRoll", "RightShoulderFlex", "RightElbowFlex"]

# direcao -> (velocidade para frente, velocidade lateral)
MARCHA = {
    "frente": (VELOCIDADE_FRENTE, 0),
    "tras": (-VELOCIDADE_FRENTE, 0),
    "esquerda": (0, VELOCIDADE_LATERAL),
    "direita": (0, -VELOCIDADE_LATERAL),
}
GIRO = {"girar_esquerda": "left", "girar_direita": "right"}

# Direcional enviado como botoes (BTN_DPAD_*), usado por alguns controles.
BOTOES_DPAD = {544: "frente", 545: "tras", 546: "esquerda", 547: "direita"}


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


def braco_desligado():
    """True so se os tres servos do braco direito estao sem energia."""
    dados = YanAPI.get_servos_mode(BRACO_DIREITO).get("data", {})
    return all(dados.get(nome) == "program" for nome in BRACO_DIREITO)


def desligar_braco():
    YanAPI.set_servos_mode("program", BRACO_DIREITO)
    time.sleep(1)
    return braco_desligado()


def problema_no_braco(inicial):
    """Devolve o que ha de errado com o braco desligado, ou None."""
    if not braco_desligado():
        return "o braco direito foi religado"
    desvio = max(abs(a - b) for a, b in zip(angulos_braco(), inicial))
    if desvio > LIMITE_GRAUS:
        return "o braco direito mexeu {} graus".format(desvio)
    return None


def girar(comando, inicial):
    """Gira vigiando o braco o tempo todo. Devolve False se algo deu errado."""
    problema = problema_no_braco(inicial)
    if problema is None:
        resposta = YanAPI.start_play_motion(
            name="turn around", direction=GIRO[comando], speed="slow",
            repeat=1)
        if resposta.get("code") != 0:
            print("  o robo recusou: {}".format(resposta))
            return True
        inicio = time.time()
        while time.time() - inicio < 10:
            problema = problema_no_braco(inicial)
            if problema:
                break
            estado = YanAPI.get_current_motion_play_state().get("data", {})
            if time.time() - inicio > 1 and estado.get("status") != "run":
                break
            time.sleep(0.05)
    if problema:
        YanAPI.stop_play_motion()
        print("PARANDO: {}.".format(problema))
        return False
    return True


def conduzir(controle, faixas, inicial, modo_giro):
    apertados = {}      # o que esta sendo segurado
    andando = None      # comando da caminhada em andamento
    na_marcha = False   # o robo esta no modo de caminhada
    parado_desde = 0
    inicio = 0

    while True:
        evento = controle.read_one()
        while evento is not None:
            atualizar(evento, faixas, apertados)
            evento = controle.read_one()
        # o giro tem prioridade sobre a caminhada
        comando = next((c for c in apertados.values() if c in GIRO), None)
        if comando is None or not modo_giro:
            comando = next((c for c in apertados.values() if c in MARCHA), None)

        if comando in GIRO:
            if na_marcha:
                parar_marcha()
                sair_da_marcha()
                andando, na_marcha = None, False
            print("> {}".format(comando))
            if not girar(comando, inicial):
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
        print("O braco direito sera DESLIGADO e fica mole. Deixe-o abaixado,")
        print("em repouso, e segure-o enquanto ele desliga.")
    if input("Fios dos sensores DESCONECTADOS? Digite SIM: ").strip().upper() != "SIM":
        return

    YanAPI.yan_api_init("127.0.0.1")
    YanAPI.set_robot_fall_management_state(False)  # levantar sozinho usa os bracos
    if modo_giro:
        if not desligar_braco():
            print("Nao consegui desligar o braco direito. Giro cancelado.")
            return
        print("Braco direito desligado.")
    inicial = angulos_braco()
    print("Pronto. SEGURE o direcional para andar. Ctrl+C encerra.")

    try:
        conduzir(controle, faixas, inicial, modo_giro)
    except KeyboardInterrupt:
        print("\nEncerrado.")
    finally:
        # tambem vale se o controle desconectar (erro de leitura)
        if modo_giro:
            # o braco NAO e religado: religar poderia faze-lo se mexer
            YanAPI.stop_play_motion()
        parar_marcha()
        YanAPI.exit_motion_gait()


if __name__ == "__main__":
    main()
