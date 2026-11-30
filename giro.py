# -*- coding: utf-8 -*-
"""Giro sem o braco direito.

O 'turn around' pre-gravado mexe o braco direito. Aqui o giro usa uma COPIA do
TurnLeft/TurnRight do proprio robo, em que os servos 1, 2 e 3 (braco direito)
sao marcados com 0xFF = "nao mexer". Os originais so sao lidos, e as copias
sao apagadas ao encerrar o programa: nada fica desativado depois.
Validado no robo com o teste_controle_simples.py.

Formato .hts: cabecalho de 33 bytes, um registro de 33 bytes por quadro e um
final de 33 bytes. No quadro: FB BF ... angulos dos servos 1 a 17 nos bytes
8 a 24, soma dos bytes 2 a 30 no byte 31 e ED no byte 32.
"""

import os
import tempfile

import YanAPI

import config

REGISTRO = 33

# lado -> (movimento original do robo, nome da copia)
MOVIMENTOS = {"left": ("TurnLeft", "TurnLeft_semBD"),
              "right": ("TurnRight", "TurnRight_semBD")}

_prontos = False


class GiroIndisponivel(Exception):
    pass


def sem_braco_direito(dados):
    """Devolve a copia de um .hts sem os comandos do braco direito."""
    if len(dados) < 3 * REGISTRO or len(dados) % REGISTRO:
        raise ValueError("tamanho inesperado")
    novo = bytearray(dados)
    for inicio in range(REGISTRO, len(novo) - REGISTRO, REGISTRO):
        quadro = novo[inicio:inicio + REGISTRO]
        if (quadro[0], quadro[1], quadro[32]) != (0xFB, 0xBF, 0xED) \
                or sum(quadro[2:31]) & 0xFF != quadro[31]:
            raise ValueError("quadro em formato desconhecido")
        quadro[8:11] = b"\xff\xff\xff"
        quadro[31] = sum(quadro[2:31]) & 0xFF
        novo[inicio:inicio + REGISTRO] = quadro
    return bytes(novo)


def _achar(nome):
    for pasta in config.PASTAS_HTS:
        caminho = os.path.join(pasta, nome + ".hts")
        if os.path.exists(caminho):
            return caminho
    raise GiroIndisponivel("{}.hts nao encontrado em {}".format(
        nome, config.PASTAS_HTS))


def preparar():
    """Cria e envia as copias. Levanta GiroIndisponivel se algo falhar."""
    global _prontos
    try:
        for original, copia in MOVIMENTOS.values():
            with open(_achar(original), "rb") as arquivo:
                dados = sem_braco_direito(arquivo.read())
            novo = os.path.join(tempfile.mkdtemp(), copia + ".hts")
            with open(novo, "wb") as arquivo:
                arquivo.write(dados)
            YanAPI.delete_motion(copia)   # sobra de uma execucao anterior
            resposta = YanAPI.upload_motion(novo)
            if resposta.get("code") != 0:
                raise GiroIndisponivel("o robo recusou o envio: {}".format(resposta))
    except (IOError, ValueError) as erro:
        remover()
        raise GiroIndisponivel("nao consegui copiar o giro: {}".format(erro))
    except GiroIndisponivel:
        remover()
        raise
    _prontos = True


def remover():
    """Apaga as copias do robo."""
    global _prontos
    _prontos = False
    for _, copia in MOVIMENTOS.values():
        try:
            YanAPI.delete_motion(copia)
        except Exception as erro:
            print("[!] Nao consegui apagar {}: {}".format(copia, erro))


def nome_da_copia(lado):
    """Nome do movimento a tocar. So existe depois de preparar()."""
    if not _prontos:
        raise GiroIndisponivel("as copias do giro nao foram preparadas")
    return MOVIMENTOS[lado][1]
