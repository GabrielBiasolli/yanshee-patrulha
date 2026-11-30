#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Descobre se o robo aceita desligar o braco direito e onde esta o arquivo
do movimento de giro. Nao executa nenhum movimento. O desligamento e TEMPORARIO: no fim, mesmo com
erro ou Ctrl+C, o braco e religado.

    sudo python3 braco.py

Python 3.5. Textos sem acento de proposito.
"""

import os

import YanAPI

BRACO = ["RightShoulderRoll", "RightShoulderFlex", "RightElbowFlex"]


def mostrar_modos(titulo):
    resposta = YanAPI.get_servos_mode(BRACO)
    dados = resposta.get("data") or {}
    print("{} (code {} {})".format(titulo, resposta.get("code"),
                                   resposta.get("msg", "")))
    for nome in BRACO:
        print("   {:<18} {}".format(nome, dados.get(nome, "sem resposta")))


def religar():
    try:
        input("SEGURE o braco direito abaixado e tecle ENTER para religar.")
    finally:
        resposta = YanAPI.set_servos_mode("work", BRACO)
        print("Religado: code {} {}".format(resposta.get("code"),
                                            resposta.get("msg", "")))


def procurar_giro():
    achados = []
    for pasta, subpastas, arquivos in os.walk("/"):
        if pasta == "/":
            subpastas[:] = [s for s in subpastas
                            if s not in ("proc", "sys", "dev", "run")]
        for nome in arquivos:
            minusculo = nome.lower()
            if "turn" in minusculo and minusculo.endswith((".hts", ".layers")):
                achados.append(os.path.join(pasta, nome))
    return achados


def main():
    print("O braco direito pode ficar MOLE. Deixe-o abaixado e SEGURE-O.")
    if input("Digite SIM para continuar: ").strip().upper() != "SIM":
        return
    YanAPI.yan_api_init("127.0.0.1")

    try:
        mostrar_modos("1) ANTES")
        resposta = YanAPI.set_servos_mode("program", BRACO)
        print("2) PEDIDO DE DESLIGAR: code {} {}".format(
            resposta.get("code"), resposta.get("msg", "")))
        print("   {}".format(resposta.get("data")))
        input("3) Mova de leve o cotovelo direito, sem forcar, e tecle ENTER.")
        mostrar_modos("4) DEPOIS")
    except Exception as erro:
        print("ERRO ao desligar: {!r}".format(erro))
    finally:
        religar()

    print("5) ARQUIVOS DE GIRO (pode demorar um pouco):")
    for caminho in procurar_giro() or ["nenhum encontrado"]:
        print("   {}".format(caminho))


if __name__ == "__main__":
    main()
