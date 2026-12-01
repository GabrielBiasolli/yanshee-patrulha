#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mostra ao vivo o que cada detector esta vendo. O robo NAO se mexe.

    sudo python3 testar_deteccao.py       # Ctrl+C encerra

cores = o que a camera reconhece (o alerta e o cartao vermelho)
som e pir = fios nos pinos do config.py (disparos contados)
teclas = KEY1/KEY2 da placa (1 = apertada)
Python 3.5.
"""

import time

import RPi.GPIO as GPIO

import camera
import config
import robo
import sensores


def main():
    robo.iniciar()
    sensores.configurar()
    for pino in config.PLACA_TECLAS:
        GPIO.setup(pino, GPIO.IN, pull_up_down=GPIO.PUD_UP)
    som = pir = 0
    print("Mostre o cartao vermelho para a camera. Ctrl+C sai.")
    leituras = acertos = 0
    try:
        while True:
            som += 1 if GPIO.event_detected(config.PINO_SOM) else 0
            pir += 1 if GPIO.event_detected(config.PINO_PIR) else 0
            teclas = [int(GPIO.input(p) == GPIO.LOW) for p in config.PLACA_TECLAS]
            vistas = camera.cores()
            achou = config.COR_DO_CARTAO in vistas
            leituras += 1
            acertos += 1 if achou else 0
            print("{}  cores={}  ({}/{})  som={} pir={} teclas={}".format(
                "CARTAO!" if achou else "  -    ", vistas, acertos, leituras,
                som, pir, teclas))
            time.sleep(0.2)
    except KeyboardInterrupt:
        print("\nEncerrado.")
    finally:
        sensores.liberar()


if __name__ == "__main__":
    main()
