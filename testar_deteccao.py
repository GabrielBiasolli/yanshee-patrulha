#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mostra ao vivo o que cada detector esta vendo. O robo NAO se mexe.

    sudo python3 testar_deteccao.py       # Ctrl+C encerra

rostos = camera | som e pir = fios nos pinos do config.py (disparos contados)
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
    camera.iniciar()
    som = pir = 0
    print("Fique de frente para o robo, a uns passos. Bata palma. Ctrl+C sai.")
    try:
        while True:
            som += 1 if GPIO.event_detected(config.PINO_SOM) else 0
            pir += 1 if GPIO.event_detected(config.PINO_PIR) else 0
            teclas = [int(GPIO.input(p) == GPIO.LOW) for p in config.PLACA_TECLAS]
            print("rostos={}  som: nivel={} disparos={}  pir: nivel={} "
                  "disparos={}  teclas={}".format(
                      camera.rostos(), GPIO.input(config.PINO_SOM), som,
                      GPIO.input(config.PINO_PIR), pir, teclas))
            time.sleep(0.7)
    except KeyboardInterrupt:
        print("\nEncerrado.")
    finally:
        camera.parar()
        sensores.liberar()


if __name__ == "__main__":
    main()
