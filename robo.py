# -*- coding: utf-8 -*-
"""Acoes do Yanshee via YanAPI, todas passando pelas travas de seguranca
do braco direito (veja seguranca.py e config.py)."""

import json
import os
import time

import YanAPI

import config
import giro
import terminal  # noqa: F401 - print tolerante a nomes em chines
from seguranca import BracoDireitoBloqueado

# Faixa de angulo permitida por servo (documentacao oficial da YanAPI).
FAIXA_SERVO = {
    "LeftShoulderRoll": (0, 180), "LeftShoulderFlex": (0, 180),
    "LeftElbowFlex": (0, 180), "NeckLR": (15, 165),
}


class MovimentoNaoLiberado(Exception):
    """Movimento pre-gravado fora de MOVIMENTOS_LIBERADOS."""


def iniciar():
    YanAPI.yan_api_init(config.ROBO_IP)
    # Levantar sozinho depois de uma queda usa os bracos: desligado.
    try:
        YanAPI.set_robot_fall_management_state(False)
    except Exception as erro:
        print("[!] Nao consegui desligar o levantar-sozinho: {}".format(erro))


def liberado(nome):
    return nome in config.MOVIMENTOS_LIBERADOS


def giro_liberado():
    return liberado("giro")


def _exigir_liberado(nome):
    if not liberado(nome):
        raise MovimentoNaoLiberado(
            "'{}' nao esta em MOVIMENTOS_LIBERADOS (rode diagnostico.py)".format(nome))


# --- Esperas com limite de tempo ----------------------------------------------------
# As funcoes sync_* da YanAPI esperam sem limite e travaram no robo.

def _esperar(condicao, limite):
    fim = time.time() + limite
    while time.time() < fim:
        if condicao():
            return
        time.sleep(0.2)
    print("[!] Sem confirmacao do robo em {} s; seguindo.".format(int(limite)))


def _estado_marcha():
    return YanAPI.get_motion_gait_state().get("data", {}).get("status")


# --- Movimentos pre-gravados ---------------------------------------------------

def tocar_movimento(nome, direcao="", repeat=1, checar=True, liberacao=None):
    """Executa um movimento pre-gravado e so retorna quando ele termina."""
    if checar:
        _exigir_liberado(liberacao or nome)
    resposta = YanAPI.start_play_motion(name=nome, direction=direcao,
                                        speed="normal", repeat=repeat)
    if resposta.get("code", 0) != 0:
        print("[!] Movimento '{}' retornou: {}".format(nome, resposta))
        return
    time.sleep(1)   # tempo para comecar
    _esperar(lambda: YanAPI.get_current_motion_play_state()
             .get("data", {}).get("status") != "run", 10 * repeat)


def girar(lado, repeat=1, checar=True):
    """Gira ("left" ou "right") com a copia sem o braco direito (giro.py)."""
    if checar:
        _exigir_liberado("giro")
    tocar_movimento(giro.nome_da_copia(lado), repeat=repeat, checar=False)


def chutar(checar=True):
    """Chute: copia de um movimento pronto, sem o braco direito."""
    if checar:
        _exigir_liberado("chute")
    tocar_movimento(giro.nome_do_chute(), checar=False)


def preparar_chute():
    if not liberado("chute"):
        return
    try:
        print("[+] Chute pronto (copia de {}).".format(giro.preparar_chute()))
    except giro.GiroIndisponivel as erro:
        print("[!] Chute desativado: {}".format(erro))
        config.MOVIMENTOS_LIBERADOS = [m for m in config.MOVIMENTOS_LIBERADOS
                                       if m != "chute"]


# --- Calibracao do giro (gravada no proprio robo) -----------------------------------

ARQUIVO_CALIBRACAO = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                  "calibracao.json")


def ler_calibracao_giro():
    try:
        with open(ARQUIVO_CALIBRACAO) as arquivo:
            valores = json.load(arquivo)
        return valores if isinstance(valores, dict) else {}
    except (IOError, ValueError):
        return {}


def salvar_calibracao_giro(valores):
    """Grava junto com o que ja estava salvo (calibrar so o 180 mantem o 90)."""
    todos = ler_calibracao_giro()
    todos.update(valores)
    with open(ARQUIVO_CALIBRACAO, "w") as arquivo:
        json.dump(todos, arquivo)


def repeticoes_90(lado):
    """Repeticoes do giro que dao 90 graus ("left" ou "right")."""
    try:
        with open(ARQUIVO_CALIBRACAO) as arquivo:
            return int(json.load(arquivo)[lado])
    except (IOError, ValueError, KeyError, TypeError):
        print("[!] Giro NAO calibrado: rode sudo python3 calibrar_giro.py")
        return config.GIRO_90_PADRAO


def repeticoes_180():
    """Repeticoes do giro para a esquerda que dao 180 graus. Calibrado a parte:
    o dobro do giro de 90 passou do ponto no robo."""
    try:
        return int(ler_calibracao_giro()["180"])
    except (KeyError, ValueError, TypeError):
        print("[!] Giro de 180 NAO calibrado: rode sudo python3 calibrar_giro.py 180")
        return 2 * repeticoes_90("left")


def preparar_giro():
    """Envia as copias do giro, se ele estiver liberado. Se nao der, tira o
    giro dos liberados: o robo passa a usar so passos."""
    if not giro_liberado():
        return
    try:
        giro.preparar()
        print("[+] Giro sem o braco direito pronto.")
    except giro.GiroIndisponivel as erro:
        print("[!] Giro desativado: {}".format(erro))
        config.MOVIMENTOS_LIBERADOS = [m for m in config.MOVIMENTOS_LIBERADOS
                                       if m != "giro"]


def postura_padrao():
    """Volta a posicao padrao, se o reset estiver liberado."""
    if liberado("reset"):
        tocar_movimento("reset")
    else:
        print("[*] 'reset' nao liberado: robo fica na posicao atual.")


# --- Caminhada por passos (sem balancar os bracos) ----------------------------------

def comecar_marcha(velocidade_frente, velocidade_lateral, passos, checar=True):
    """Comeca a andar (sempre com wave=False) e retorna na hora.
    Devolve False se o robo recusar."""
    if checar:
        _exigir_liberado("passo")
    resposta = YanAPI.control_motion_gait(
        speed_v=velocidade_frente, speed_h=velocidade_lateral, steps=passos,
        period=config.PERIODO_PASSO, wave=False)
    if resposta.get("code", 0) != 0:
        print("[!] O robo recusou a caminhada: {}".format(resposta))
        return False
    return True


def parar_marcha():
    YanAPI.control_motion_gait(period=0)


def marcha_terminou():
    return _estado_marcha() in (3, 5, 8)


def andar(velocidade_frente, velocidade_lateral, passos=None, checar=True):
    """Da alguns passos e sai do modo de caminhada."""
    if passos is None:
        passos = config.PASSOS_POR_COMANDO
    if not comecar_marcha(velocidade_frente, velocidade_lateral, passos, checar):
        return
    time.sleep(1)   # tempo para comecar
    _esperar(lambda: _estado_marcha() in (3, 4, 5, 7, 8), max(8, 2 * passos))
    sair_da_caminhada()


def sair_da_caminhada(limite=10.0):
    try:
        YanAPI.exit_motion_gait()
        # 7 = saiu do modo de caminhada, 8 = ocioso
        _esperar(lambda: _estado_marcha() in (7, 8), limite)
    except Exception as erro:
        print("[!] Falha ao sair da caminhada: {}".format(erro))


# --- Acoes do trajeto ----------------------------------------------------------------

def velocidades(acao):
    """(velocidade para frente, velocidade lateral) de uma acao de caminhada."""
    return {"frente": (config.VELOCIDADE_FRENTE, 0),
            "tras": (-config.VELOCIDADE_FRENTE, 0),
            "esquerda": (0, config.VELOCIDADE_LATERAL),
            "direita": (0, -config.VELOCIDADE_LATERAL)}[acao]


def executar_passo(acao):
    """Executa "frente", "tras", "esquerda", "direita" (passos laterais),
    "girar_esquerda", "girar_direita" ou "giro_180"."""
    print("[>] {}".format(acao))
    if acao in ("frente", "tras", "esquerda", "direita"):
        andar(*velocidades(acao))
    elif acao == "girar_esquerda":
        girar("left", repeticoes_90("left"))
    elif acao == "girar_direita":
        girar("right", repeticoes_90("right"))
    elif acao == "giro_180":
        girar("left", repeticoes_180())
    else:
        raise ValueError("acao desconhecida: {}".format(acao))


# --- Servos individuais (danca) -----------------------------------------------

def ler_servos(nomes):
    resposta = YanAPI.get_servos_angles(list(nomes))
    dados = resposta.get("data", {}) if isinstance(resposta, dict) else {}
    return dict((nome, int(dados[nome])) for nome in nomes)


def mover_servos(angulos, duracao_ms):
    """Move servos individuais. RECUSA qualquer servo do braco direito e
    limita cada angulo a faixa permitida. Espera o movimento terminar."""
    proibidos = [nome for nome in angulos if nome in config.BRACO_DIREITO]
    if proibidos:
        raise BracoDireitoBloqueado(
            "Comando recusado: tentou mexer {}".format(proibidos))
    # So os servos de FAIXA_SERVO (braco esquerdo e cabeca) podem ser
    # comandados individualmente; pernas ficam de fora para o robo nao cair.
    desconhecidos = [nome for nome in angulos if nome not in FAIXA_SERVO]
    if desconhecidos:
        raise ValueError("Servos nao permitidos na danca: {}".format(desconhecidos))

    seguros = {}
    for nome, angulo in angulos.items():
        minimo, maximo = FAIXA_SERVO[nome]
        seguros[nome] = int(max(minimo, min(maximo, angulo)))

    duracao_ms = int(max(200, min(4000, duracao_ms)))
    inicio = time.time()
    YanAPI.set_servos_angles(seguros, duracao_ms)
    restante = duracao_ms / 1000.0 - (time.time() - inicio)
    if restante > 0:
        time.sleep(restante)


# --- LED -------------------------------------------------------------------------

def definir_led(cor, modo):
    try:
        YanAPI.set_robot_led("button", cor, modo)
    except Exception as erro:
        print("[!] Falha ao ajustar o LED: {}".format(erro))


def led_normal():
    definir_led(*config.LED_NORMAL)


def led_alerta():
    definir_led(*config.LED_ALERTA)


# --- Musica ------------------------------------------------------------------------

def _musicas_no_robo():
    try:
        resposta = YanAPI.get_media_music_list()
        lista = resposta.get("data", {}).get("music", [])
        return [str(item.get("name", item)) if isinstance(item, dict) else str(item)
                for item in lista]
    except Exception as erro:
        print("[!] Nao consegui listar as musicas: {}".format(erro))
        return []


def preparar_musica():
    """Garante que a musica da danca esta no robo. Devolve o nome a tocar,
    ou None se nao houver musica nenhuma."""
    musicas = _musicas_no_robo()
    if config.NOME_MUSICA in musicas:
        return config.NOME_MUSICA

    pasta = os.path.dirname(os.path.abspath(__file__))
    arquivo = os.path.join(pasta, config.ARQUIVO_MUSICA)
    if os.path.exists(arquivo):
        print("[*] Enviando {} para o robo...".format(config.ARQUIVO_MUSICA))
        try:
            YanAPI.upload_media_music(arquivo)
            return os.path.basename(arquivo)
        except Exception as erro:
            print("[!] Falha ao enviar a musica: {}".format(erro))

    if musicas:
        # prefere um nome que o terminal consiga mostrar
        legiveis = [m for m in musicas if all(ord(c) < 128 for c in m)]
        escolhida = (legiveis or musicas)[0]
        print("[!] '{}' nao encontrada; usando '{}'. Musicas no robo: {}".format(
            config.NOME_MUSICA, escolhida, musicas))
        return escolhida
    print("[!] Nenhuma musica disponivel: a danca sera sem som.")
    return None


def tocar_musica(nome):
    """Comeca a tocar e retorna na hora (a danca acontece junto)."""
    if not nome:
        return
    try:
        YanAPI.set_robot_volume_value(config.VOLUME_MUSICA)
        YanAPI.start_play_music(nome)
    except Exception as erro:
        print("[!] Falha ao tocar a musica: {}".format(erro))


def parar_musica():
    try:
        YanAPI.stop_play_music()
    except Exception:
        pass
