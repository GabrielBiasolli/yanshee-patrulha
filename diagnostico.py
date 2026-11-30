# -*- coding: utf-8 -*-
"""Diagnostico: mede o quanto cada movimento mexe o braco direito.

!!! RODE COM OS FIOS DOS SENSORES DESCONECTADOS !!!
Aqui os movimentos rodam SEM as travas de seguranca, justamente para medir.

    sudo python3 diagnostico.py

No fim ele mostra uma tabela e a linha MOVIMENTOS_LIBERADOS para copiar no
config.py. So entram os movimentos em que o braco direito nao se mexeu.
"""

import time

import config
import coreografia
import giro
import robo
import seguranca


def teste_reset():
    robo.tocar_movimento("reset", checar=False)


def teste_passo():
    robo.andar(config.VELOCIDADE_FRENTE, 0, passos=4, checar=False)
    robo.andar(0, config.VELOCIDADE_LATERAL, passos=2, checar=False)
    robo.andar(0, -config.VELOCIDADE_LATERAL, passos=2, checar=False)
    robo.andar(-config.VELOCIDADE_FRENTE, 0, passos=4, checar=False)


def teste_giro():
    giro.preparar()
    robo.girar("left", 1, checar=False)
    robo.girar("right", 1, checar=False)


def teste_chute():
    giro.preparar_chute()
    robo.chutar(checar=False)


def teste_danca():
    coreografia.dancar(robo.preparar_musica(), duracao=8)


# (chave em MOVIMENTOS_LIBERADOS ou None, descricao, funcao)
TESTES = [
    ("reset", "reset (posicao padrao)", teste_reset),
    ("passo", "caminhada por passos, frente/lado/re, sem balancar os bracos", teste_passo),
    ("giro", "giro sem o braco direito, para os dois lados", teste_giro),
    ("chute", "chute sem o braco direito (SEGURE o robo)", teste_chute),
    (None, "danca propria com musica (8 s)", teste_danca),
]


def confirmar_fios_soltos():
    print("=" * 64)
    print(" DIAGNOSTICO DO BRACO DIREITO")
    print(" Os movimentos vao rodar SEM as travas de seguranca.")
    print(" DESCONECTE os fios dos sensores antes de continuar.")
    print(" Deixe o robo de pe, no chao, com 1 m livre em volta.")
    print("=" * 64)
    resposta = input("Os fios estao desconectados? Digite SIM para continuar: ")
    return resposta.strip().upper() == "SIM"


def medir_ruido(vigia, segundos=3):
    print("\n[*] Medindo o ruido de leitura com o robo parado ({} s)...".format(segundos))
    vigia.zerar()
    time.sleep(segundos)
    return vigia.maior_desvio


def main():
    if not confirmar_fios_soltos():
        print("Cancelado.")
        return

    robo.iniciar()
    vigia = seguranca.Vigia(proteger=False)   # so mede, nao interrompe
    vigia.start()
    resultados = []
    try:
        ruido = medir_ruido(vigia)
        print("[+] Ruido parado: {} graus (limite: {})".format(
            ruido, config.LIMITE_DESVIO_GRAUS))

        for chave, descricao, funcao in TESTES:
            resposta = input("\nENTER para testar: {}  ('p' pula, 'q' encerra) ".format(
                descricao)).strip().lower()
            if resposta == "q":
                break
            if resposta == "p":
                continue
            vigia.zerar()
            try:
                funcao()
                erro = None
            except Exception as falha:
                erro = str(falha)
            time.sleep(0.5)   # ultimas leituras depois do movimento
            desvio = vigia.maior_desvio
            print("    maior desvio do braco direito: {} graus{}".format(
                desvio, "  (ERRO: {})".format(erro) if erro else ""))
            resultados.append((chave, descricao, desvio, erro))
    except KeyboardInterrupt:
        print("\n[!] Interrompido.")
        seguranca.parada_de_emergencia()
    finally:
        vigia.parar()
        giro.remover()

    mostrar_resultado(resultados)


def mostrar_resultado(resultados):
    print("\n" + "=" * 64)
    print(" RESULTADO")
    print("=" * 64)
    liberados = []
    for chave, descricao, desvio, erro in resultados:
        seguro = erro is None and desvio <= config.LIMITE_DESVIO_GRAUS
        print(" {:<8} {:>4} graus  {}".format(
            "SEGURO" if seguro else "MEXE" if erro is None else "ERRO",
            desvio, descricao))
        if seguro and chave:
            liberados.append(chave)

    print("\nCopie para o config.py (substituindo a linha atual):\n")
    print("MOVIMENTOS_LIBERADOS = {}".format(liberados))
    if "passo" not in liberados:
        print("\n[!] A caminhada nao foi liberada: a patrulha nao vai rodar.")
    print("\nAo reconectar os fios, NAO mexa no braco direito: o vigia usa a")
    print("posicao em que ele estiver quando o programa comecar.")


if __name__ == "__main__":
    main()
