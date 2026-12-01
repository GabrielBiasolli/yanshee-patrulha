# -*- coding: utf-8 -*-
"""Deteccao do cartao vermelho pela camera do proprio robo (YanAPI), sem fios.

Mostre o cartao de frente para a camera, perto o bastante para ele ocupar boa
parte da imagem, com o ambiente iluminado.
"""

import time

import YanAPI

import config

_avisado = False


def _falhou(erro):
    global _avisado
    if not _avisado:
        print("[!] Camera indisponivel: {}".format(erro))
        _avisado = True


def _nomes_de_cor(dado):
    """Junta os nomes de cor da resposta, seja lista de textos ou de
    {"name": ...}."""
    if isinstance(dado, str):
        return [dado.lower()]
    if isinstance(dado, dict):
        dado = [dado.get("name")] if "name" in dado else list(dado.values())
    nomes = []
    if isinstance(dado, (list, tuple)):
        for item in dado:
            nomes.extend(_nomes_de_cor(item))
    return nomes


def cores(limite=None):
    """Faz UMA leitura de cor e devolve os nomes vistos ([] se falhar)."""
    if limite is None:
        limite = config.TEMPO_MAXIMO_LEITURA
    marca = int(time.time() * 1000)
    try:
        resposta = YanAPI.start_color_recognition(marca)
        if resposta.get("code", 0) != 0:
            _falhou(resposta)
            return []
        fim = time.time() + limite
        while time.time() < fim:
            resultado = YanAPI.get_visual_task_result("color", "color_detect")
            # so vale o resultado DESTA leitura, ja terminada
            if (resultado.get("timestamp") == marca
                    and resultado.get("status") == "idle"):
                return _nomes_de_cor((resultado.get("data") or {}).get("color"))
            time.sleep(0.2)
        _falhou("sem resultado em {} s".format(limite))
    except Exception as erro:
        _falhou(erro)
    finally:
        try:
            YanAPI.stop_color_recognition(marca)
        except Exception:
            pass
    return []


def cartao_visto():
    return config.COR_DO_CARTAO in cores()
