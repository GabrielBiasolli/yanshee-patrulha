#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Descobre quantas repeticoes do giro dao 90 graus (cada lado) e 180 graus,
e grava no proprio robo (calibracao.json). Nao precisa editar nenhum arquivo.

    sudo python3 calibrar_giro.py        # 90 para cada lado e depois 180
    sudo python3 calibrar_giro.py 180    # so o 180 (mantem os de 90)

DESCONECTE os fios dos sensores. Python 3.5.
"""

import sys

import giro
import robo
import seguranca

# (chave no calibracao.json, lado do giro, nome, angulo, sugestao inicial)
ETAPAS = [("left", "left", "ESQUERDA", 90, 2),
          ("right", "right", "DIREITA", 90, 2),
          ("180", "left", "ESQUERDA", 180, 4)]


def calibrar(lado, nome, angulo, repeticoes):
    print("\n=== GIRO DE {} GRAUS PARA A {} ===".format(angulo, nome))
    print("Marque no chao para onde o robo esta olhando.")
    print("Se nenhum numero der {} exatos, fique com o mais proximo.".format(
        angulo))
    while True:
        texto = input("Numero de repeticoes para testar [{}], ou 's' se o "
                      "ultimo deu {} graus: ".format(repeticoes, angulo)
                      ).strip().lower()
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
    etapas = ETAPAS[2:] if sys.argv[1:] == ["180"] else ETAPAS
    print("O robo vai girar. Deixe-o no chao, com espaco, e fios DESCONECTADOS.")
    if input("Digite SIM para continuar: ").strip().upper() != "SIM":
        return
    vigia = None
    try:
        robo.iniciar()
        giro.preparar()
        vigia = seguranca.Vigia(proteger=True)
        vigia.start()
        salvos = robo.ler_calibracao_giro()
        for chave, lado, nome, angulo, sugestao in etapas:
            try:
                sugestao = int(salvos.get(chave, sugestao))
            except (ValueError, TypeError):
                pass
            valor = calibrar(lado, nome, angulo, sugestao)
            robo.salvar_calibracao_giro({chave: valor})
            print("[+] Gravado: {} repeticoes = {} graus".format(valor, angulo))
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
