# -*- coding: utf-8 -*-
"""Deteccao de rostos pela camera do proprio robo (YanAPI), sem fios.

So vale o que esta no campo de visao: o robo e baixo, entao a pessoa precisa
estar a uns passos de distancia, ou abaixada, de frente para ele.
"""

import YanAPI

_avisado = False


def _falhou(erro):
    global _avisado
    if not _avisado:
        print("[!] Camera indisponivel: {}".format(erro))
        _avisado = True


def iniciar():
    try:
        resposta = YanAPI.start_face_recognition("quantity")
        if resposta.get("code", 0) != 0:
            _falhou(resposta)
    except Exception as erro:
        _falhou(erro)


def rostos():
    """Quantidade de rostos vistos agora (0 se nada ou se falhar)."""
    try:
        resposta = YanAPI.get_visual_task_result("face", "quantity")
        return int((resposta.get("data") or {}).get("quantity", 0))
    except Exception as erro:
        _falhou(erro)
        return 0


def parar():
    try:
        YanAPI.stop_face_recognition("quantity")
    except Exception as erro:
        _falhou(erro)
