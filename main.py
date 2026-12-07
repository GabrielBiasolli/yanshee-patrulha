#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Patrulha Yanshee - ponto de entrada.

  config.py      constantes configuraveis (pinos, controle, tempos, danca)
  seguranca.py   protecao do braco direito: vigia e parada de emergencia
  diagnostico.py mede quais movimentos mexem o braco direito (rodar antes)
  robo.py        YanAPI: caminhada, giro, servos, LED e musica
  giro.py        copia temporaria do giro sem o braco direito
  calibrar_giro.py  quantas repeticoes do giro dao 90 graus
  placa.py       LED RGB e display da placa de expansao
  camera.py      deteccao do cartao vermelho pela camera do robo
  parada.py      botoes de parada da patrulha
  coreografia.py danca propria com musica (so braco esquerdo e cabeca)
  sensores.py    observacao nas pausas: camera, som e PIR (opcionais)
  testar_deteccao.py  mostra ao vivo o que os detectores veem
  controle.py    evdev: leitura do controle USB (8BitDo ou generico)
  web.py         controle pelo celular (pagina com botoes) para testes
  teclado.py     substituto do controle para testes (comandos no terminal)
  estado.py      estado atual da missao, exibido na pagina do celular
  patrulha.py    as fases: gravar, patrulhar, reagir
  livre.py       modo livre: mover o robo e testar a danca
  teste_controle.py  testa e calibra o controle, sem mexer o robo

Para testar sem o controle, mude MODO_ENTRADA no config.py para "web",
"teclado" ou "fixo".

Compativel com Python 3.5 (Raspberry Pi 3B do Yanshee).
Rodar de dentro desta pasta:  sudo python3 main.py [controle|web|teclado|fixo]

Os textos impressos nao tem acento de proposito: no Python 3.5 com locale "C"
um print() com acento derruba o programa com UnicodeEncodeError.
"""

import sys

import config
import giro
import parada
import patrulha
import placa
import robo
import seguranca
import sensores


def _usar_web_no_lugar(motivo):
    print("[!] {}".format(motivo))
    print("[!] Usando o modo web (celular) no lugar do controle.")
    import web
    return web


def escolher_entrada():
    """Devolve o modulo de entrada da Fase 1, ou None no modo "fixo".
    O import e feito aqui para os modos de teste nao exigirem o evdev."""
    if config.MODO_ENTRADA == "controle":
        try:
            import controle
        except ImportError:
            return _usar_web_no_lugar(
                "evdev nao instalado (rode ./instalar.sh).")
        return controle
    if config.MODO_ENTRADA == "web":
        import web
        return web
    if config.MODO_ENTRADA == "teclado":
        import teclado
        return teclado
    if config.MODO_ENTRADA == "fixo":
        return None
    raise ValueError("MODO_ENTRADA invalido: {}".format(config.MODO_ENTRADA))


def abrir_entrada(entrada):
    """Abre a entrada; se o controle nao estiver conectado, cai no modo web.
    Devolve (modulo, dispositivo)."""
    erro_controle = getattr(entrada, "ControleNaoEncontrado", None)
    if erro_controle is None:
        return entrada, entrada.abrir()
    try:
        return entrada, entrada.abrir()
    except erro_controle as erro:
        web = _usar_web_no_lugar(str(erro))
        return web, web.abrir()


def verificar_liberacao():
    """Sem a caminhada liberada pelo diagnostico, o robo nao patrulha."""
    if not robo.liberado("passo"):
        print("[!] A caminhada ('passo') nao esta em MOVIMENTOS_LIBERADOS.")
        print("    Rode antes, com os fios DESCONECTADOS:  sudo python3 diagnostico.py")
        print("    e copie para o config.py a linha que ele sugerir.")
        return False
    print("[+] Movimentos liberados: {}".format(config.MOVIMENTOS_LIBERADOS))
    return True


def main():
    entrada = None
    dispositivo = None
    vigia = None
    botao = None
    try:
        entrada = escolher_entrada()
        robo.iniciar()

        # O vigia comeca ANTES de qualquer movimento e roda ate o fim.
        vigia = seguranca.Vigia(proteger=True)
        vigia.start()
        print("[+] Vigia do braco direito ativo. Posicao: {}".format(vigia.base))
        if not verificar_liberacao():
            return

        sensores.configurar()
        placa.iniciar()
        placa.normal("GRAVANDO")
        musica = robo.preparar_musica()
        print("[+] Musica da danca: '{}'".format(musica))

        robo.preparar_giro()
        robo.postura_padrao()
        robo.led_normal()

        if entrada is None:
            trajeto = list(config.TRAJETO_FIXO)
            print("[+] Modo fixo: pulando a gravacao. Trajeto: {}".format(trajeto))
        else:
            entrada, dispositivo = abrir_entrada(entrada)
            trajeto = patrulha.gravar_trajeto(entrada, dispositivo)

        # a partir daqui, os botoes de parada valem a qualquer momento
        tem_controle = hasattr(entrada, "ler_estado")
        botao = parada.Botao(entrada if tem_controle else None, dispositivo)
        print("[+] Para PARAR: {}".format(botao.fontes()))
        botao.start()
        sensor = patrulha.patrulhar(trajeto)
        if sensor == "parada":
            print("\n[!] Patrulha parada pela pagina.")
            robo.postura_padrao()
            robo.led_normal()
        else:
            patrulha.reagir_anormalidade(sensor, musica)
        print("\n[+] Missao concluida. Encerrando.")

    except KeyboardInterrupt:
        if seguranca.violado():
            # Nao reseta: o reset tambem poderia mexer o braco.
            print("[!] Programa parado pelo vigia. O robo NAO foi resetado.")
            print("    Motivo: {}".format(seguranca.violado()))
        else:
            if parada.pedida():
                print("[!] Patrulha parada pelo {}.".format(parada.pedida()))
            else:
                print("\n[!] Interrompido pelo usuario.")
            try:
                seguranca.parada_de_emergencia()
                if robo.liberado("passo"):
                    robo.sair_da_caminhada()   # sai da pose agachada
                robo.postura_padrao()
                robo.led_normal()
            except Exception as erro:
                print("[!] Falha ao parar o robo: {}".format(erro))

    except (seguranca.BracoDireitoBloqueado, robo.MovimentoNaoLiberado,
            giro.GiroIndisponivel) as erro:
        seguranca.parada_de_emergencia()
        print("[!] Bloqueado por seguranca: {}".format(erro))

    except Exception:
        seguranca.parada_de_emergencia()
        raise

    finally:
        if botao is not None:
            botao.parar()
        if vigia is not None:
            vigia.parar()
            giro.remover()
        if dispositivo is not None:
            entrada.fechar(dispositivo)
        placa.desligar()     # antes do GPIO.cleanup()
        sensores.liberar()
        print("[+] GPIO liberado.")


def escolher_pelo_comando(argumentos):
    """"sudo python3 main.py web" vale no lugar do MODO_ENTRADA, sem editar
    arquivo no robo."""
    if len(argumentos) > 1:
        if argumentos[1] not in ("controle", "web", "teclado", "fixo"):
            raise SystemExit("Uso: sudo python3 main.py [controle|web|teclado|fixo]")
        config.MODO_ENTRADA = argumentos[1]


if __name__ == "__main__":
    escolher_pelo_comando(sys.argv)
    main()


# ============================================================================
# COMANDOS UTEIS (rodar no terminal do Yanshee, via SSH)
# ============================================================================
# 0) Instalar as dependencias do controle (uma vez):
#      ./instalar.sh
#
# 1) Calibrar e conferir o controle (o robo nao se mexe):
#      sudo python3 teste_controle.py calibrar
#      sudo python3 teste_controle.py
#
# 2) Descobrir quais movimentos nao mexem o braco direito (fios DESCONECTADOS):
#      sudo python3 diagnostico.py
#
# 3) Listar as musicas que ja estao no robo:
#      python3 -c "import YanAPI; YanAPI.yan_api_init('127.0.0.1'); print(YanAPI.get_media_music_list())"
#
# 4) Testar so a danca:
#      sudo python3 coreografia.py
#
# 5) Modo livre (andar a vontade e dancar):
#      sudo python3 livre.py
#
# 6) Rodar a missao (de dentro da pasta do projeto):
#      sudo python3 main.py
