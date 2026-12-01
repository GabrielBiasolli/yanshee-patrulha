#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Yanshee Expansion Board Rev. 1.0: LED RGB e display OLED 128x64 (I2C).

Pinagem e endereco conforme o projeto publico da placa:
https://github.com/brunonunesbr/yanshee_expansion_board

Testar so a placa (o robo nao se mexe):
    sudo python3 placa.py              # usa OLED_MODELO do config.py
    sudo python3 placa.py SH1106       # se a imagem sair deslocada/estranha

Uma falha na placa so gera um aviso: a patrulha continua sem ela.
Python 3.5. Textos sem acento de proposito.
"""

import sys
import threading
import time

import RPi.GPIO as GPIO

import config

LARGURA = 128
PAGINAS = 8       # cada pagina tem 8 linhas de pixels

# Fonte 5x7: 5 colunas por caractere, bit 0 = linha de cima.
FONTE = {
    " ": (0x00, 0x00, 0x00, 0x00, 0x00), "!": (0x00, 0x00, 0x5F, 0x00, 0x00),
    "-": (0x08, 0x08, 0x08, 0x08, 0x08),
    "0": (0x3E, 0x51, 0x49, 0x45, 0x3E), "1": (0x00, 0x42, 0x7F, 0x40, 0x00),
    "2": (0x42, 0x61, 0x51, 0x49, 0x46), "3": (0x21, 0x41, 0x45, 0x4B, 0x31),
    "4": (0x18, 0x14, 0x12, 0x7F, 0x10), "5": (0x27, 0x45, 0x45, 0x45, 0x39),
    "6": (0x3C, 0x4A, 0x49, 0x49, 0x30), "7": (0x01, 0x71, 0x09, 0x05, 0x03),
    "8": (0x36, 0x49, 0x49, 0x49, 0x36), "9": (0x06, 0x49, 0x49, 0x29, 0x1E),
    "A": (0x7E, 0x11, 0x11, 0x11, 0x7E), "B": (0x7F, 0x49, 0x49, 0x49, 0x36),
    "C": (0x3E, 0x41, 0x41, 0x41, 0x22), "D": (0x7F, 0x41, 0x41, 0x22, 0x1C),
    "E": (0x7F, 0x49, 0x49, 0x49, 0x41), "F": (0x7F, 0x09, 0x09, 0x09, 0x01),
    "G": (0x3E, 0x41, 0x49, 0x49, 0x7A), "H": (0x7F, 0x08, 0x08, 0x08, 0x7F),
    "I": (0x00, 0x41, 0x7F, 0x41, 0x00), "J": (0x20, 0x40, 0x41, 0x3F, 0x01),
    "K": (0x7F, 0x08, 0x14, 0x22, 0x41), "L": (0x7F, 0x40, 0x40, 0x40, 0x40),
    "M": (0x7F, 0x02, 0x0C, 0x02, 0x7F), "N": (0x7F, 0x04, 0x08, 0x10, 0x7F),
    "O": (0x3E, 0x41, 0x41, 0x41, 0x3E), "P": (0x7F, 0x09, 0x09, 0x09, 0x06),
    "Q": (0x3E, 0x41, 0x51, 0x21, 0x5E), "R": (0x7F, 0x09, 0x19, 0x29, 0x46),
    "S": (0x46, 0x49, 0x49, 0x49, 0x31), "T": (0x01, 0x01, 0x7F, 0x01, 0x01),
    "U": (0x3F, 0x40, 0x40, 0x40, 0x3F), "V": (0x1F, 0x20, 0x40, 0x20, 0x1F),
    "W": (0x3F, 0x40, 0x38, 0x40, 0x3F), "X": (0x63, 0x14, 0x08, 0x14, 0x63),
    "Y": (0x07, 0x08, 0x70, 0x08, 0x07), "Z": (0x61, 0x51, 0x49, 0x45, 0x43),
}

# sensor -> palavra no display
NOMES = {"som": "SOM", "movimento": "MOVIMENTO", "cartao": "CARTAO"}

_barramento = None
_deslocamento = 0
_leds_prontos = False
_piscando = None    # (thread, evento de parada)


def _aviso(o_que, erro):
    print("[!] Placa de expansao: {} falhou: {}".format(o_que, erro))


# --- LED RGB ------------------------------------------------------------------------

def _pinos():
    return (config.PLACA_LED_R, config.PLACA_LED_G, config.PLACA_LED_B)


def _cor(vermelho, verde, azul):
    if not _leds_prontos:
        return
    try:
        for pino, valor in zip(_pinos(), (vermelho, verde, azul)):
            GPIO.output(pino, valor)
    except Exception as erro:
        _aviso("LED", erro)


def _parar_pisca():
    global _piscando
    if _piscando is not None:
        thread, parar = _piscando
        parar.set()
        thread.join(2)
        _piscando = None


def _piscar_vermelho():
    global _piscando
    _parar_pisca()
    parar = threading.Event()

    def laco():
        aceso = True
        while not parar.is_set():
            _cor(1 if aceso else 0, 0, 0)
            aceso = not aceso
            parar.wait(0.2)

    thread = threading.Thread(target=laco)
    thread.daemon = True
    thread.start()
    _piscando = (thread, parar)


# --- OLED ---------------------------------------------------------------------------

def _abrir_i2c():
    try:
        from smbus2 import SMBus
    except ImportError:
        from smbus import SMBus     # pacote python3-smbus
    return SMBus(1)


def _comandos(valores):
    for valor in valores:
        _barramento.write_byte_data(config.PLACA_OLED_ENDERECO, 0x00, valor)


def _iniciar_oled(modelo):
    global _barramento, _deslocamento
    _barramento = _abrir_i2c()
    # o SH1106 tem 132 colunas: a imagem comeca 2 colunas depois
    _deslocamento = 2 if modelo == "SH1106" else 0
    bomba = [0xAD, 0x8B] if modelo == "SH1106" else [0x8D, 0x14, 0x20, 0x02]
    _comandos([0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40] + bomba +
              [0xA1, 0xC8, 0xDA, 0x12, 0x81, 0xCF, 0xDB, 0x40, 0xA4, 0xA6, 0xAF])


def desenhar(linhas):
    """Monta o quadro (8 paginas de 128 colunas) com ate duas palavras em
    letra dupla, centralizadas."""
    quadro = [[0] * LARGURA for _ in range(PAGINAS)]
    for indice, texto in enumerate(linhas[:2]):
        texto = texto.upper()[:10]       # 10 caracteres de 12 pixels
        coluna = (LARGURA - len(texto) * 12) // 2
        pagina = 1 + indice * 4
        for letra in texto:
            for bits in FONTE.get(letra, FONTE[" "]) + (0,):
                alto = 0
                for i in range(8):       # dobra a altura de cada pixel
                    if bits & (1 << i):
                        alto |= 3 << (2 * i)
                for _ in range(2):       # e a largura
                    quadro[pagina][coluna] = alto & 0xFF
                    quadro[pagina + 1][coluna] = alto >> 8
                    coluna += 1
    return quadro


def mostrar(*linhas):
    if _barramento is None:
        return
    try:
        for pagina, dados in enumerate(desenhar(list(linhas))):
            _comandos([0xB0 + pagina, _deslocamento & 0x0F,
                       0x10 | (_deslocamento >> 4)])
            for inicio in range(0, LARGURA, 16):
                _barramento.write_i2c_block_data(
                    config.PLACA_OLED_ENDERECO, 0x40, dados[inicio:inicio + 16])
    except Exception as erro:
        _aviso("display", erro)


# --- Interface usada pela patrulha -----------------------------------------------------

def iniciar(modelo=None):
    global _leds_prontos, _barramento
    if not config.PLACA_EXPANSAO:
        return
    try:
        GPIO.setwarnings(False)
        GPIO.setmode(GPIO.BCM)
        for pino in _pinos():
            GPIO.setup(pino, GPIO.OUT, initial=GPIO.LOW)
        _leds_prontos = True
    except Exception as erro:
        _aviso("LED", erro)
    try:
        _iniciar_oled(modelo or config.PLACA_OLED_MODELO)
    except Exception as erro:
        _barramento = None
        _aviso("display", erro)


def normal(texto="PATRULHA"):
    """LED verde e o estado atual no display."""
    _parar_pisca()
    _cor(0, 1, 0)
    mostrar(texto)


def alerta(sensor):
    """LED vermelho piscando e o que foi detectado no display."""
    if _leds_prontos:
        _piscar_vermelho()
    mostrar("ALERTA!", NOMES.get(sensor, sensor))


def desligar():
    """Apaga o LED e o display. Chamar antes do GPIO.cleanup()."""
    global _barramento, _leds_prontos
    _parar_pisca()
    _cor(0, 0, 0)
    _leds_prontos = False
    if _barramento is not None:
        mostrar()
        try:
            _barramento.close()
        except Exception:
            pass
        _barramento = None


def main():
    modelo = sys.argv[1].upper() if len(sys.argv) > 1 else None
    iniciar(modelo)
    try:
        print("[*] Normal: LED verde, display PATRULHA")
        normal()
        time.sleep(4)
        for sensor in ("som", "movimento"):
            print("[*] Alerta: {}".format(sensor))
            alerta(sensor)
            time.sleep(5)
        print("[+] Fim. Se o texto saiu torto, rode: sudo python3 placa.py SH1106")
    except KeyboardInterrupt:
        pass
    finally:
        desligar()
        GPIO.cleanup(list(_pinos()))


if __name__ == "__main__":
    main()
