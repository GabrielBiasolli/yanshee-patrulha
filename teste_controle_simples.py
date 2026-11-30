#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Teste simples: o controle USB movendo o robo. Arquivo independente.

    sudo python3 teste_controle_simples.py

Direcional: cima = frente, baixo = re, esquerda/direita = passo lateral.
Ctrl+C encerra.

DESCONECTE os fios dos sensores: este teste nao passa pelo diagnostico do
braco direito. Ele so anda com os bracos parados (wave=False) e para se o
braco direito sair do lugar.

Python 3.5. Textos sem acento de proposito.
"""

import sys
import time

try:
    from evdev import InputDevice, ecodes, list_devices
except ImportError:
    sys.exit("evdev nao instalado: sudo apt-get install python3-evdev")

import YanAPI

VELOCIDADE = 2   # 1 a 5
PASSOS = 2       # passos por toque
LIMITE_GRAUS = 5
BRACO_DIREITO = ["RightShoulderRoll", "RightShoulderFlex", "RightElbowFlex"]

# direcao -> (velocidade para frente, velocidade lateral)
MOVIMENTOS = {
    "frente": (VELOCIDADE, 0),
    "tras": (-VELOCIDADE, 0),
    "esquerda": (0, VELOCIDADE),
    "direita": (0, -VELOCIDADE),
}

# Direcional enviado como botoes (BTN_DPAD_*), usado por alguns controles.
BOTOES_DPAD = {544: "frente", 545: "tras", 546: "esquerda", 547: "direita"}


def achar_controle():
    for caminho in list_devices():
        dispositivo = InputDevice(caminho)
        botoes = dispositivo.capabilities().get(ecodes.EV_KEY, [])
        if any(0x120 <= codigo < 0x140 for codigo in botoes):
            return dispositivo
    sys.exit("Nenhum controle USB encontrado. Rodou com sudo? Esta conectado?")


def direcao(evento, faixas):
    """Traduz um evento do controle em frente/tras/esquerda/direita ou None."""
    if evento.type == ecodes.EV_KEY and evento.value == 1:
        return BOTOES_DPAD.get(evento.code)
    if evento.type != ecodes.EV_ABS:
        return None
    # 0/1 = eixo analogico principal; 16/17 = HAT
    if evento.code not in (0, 1, 16, 17) or evento.code not in faixas:
        return None
    minimo, maximo = faixas[evento.code]
    posicao = (evento.value - (minimo + maximo) / 2.0) / ((maximo - minimo) / 2.0)
    if abs(posicao) < 0.6:
        return None
    if evento.code in (1, 17):
        return "frente" if posicao < 0 else "tras"
    return "esquerda" if posicao < 0 else "direita"


def angulos_braco():
    dados = YanAPI.get_servos_angles(BRACO_DIREITO)["data"]
    return [int(dados[nome]) for nome in BRACO_DIREITO]


def esperar_marcha(status_finais, limite):
    """Consulta o estado da caminhada ate chegar num dos status ou estourar o
    tempo. Nunca trava (a espera da YanAPI nao tem limite)."""
    fim = time.time() + limite
    while time.time() < fim:
        status = YanAPI.get_motion_gait_state().get("data", {}).get("status")
        if status in status_finais:
            return
        time.sleep(0.2)
    print("  (sem confirmacao do robo em {} s; seguindo)".format(limite))


def andar(frente, lado):
    resposta = YanAPI.control_motion_gait(speed_v=frente, speed_h=lado,
                                          steps=PASSOS, period=1, wave=False)
    if resposta.get("code") != 0:
        print("  o robo recusou: {}".format(resposta))
        return
    time.sleep(1)                          # tempo para comecar
    esperar_marcha((3, 4, 5, 7, 8), 8)     # terminou os passos
    YanAPI.exit_motion_gait()
    esperar_marcha((7, 8), 8)              # saiu do modo de caminhada
    print("  pronto, pode apertar de novo")


def main():
    controle = achar_controle()
    print("Controle encontrado: {}".format(controle.name))
    faixas = dict((codigo, (info.min, info.max)) for codigo, info
                  in controle.capabilities().get(ecodes.EV_ABS, []))

    print("O robo vai ANDAR. Deixe-o de pe, no chao, com espaco em volta.")
    if input("Fios dos sensores DESCONECTADOS? Digite SIM: ").strip().upper() != "SIM":
        return

    YanAPI.yan_api_init("127.0.0.1")
    YanAPI.set_robot_fall_management_state(False)  # levantar sozinho usa os bracos
    inicial = angulos_braco()
    print("Pronto. Use o direcional. Ctrl+C encerra.")

    try:
        while True:
            # joga fora o que foi apertado durante o movimento anterior
            while controle.read_one() is not None:
                pass
            for evento in controle.read_loop():
                if evento.type in (ecodes.EV_KEY, ecodes.EV_ABS):
                    print("  recebido: tipo {} codigo {} valor {}".format(
                        evento.type, evento.code, evento.value))
                comando = direcao(evento, faixas)
                if comando:
                    break

            print("> {}".format(comando))
            frente, lado = MOVIMENTOS[comando]
            andar(frente, lado)

            desvio = max(abs(a - b) for a, b in zip(angulos_braco(), inicial))
            if desvio > LIMITE_GRAUS:
                print("PARANDO: o braco direito mexeu {} graus.".format(desvio))
                return
    except KeyboardInterrupt:
        print("\nEncerrado.")
    finally:
        YanAPI.control_motion_gait(period=0)   # para a caminhada
        YanAPI.exit_motion_gait()


if __name__ == "__main__":
    main()
