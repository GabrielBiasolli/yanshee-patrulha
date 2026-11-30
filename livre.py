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
import time

import config
import coreografia
import estado
import giro
import main as missao
import robo
import seguranca
import web

ANDAR = ("frente", "tras", "esquerda", "direita")
GIRAR = ("girar_esquerda", "girar_direita")
MOVIMENTOS = ANDAR + GIRAR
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


GOLPES = {"soco": coreografia.socar, "jab": coreografia.jab,
          "chute": robo.chutar}


def golpear(nome):
    print("[>] {}".format(nome))
    estado.atualizar(mensagem=nome)
    try:
        GOLPES[nome]()
    except robo.MovimentoNaoLiberado as erro:
        print("[!] {}".format(erro))
    estado.atualizar(mensagem="Pronto")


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
        elif comando in GOLPES:
            golpear(comando)
        elif comando in MOVIMENTOS:
            mover(comando)


def conduzir_segurando(controle, dispositivo, musica):
    """Controle USB: segurar anda, soltar para. Analogico direito gira."""
    andando = None      # comando da caminhada em andamento
    na_marcha = False   # o robo esta no modo de caminhada
    avisado = None
    parado_desde = inicio = 0
    while True:
        segurados, novos = controle.ler_estado(dispositivo)
        comando = next((c for c in segurados if c in GIRAR), None)
        if comando is None:
            comando = next((c for c in segurados if c in ANDAR), None)

        # nao liberado: avisa uma vez e ignora
        if comando is not None:
            liberado = (robo.giro_liberado() if comando in GIRAR
                        else robo.liberado("passo"))
            if not liberado:
                if comando != avisado:
                    print("[!] '{}' nao liberado (rode diagnostico.py)".format(comando))
                avisado, comando = comando, None

        if "sair" in novos or "danca" in novos:
            if andando:
                robo.parar_marcha()
            if na_marcha:
                robo.sair_da_caminhada()
            andando, na_marcha = None, False
            if "sair" in novos:
                return
            dancar(controle, dispositivo, musica)
            continue

        golpe = next((c for c in novos if c in GOLPES), None)
        if golpe:
            if na_marcha:
                robo.parar_marcha()
                robo.sair_da_caminhada()
                andando, na_marcha = None, False
            golpear(golpe)
        elif comando in GIRAR:
            if na_marcha:
                robo.parar_marcha()
                robo.sair_da_caminhada()
                andando, na_marcha = None, False
            robo.executar_passo(comando)
        elif comando != andando:
            if andando:
                robo.parar_marcha()
                time.sleep(0.5)
                parado_desde = time.time()
            if comando:
                print("[>] {}".format(comando))
                frente, lado = robo.velocidades(comando)
                robo.comecar_marcha(frente, lado, config.PASSOS_MAXIMOS)
                na_marcha = True
                inicio = time.time()
            andando = comando
        elif andando and time.time() - inicio > 1.5 and robo.marcha_terminou():
            frente, lado = robo.velocidades(andando)
            robo.comecar_marcha(frente, lado, config.PASSOS_MAXIMOS)
            inicio = time.time()
        elif (na_marcha and not andando
              and time.time() - parado_desde > config.DESCANSO_MARCHA):
            robo.sair_da_caminhada()
            na_marcha = False
        time.sleep(0.05)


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
        robo.preparar_giro()
        robo.preparar_chute()
        if somente_controle:
            entrada, dispositivo = abrir_somente_controle()
        else:
            entrada, dispositivo = missao.abrir_entrada(missao.escolher_entrada())

        print("\n=== MODO LIVRE ===")
        print("frente | tras | esquerda | direita (de lado) | danca | sair")
        if robo.giro_liberado():
            print("Girar: analogico direito, botoes na pagina ou z / c\n")
        else:
            print("Giro nao liberado.\n")

        robo.postura_padrao()
        robo.led_normal()
        if hasattr(entrada, "ler_estado"):
            print("SEGURE o direcional para andar e solte para parar.")
            conduzir_segurando(entrada, dispositivo, musica)
        else:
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

    except (seguranca.BracoDireitoBloqueado, giro.GiroIndisponivel) as erro:
        seguranca.parada_de_emergencia()
        print("[!] Bloqueado por seguranca: {}".format(erro))

    except Exception:
        seguranca.parada_de_emergencia()
        raise

    finally:
        if vigia is not None:
            vigia.parar()
            giro.remover()
        if dispositivo is not None:
            entrada.fechar(dispositivo)


if __name__ == "__main__":
    main()
