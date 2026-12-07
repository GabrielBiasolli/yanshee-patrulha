# -*- coding: utf-8 -*-
"""Danca de alerta propria, com musica. Usa SO o braco esquerdo e a cabeca:
o braco direito nunca e comandado (e robo.mover_servos recusaria).

Os angulos sao deslocamentos a partir da pose em que o robo estiver quando
a danca comecar; no fim ele volta para essa pose.

Testar so a danca (robo parado, de pe, com espaco em volta):
    sudo python3 coreografia.py
"""

import time

import config
import robo
import seguranca

BRACO = "LeftShoulderFlex"
COTOVELO = "LeftElbowFlex"
CABECA = "NeckLR"
SERVOS_DANCA = (BRACO, COTOVELO, CABECA)

assert not set(SERVOS_DANCA) & set(config.BRACO_DIREITO), \
    "a danca nunca pode usar o braco direito"

# (braco, cotovelo, cabeca, duracao em ms) - graus a partir da pose inicial.
# O LeftShoulderFlex levanta o braco PARA O LADO (confirmado no robo com o soco).
PASSOS_DANCA = [
    (0, 0, -30, 400),       # cabeca para um lado
    (0, 0, 30, 400),        # e para o outro
    (60, 0, 0, 500),        # braco abre para o lado
    (60, 50, -20, 400),     # dobra o cotovelo
    (60, 0, 20, 400),
    (60, 50, -20, 400),
    (110, 0, 0, 600),       # braco alto, ao lado do corpo
    (110, 40, 25, 300),     # acena
    (110, 0, -25, 300),
    (110, 40, 25, 300),
    (30, 0, 0, 500),
    (0, 0, 0, 500),         # volta
]


def _pose(base, braco, cotovelo, cabeca):
    escala = config.AMPLITUDE_DANCA
    return {
        BRACO: base[BRACO] + braco * escala * config.SENTIDO_LEVANTAR_BRACO,
        COTOVELO: base[COTOVELO] + cotovelo * escala * config.SENTIDO_DOBRAR_COTOVELO,
        CABECA: base[CABECA] + cabeca * escala,
    }


def socar():
    """Soco com o braco esquerdo, voltando a pose em que estava."""
    base = robo.ler_servos((BRACO, COTOVELO))
    for braco, cotovelo, ms in config.PASSOS_SOCO:
        robo.mover_servos({
            BRACO: base[BRACO] + braco * config.SENTIDO_LEVANTAR_BRACO,
            COTOVELO: base[COTOVELO] + cotovelo * config.SENTIDO_DOBRAR_COTOVELO,
        }, ms)


def jab():
    """Jab para a frente com o braco esquerdo, voltando a pose em que estava."""
    ombro_nome = "LeftShoulderRoll"
    base = robo.ler_servos((ombro_nome, COTOVELO))
    voltar = (base[ombro_nome], base[COTOVELO], 500)
    for ombro, cotovelo, ms in list(config.PASSOS_JAB) + [voltar]:
        robo.mover_servos({ombro_nome: ombro, COTOVELO: cotovelo}, ms)


def dancar(musica, duracao=None, deve_parar=None):
    """Toca a musica e repete a coreografia por `duracao` segundos.
    `deve_parar` e consultado entre os passos para encerrar antes."""
    if duracao is None:
        duracao = config.DURACAO_DANCA
    base = robo.ler_servos(SERVOS_DANCA)
    robo.tocar_musica(musica)
    fim = time.time() + duracao
    try:
        while time.time() < fim:
            for braco, cotovelo, cabeca, ms in PASSOS_DANCA:
                if time.time() >= fim:
                    break
                if deve_parar is not None and deve_parar():
                    fim = 0
                    break
                robo.mover_servos(_pose(base, braco, cotovelo, cabeca), ms)
    finally:
        robo.parar_musica()
        if not seguranca.violado():
            robo.mover_servos(base, 800)   # volta a pose inicial


def main():
    vigia = None
    try:
        robo.iniciar()
        vigia = seguranca.Vigia(proteger=True)
        vigia.start()
        musica = robo.preparar_musica()
        print("[*] Dancando por {} s com a musica '{}'".format(
            config.DURACAO_DANCA, musica))
        dancar(musica)
        print("[+] Fim da danca. Maior desvio do braco direito: {} graus".format(
            vigia.maior_desvio))
    except KeyboardInterrupt:
        if seguranca.violado():
            print("[!] Danca interrompida pelo vigia: {}".format(seguranca.violado()))
        else:
            print("\n[!] Interrompido.")
            robo.parar_musica()
    finally:
        if vigia is not None:
            vigia.parar()


if __name__ == "__main__":
    main()
