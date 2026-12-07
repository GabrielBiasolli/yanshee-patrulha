#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testa o giro com a calibracao atual, sem andar nem patrulhar.

    sudo python3 girar.py 90          # 90 graus para a esquerda
    sudo python3 girar.py -90         # 90 graus para a direita
    sudo python3 girar.py 180         # o giro de 180 da patrulha
    sudo python3 girar.py 90 3        # forca 3 repeticoes, sem a calibracao

Marque no chao para onde o robo olha antes de girar. DESCONECTE os fios dos
sensores. Python 3.5.
"""

import sys

import giro
import robo
import seguranca

USO = "Uso: sudo python3 girar.py 90 | -90 | 180 [repeticoes]"


def ler_argumentos():
    if len(sys.argv) not in (2, 3) or sys.argv[1] not in ("90", "-90", "180"):
        return None
    angulo = sys.argv[1]
    if angulo == "-90":
        lado, calibrado = "right", robo.repeticoes_90("right")
    elif angulo == "90":
        lado, calibrado = "left", robo.repeticoes_90("left")
    else:
        lado, calibrado = "left", 2 * robo.repeticoes_90("left")
    if len(sys.argv) == 3:
        if not sys.argv[2].isdigit() or not 1 <= int(sys.argv[2]) <= 30:
            return None
        return angulo, lado, int(sys.argv[2])
    return angulo, lado, calibrado


def main():
    argumentos = ler_argumentos()
    if argumentos is None:
        print(USO)
        return
    angulo, lado, repeticoes = argumentos
    print("Giro de {} graus: {} repeticao(oes) para a {}.".format(
        angulo, repeticoes, "esquerda" if lado == "left" else "direita"))
    vigia = None
    try:
        robo.iniciar()
        giro.preparar()
        vigia = seguranca.Vigia(proteger=True)
        vigia.start()
        robo.girar(lado, repeticoes, checar=False)
        print("[+] Pronto. Se errou, ajuste com: sudo python3 calibrar_giro.py")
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
