# -*- coding: utf-8 -*-
"""Impede que um texto com caracteres que o terminal nao escreve derrube o
programa. O robo devolve nomes de musica e mensagens em chines, e no Python 3.5
com terminal latin-1 um print() deles gera UnicodeEncodeError.

Basta importar: os caracteres impossiveis saem como \\uXXXX.
"""

import io
import sys


def _tolerante(fluxo):
    if not hasattr(fluxo, "buffer"):
        return fluxo
    fluxo.flush()
    return io.TextIOWrapper(fluxo.buffer, encoding=fluxo.encoding,
                            errors="backslashreplace", line_buffering=True)


sys.stdout = _tolerante(sys.stdout)
sys.stderr = _tolerante(sys.stderr)
