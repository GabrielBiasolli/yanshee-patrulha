# -*- coding: utf-8 -*-
"""Protecao do braco direito: ele NUNCA pode se mexer.

- ler_braco_direito(): le os 3 angulos do braco direito.
- Vigia: thread que compara esses angulos com os do inicio do programa.
  No modo protecao, se o braco sair do lugar, faz a parada de emergencia
  e interrompe o programa (sem resetar o robo, porque o reset tambem
  poderia mexer o braco). No modo medicao (diagnostico), so anota o maior
  desvio.
"""

import _thread
import threading
import time

import YanAPI

import config

_violacao = None   # descricao do que aconteceu, se o vigia disparou

FALHAS_SEGUIDAS_MAX = 5   # leituras falhas seguidas = nao da para garantir


class BracoDireitoBloqueado(Exception):
    """Alguma parte do codigo tentou mexer o braco direito."""


def ler_braco_direito():
    """Devolve {servo: angulo} do braco direito, ou None se a leitura falhar."""
    try:
        resposta = YanAPI.get_servos_angles(list(config.BRACO_DIREITO))
        dados = resposta.get("data", {}) if isinstance(resposta, dict) else {}
        return dict((nome, int(dados[nome])) for nome in config.BRACO_DIREITO)
    except Exception:
        return None


def parada_de_emergencia():
    """Para movimento, caminhada e musica. Cada chamada e independente:
    se uma falhar, as outras ainda rodam."""
    for acao in (lambda: YanAPI.stop_play_motion(),
                 lambda: YanAPI.control_motion_gait(period=0),
                 lambda: YanAPI.stop_play_music()):
        try:
            acao()
        except Exception:
            pass


def violado():
    return _violacao


class Vigia(threading.Thread):

    def __init__(self, proteger=True):
        threading.Thread.__init__(self)
        self.daemon = True
        self.proteger = proteger
        self.ativo = True
        self.falhas = 0
        self.base = ler_braco_direito()
        if self.base is None:
            raise RuntimeError(
                "Nao consegui ler os angulos do braco direito. Por seguranca, "
                "o robo nao vai se mexer.")
        self.maior_desvio = 0

    def zerar(self):
        """Usa a posicao atual como referencia (modo medicao)."""
        base = ler_braco_direito()
        if base is not None:
            self.base = base
        self.maior_desvio = 0

    def run(self):
        while self.ativo:
            angulos = ler_braco_direito()
            if angulos is None:
                self.falhas += 1
                if self.falhas >= FALHAS_SEGUIDAS_MAX:
                    self._disparar("sem leitura do braco direito")
            else:
                self.falhas = 0
                desvio = max(abs(angulos[n] - self.base[n])
                             for n in config.BRACO_DIREITO)
                self.maior_desvio = max(self.maior_desvio, desvio)
                if desvio > config.LIMITE_DESVIO_GRAUS:
                    self._disparar("braco direito mexeu {} graus ({} -> {})".format(
                        desvio, self.base, angulos))
            time.sleep(config.INTERVALO_VIGIA)

    def parar(self):
        self.ativo = False

    def _disparar(self, motivo):
        if not self.proteger:
            return
        global _violacao
        _violacao = motivo
        self.ativo = False
        parada_de_emergencia()
        print("\n[!!!] PARADA DE EMERGENCIA: {}".format(motivo))
        _thread.interrupt_main()   # gera KeyboardInterrupt no programa principal
