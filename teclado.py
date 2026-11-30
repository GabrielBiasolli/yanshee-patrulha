# -*- coding: utf-8 -*-
"""Substituto do controle para testes: comandos digitados no terminal.

Tem as mesmas funcoes do controle.py (abrir, fechar, descartar_pendentes,
esperar_comando), entao a Fase 1 funciona igual com qualquer um dos dois.
"""

import sys

TECLAS = {
    "w": "frente", "frente": "frente",
    "a": "esquerda", "esquerda": "esquerda",
    "d": "direita", "direita": "direita",
    "p": "start", "start": "start",
    "s": "tras", "tras": "tras",
    "m": "danca", "danca": "danca",
    "q": "sair", "sair": "sair",
    "z": "girar_esquerda", "c": "girar_direita",
    "f": "soco", "soco": "soco",
    "j": "jab", "jab": "jab",
    "k": "chute", "chute": "chute",
}


def abrir():
    print("[+] Modo teclado: w = frente | a = esquerda | d = direita | p = START")
    return None


def fechar(dispositivo):
    pass


def descartar_pendentes(dispositivo):
    """Joga fora o que foi digitado enquanto o robo se mexia."""
    try:
        import termios
        termios.tcflush(sys.stdin, termios.TCIFLUSH)
    except Exception:
        pass   # stdin nao e um terminal (ex.: redirecionado): nada a limpar


def ler_pendente(dispositivo):
    """Sem bloquear: devolve o comando de uma linha ja digitada, ou None."""
    try:
        import select
        if not select.select([sys.stdin], [], [], 0)[0]:
            return None
        return TECLAS.get(sys.stdin.readline().strip().lower())
    except Exception:
        return None


def esperar_comando(dispositivo):
    """Bloqueia ate o usuario digitar um comando valido + ENTER."""
    while True:
        texto = input("comando> ").strip().lower()
        if texto in TECLAS:
            return TECLAS[texto]
        print("[!] Comando invalido. Use w, a, s, d, z, c, f, j, k, p, m ou q.")
