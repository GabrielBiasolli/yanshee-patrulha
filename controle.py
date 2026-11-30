# -*- coding: utf-8 -*-
"""Leitura do controle USB (8BitDo ou generico) via evdev.

Cada modelo e cada modo do controle manda codigos diferentes, entao o
mapeamento pode ser CALIBRADO no proprio robo:

    sudo python3 teste_controle.py calibrar

Isso grava o controle_mapa.json. Sem esse arquivo, vale o mapeamento padrao
do config.py.

Um "acionamento" e a tripla (tipo, codigo, sentido): botao apertado
(sentido 1) ou eixo/HAT empurrado para um lado (sentido -1 ou 1).
"""

import json
import os

from evdev import InputDevice, ecodes, list_devices

import config

COMANDOS = ("frente", "tras", "esquerda", "direita", "girar_esquerda",
            "girar_direita", "start", "danca", "sair", "soco", "jab", "chute")

# Botoes do modo XInput (driver xpad), o do 8BitDo validado no robo.
_BOTOES_XPAD = {315: "start", 304: "danca", 314: "sair"}

ARQUIVO_MAPA = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "controle_mapa.json")

# Faixa de codigos de botoes de joystick/gamepad (BTN_JOYSTICK..BTN_GAMEPAD).
# Teclado e mouse nao tem nenhum botao nessa faixa.
_BOTOES_JOYSTICK = range(0x120, 0x140)

_ZONA_MORTA = 0.6   # fracao do curso do eixo para contar como "empurrado"

_mapa = {}      # (tipo, codigo, sentido) -> comando
_faixas = {}    # codigo do eixo -> (minimo, maximo)
_posicao = {}   # codigo do eixo -> sentido atual (-1, 0, 1)
_segurados = []  # acionamentos mantidos agora, do mais antigo ao mais novo


class ControleNaoEncontrado(Exception):
    pass


def _caminho(dispositivo):
    return getattr(dispositivo, "path", getattr(dispositivo, "fn", "?"))


def _procurar_controle():
    """Devolve o primeiro joystick/gamepad conectado, ou None."""
    for caminho in list_devices():
        dispositivo = InputDevice(caminho)
        botoes = dispositivo.capabilities().get(ecodes.EV_KEY, [])
        if any(codigo in _BOTOES_JOYSTICK for codigo in botoes):
            return dispositivo
        dispositivo.close()
    return None


# --- Mapeamento ----------------------------------------------------------------

def mapa_padrao():
    """Mapeamento do config.py. Aceita o direcional como eixo ou como HAT."""
    mapa = {}
    for horizontal, vertical in ((config.EIXO_HORIZONTAL, config.EIXO_VERTICAL),
                                 (ecodes.ABS_HAT0X, ecodes.ABS_HAT0Y)):
        mapa[(ecodes.EV_ABS, vertical, -1)] = "frente"
        mapa[(ecodes.EV_ABS, vertical, 1)] = "tras"
        mapa[(ecodes.EV_ABS, horizontal, -1)] = "esquerda"
        mapa[(ecodes.EV_ABS, horizontal, 1)] = "direita"
    mapa[(ecodes.EV_ABS, config.EIXO_GIRO, -1)] = "girar_esquerda"
    mapa[(ecodes.EV_ABS, config.EIXO_GIRO, 1)] = "girar_direita"
    for codigo, comando in _BOTOES_XPAD.items():
        mapa[(ecodes.EV_KEY, codigo, 1)] = comando
    mapa[(ecodes.EV_KEY, config.BOTAO_START, 1)] = "start"
    mapa[(ecodes.EV_KEY, config.BOTAO_DANCA, 1)] = "danca"
    mapa[(ecodes.EV_KEY, config.BOTAO_SAIR, 1)] = "sair"
    mapa[(ecodes.EV_KEY, config.BOTAO_SOCO, 1)] = "soco"
    mapa[(ecodes.EV_KEY, config.BOTAO_JAB, 1)] = "jab"
    mapa[(ecodes.EV_KEY, config.BOTAO_CHUTE, 1)] = "chute"
    return mapa


def carregar_mapa():
    """Devolve (mapa, origem): o calibrado, se existir, ou o padrao."""
    if not os.path.exists(ARQUIVO_MAPA):
        return mapa_padrao(), "padrao do config.py"
    try:
        with open(ARQUIVO_MAPA) as arquivo:
            dados = json.load(arquivo)
        mapa = dict(((int(tipo), int(codigo), int(sentido)), comando)
                    for comando, (tipo, codigo, sentido)
                    in dados["comandos"].items())
    except (IOError, ValueError, KeyError, TypeError) as erro:
        print("[!] controle_mapa.json invalido ({}). Usando o padrao.".format(erro))
        return mapa_padrao(), "padrao do config.py"
    # comandos que a calibracao nao tem (arquivo antigo) vem do padrao
    calibrados = set(mapa.values())
    for chave, comando in mapa_padrao().items():
        if comando not in calibrados:
            mapa.setdefault(chave, comando)
    return mapa, "calibrado (controle_mapa.json)"


def salvar_mapa(comandos, nome_controle):
    """`comandos` e um dicionario comando -> (tipo, codigo, sentido)."""
    dados = {"controle": nome_controle,
             "comandos": dict((c, list(v)) for c, v in comandos.items())}
    with open(ARQUIVO_MAPA, "w") as arquivo:
        json.dump(dados, arquivo, indent=2, sort_keys=True)
        arquivo.write("\n")


# --- Eventos -------------------------------------------------------------------

def _sentido_do_eixo(valor, minimo, maximo):
    meio = (maximo - minimo) / 2.0
    if meio <= 0:
        return 0
    posicao = (valor - (minimo + meio)) / meio   # -1.0 a 1.0
    if posicao > _ZONA_MORTA:
        return 1
    if posicao < -_ZONA_MORTA:
        return -1
    return 0


def preparar(dispositivo):
    """Le a faixa e a posicao de repouso de cada eixo do controle."""
    _faixas.clear()
    _posicao.clear()
    del _segurados[:]
    for codigo, info in dispositivo.capabilities().get(ecodes.EV_ABS, []):
        _faixas[codigo] = (info.min, info.max)
        _posicao[codigo] = _sentido_do_eixo(info.value, info.min, info.max)


def _segurar(chave, apertado):
    if not apertado:
        if chave in _segurados:
            _segurados.remove(chave)
    elif chave not in _segurados:
        _segurados.append(chave)


def detectar_acionamento(evento):
    """Devolve (tipo, codigo, sentido) quando um botao e apertado ou um eixo
    SAI do repouso para um lado. Ignora o soltar e a repeticao."""
    if evento.type == ecodes.EV_KEY:
        _segurar((evento.type, evento.code, 1), evento.value != 0)
        if evento.value == 1:
            return (evento.type, evento.code, 1)
    elif evento.type == ecodes.EV_ABS and evento.code in _faixas:
        sentido = _sentido_do_eixo(evento.value, *_faixas[evento.code])
        if sentido != _posicao.get(evento.code, 0):
            _posicao[evento.code] = sentido
            for lado in (-1, 1):
                _segurar((evento.type, evento.code, lado), lado == sentido)
            if sentido:
                return (evento.type, evento.code, sentido)
    return None


def traduzir_evento(evento):
    """Converte um evento do evdev em um dos COMANDOS, ou None."""
    return _mapa.get(detectar_acionamento(evento))


# --- Interface usada pelos programas ---------------------------------------------

def abrir():
    if config.DEVICE_PATH:
        try:
            dispositivo = InputDevice(config.DEVICE_PATH)
        except OSError as erro:
            raise ControleNaoEncontrado(
                "Nao consegui abrir {}: {}".format(config.DEVICE_PATH, erro))
    else:
        dispositivo = _procurar_controle()
        if dispositivo is None:
            raise ControleNaoEncontrado(
                "Nenhum controle USB encontrado. Ele esta conectado?")

    preparar(dispositivo)
    mapa, origem = carregar_mapa()
    _mapa.clear()
    _mapa.update(mapa)

    print("[+] Controle: {} ({})".format(dispositivo.name, _caminho(dispositivo)))
    print("[+] Mapeamento: {}".format(origem))
    try:
        dispositivo.grab()   # uso exclusivo: os botoes nao vazam para o sistema
    except IOError:
        pass
    return dispositivo


def fechar(dispositivo):
    try:
        dispositivo.ungrab()
    except IOError:
        pass
    dispositivo.close()


def descartar_pendentes(dispositivo):
    """Joga fora o que foi apertado enquanto o robo se mexia, para nao
    virar passo fantasma."""
    evento = dispositivo.read_one()
    while evento is not None:
        detectar_acionamento(evento)   # mantem a posicao dos eixos em dia
        evento = dispositivo.read_one()


def ler_pendente(dispositivo):
    """Sem bloquear: devolve o proximo comando ja apertado, ou None."""
    evento = dispositivo.read_one()
    while evento is not None:
        comando = traduzir_evento(evento)
        if comando:
            return comando
        evento = dispositivo.read_one()
    return None


def ler_estado(dispositivo):
    """Sem bloquear: devolve (comandos segurados agora, comandos recem
    apertados)."""
    novos = []
    evento = dispositivo.read_one()
    while evento is not None:
        comando = traduzir_evento(evento)
        if comando:
            novos.append(comando)
        evento = dispositivo.read_one()
    return [_mapa[c] for c in _segurados if c in _mapa], novos


def esperar_comando(dispositivo):
    """Bloqueia ate chegar um comando valido do controle."""
    for evento in dispositivo.read_loop():
        comando = traduzir_evento(evento)
        if comando:
            return comando
