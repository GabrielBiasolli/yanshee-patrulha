#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Descobre quantas repeticoes do giro dao 90 graus e grava no proprio robo
(calibracao.json). Nao precisa editar nenhum arquivo.

    sudo python3 calibrar_giro.py

DESCONECTE os fios dos sensores. Python 3.5.
"""

import giro
import robo
import seguranca


def calibrar(lado, nome):
    print("\n=== GIRO PARA A {} ===".format(nome))
    print("Marque no chao para onde o robo esta olhando.")
    repeticoes = 2
    while True:
        texto = input("Numero de repeticoes para testar [{}], ou 's' se o "
                      "ultimo deu 90 graus: ".format(repeticoes)).strip().lower()
        if texto == "s":
            return repeticoes
        if texto:
            if not texto.isdigit() or not 1 <= int(texto) <= 30:
                print("Digite um numero de 1 a 30.")
                continue
            repeticoes = int(texto)
        print("Girando {} vez(es)...".format(repeticoes))
        robo.girar(lado, repeticoes, checar=False)


def main():
    print("O robo vai girar. Deixe-o no chao, com espaco, e fios DESCONECTADOS.")
    if input("Digite SIM para continuar: ").strip().upper() != "SIM":
        return
    vigia = None
    try:
        robo.iniciar()
        giro.preparar()
        vigia = seguranca.Vigia(proteger=True)
        vigia.start()
        valores = {}
        for lado, nome in (("left", "ESQUERDA"), ("right", "DIREITA")):
            valores[lado] = calibrar(lado, nome)
            robo.salvar_calibracao_giro(valores)
            print("[+] Gravado: {} repeticoes = 90 graus".format(valores[lado]))
    except KeyboardInterrupt:
        seguranca.parada_de_emergencia()
        print("\n[!] Interrompido. {}".format(seguranca.violado() or ""))
    except giro.GiroIndisponivel as erro:
        print("[!] Giro indisponivel: {}".format(erro))
    finally:
        if vigia is not None:
            vigia.parar()
        giro.remover()


if __name__ == "__main__":
    main()
