#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Modo livre: mover o robo a vontade e testar a danca, sem sensores e sem
patrulha. As travas do braco direito valem igual a missao.

    sudo python3 livre.py              # usa MODO_ENTRADA do config.py
    sudo python3 livre.py controle     # SO o controle: nao cai no celular
    sudo python3 livre.py web         # botoes no celular
    sudo python3 livre.py teclado      # w a s d | m = dancar | q = sair

Andar exige "passo" em MOVIMENTOS_LIBERADOS (rode diagnostico.py). A danca
funciona mesmo sem isso, porque so usa o braco esquerdo e a cabeca.
"""

import sys

import config
import coreografia
import estado
import main as missao
import robo
import seguranca
import web

MOVIMENTOS = ("frente", "tras", "esquerda", "direita")
MODOS = ("controle", "web", "teclado")


def dancar(entrada, dispositivo, musica):
    """Danca ate o fim, ou ate apertarem DANCAR ou SAIR de novo."""
    print("[*] Dancando. Aperte DANCAR ou SAIR para parar.")
    estado.atualizar(mensagem="Dancando")
    entrada.descartar_pendentes(dispositivo)
    robo.led_alerta()
    coreografia.dancar(
        musica,
        deve_parar=lambda: entrada.ler_pendente(dispositivo) in ("danca", "sair"))
    robo.led_normal()


def mover(comando):
    estado.atualizar(mensagem="Executando: {}".format(comando))
    try:
        robo.executar_passo(comando)
    except robo.MovimentoNaoLiberado as erro:
        print("[!] {}".format(erro))
        estado.atualizar(mensagem="Movimento nao liberado")
        return
    estado.atualizar(mensagem="Pronto")


def conduzir(entrada, dispositivo, musica):
    """Laco principal: executa um comando por vez ate "sair"."""
    estado.atualizar(fase="Modo livre", mensagem="Pronto", trajeto=[])
    while True:
        entrada.descartar_pendentes(dispositivo)
        comando = entrada.esperar_comando(dispositivo)
        if comando == "sair":
            return
        if comando == "danca":
            dancar(entrada, dispositivo, musica)
            estado.atualizar(mensagem="Pronto")
        elif comando in MOVIMENTOS:
            mover(comando)


def escolher_modo(argumentos):
    if len(argumentos) > 1:
        modo = argumentos[1]
    else:
        modo = config.MODO_ENTRADA
        if modo == "fixo":
            modo = "controle"
    if modo not in MODOS:
        raise SystemExit("Uso: sudo python3 livre.py [controle|web|teclado]")
    return modo


def abrir_somente_controle():
    """Pedido explicito de "controle": sem ele, encerra em vez de usar o web."""
    try:
        import controle
    except ImportError:
        raise SystemExit("[-] evdev nao instalado (rode ./instalar.sh).")
    try:
        return controle, controle.abrir()
    except controle.ControleNaoEncontrado as erro:
        raise SystemExit("[-] {}".format(erro))


def main():
    config.MODO_ENTRADA = escolher_modo(sys.argv)
    somente_controle = sys.argv[1:2] == ["controle"]
    web.modo_livre = True   # vale tambem se o controle faltar e cair no web
    entrada = None
    dispositivo = None
    vigia = None
    try:
        robo.iniciar()
        vigia = seguranca.Vigia(proteger=True)
        vigia.start()
        print("[+] Vigia do braco direito ativo. Posicao: {}".format(vigia.base))

        if robo.liberado("passo"):
            print("[+] Movimentos liberados: {}".format(config.MOVIMENTOS_LIBERADOS))
        else:
            print("[!] Caminhada NAO liberada: so a danca vai funcionar.")
            print("    Para andar, rode antes: sudo python3 diagnostico.py")

        musica = robo.preparar_musica()
        if somente_controle:
            entrada, dispositivo = abrir_somente_controle()
        else:
            entrada, dispositivo = missao.abrir_entrada(missao.escolher_entrada())

        print("\n=== MODO LIVRE ===")
        print("frente | tras | esquerda | direita | danca | sair")
        if robo.giro_liberado():
            print("esquerda/direita GIRAM o robo\n")
        else:
            print("esquerda/direita dao passos LATERAIS\n")

        robo.postura_padrao()
        robo.led_normal()
        conduzir(entrada, dispositivo, musica)
        print("[+] Saindo do modo livre.")
        robo.postura_padrao()

    except KeyboardInterrupt:
        if seguranca.violado():
            print("[!] Parado pelo vigia. O robo NAO foi resetado.")
            print("    Motivo: {}".format(seguranca.violado()))
        else:
            print("\n[!] Interrompido pelo usuario.")
            seguranca.parada_de_emergencia()
            if robo.liberado("passo"):
                robo.sair_da_caminhada()
            robo.postura_padrao()
            robo.led_normal()

    except seguranca.BracoDireitoBloqueado as erro:
        seguranca.parada_de_emergencia()
        print("[!] Bloqueado por seguranca: {}".format(erro))

    except Exception:
        seguranca.parada_de_emergencia()
        raise

    finally:
        if vigia is not None:
            vigia.parar()
        if dispositivo is not None:
            entrada.fechar(dispositivo)


if __name__ == "__main__":
    main()
