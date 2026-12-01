# -*- coding: utf-8 -*-
"""Botao de parada da patrulha, que vale tambem no meio de um movimento.

Fontes: KEY1 e KEY2 da placa de expansao (apertado = LOW) e START ou SELECT
do controle USB. Ao apertar, interrompe o programa principal como um Ctrl+C.
"""

import _thread
import threading
import time

import RPi.GPIO as GPIO

import config

_pedida = None     # de onde veio o pedido de parada


def pedida():
    return _pedida


class Botao(threading.Thread):

    def __init__(self, controle=None, dispositivo=None):
        """`controle` e o modulo controle.py ja aberto, ou None."""
        threading.Thread.__init__(self)
        global _pedida
        _pedida = None
        self.daemon = True
        self.ativo = True
        self.controle = controle
        self.dispositivo = dispositivo
        self.teclas = []
        if config.PLACA_EXPANSAO:
            try:
                for pino in config.PLACA_TECLAS:
                    GPIO.setup(pino, GPIO.IN, pull_up_down=GPIO.PUD_UP)
                    self.teclas.append(pino)
            except Exception as erro:
                print("[!] Botoes da placa indisponiveis: {}".format(erro))
        if controle is not None:
            try:
                controle.descartar_pendentes(dispositivo)
            except Exception:
                self.controle = None

    def fontes(self):
        nomes = ["Ctrl+C"]
        if self.teclas:
            nomes.append("KEY1/KEY2 da placa")
        if self.controle is not None:
            nomes.append("START/SELECT do controle")
        return ", ".join(nomes)

    def _apertado(self):
        for pino in self.teclas:
            if GPIO.input(pino) == GPIO.LOW:
                time.sleep(0.05)               # confirma (ruido do contato)
                if GPIO.input(pino) == GPIO.LOW:
                    return "botao da placa"
        if self.controle is not None:
            try:
                novos = self.controle.ler_estado(self.dispositivo)[1]
            except Exception as erro:
                print("[!] Controle desconectado: {}".format(erro))
                self.controle = None
                return None
            if "start" in novos or "sair" in novos:
                return "controle"
        return None

    def run(self):
        global _pedida
        while self.ativo:
            origem = self._apertado()
            if origem and self.ativo:
                _pedida = origem
                self.ativo = False
                print("\n[!] PARAR: {}".format(origem))
                _thread.interrupt_main()
                return
            time.sleep(0.05)

    def parar(self):
        self.ativo = False
        if self.is_alive():
            self.join(1)
