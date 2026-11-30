#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Teste e calibracao do controle USB. O ROBO NAO SE MEXE (nem usa a YanAPI).

    sudo python3 teste_controle.py            # mostra o que cada botao manda
    sudo python3 teste_controle.py calibrar   # ensina os botoes ao programa

Ctrl+C encerra.
"""

import sys

try:
    from evdev import InputDevice, ecodes, list_devices
    import controle
except ImportError:
    print("[-] evdev nao instalado. Rode ./instalar.sh")
    sys.exit(1)

PEDIDOS = (
    ("frente", "direcional para CIMA"),
    ("tras", "direcional para BAIXO"),
    ("esquerda", "direcional para a ESQUERDA"),
    ("direita", "direcional para a DIREITA"),
    ("girar_esquerda", "analogico DIREITO para a ESQUERDA"),
    ("girar_direita", "analogico DIREITO para a DIREITA"),
    ("start", "botao START (inicia a patrulha)"),
    ("danca", "botao que vai fazer DANCAR (ex.: A)"),
    ("sair", "botao que vai SAIR (ex.: SELECT)"),
    ("soco", "botao do SOCO para o lado (Y)"),
    ("jab", "botao do JAB para a frente (B)"),
    ("chute", "botao do CHUTE (X)"),
)


def listar_dispositivos():
    caminhos = list_devices()
    if not caminhos:
        print("    Nenhum dispositivo visivel. Rodou com sudo?")
    for caminho in caminhos:
        dispositivo = InputDevice(caminho)
        print("    {}  {}".format(caminho, dispositivo.name))
        dispositivo.close()


def _nome_codigo(tipo, codigo):
    tabela = ecodes.bytype.get(tipo, {})
    nome = tabela.get(codigo, "?")
    return nome[0] if isinstance(nome, (list, tuple)) else nome


def monitorar(dispositivo):
    print("\nAperte os botoes um a um. A coluna 'comando' mostra o que o")
    print("programa entende. Ctrl+C encerra.\n")
    reconhecidos = set()
    try:
        for evento in dispositivo.read_loop():
            if evento.type not in (ecodes.EV_KEY, ecodes.EV_ABS):
                continue
            comando = controle.traduzir_evento(evento)
            print("tipo {}  codigo {:>3} ({})  valor {:>6}   comando: {}".format(
                evento.type, evento.code, _nome_codigo(evento.type, evento.code),
                evento.value, comando or "-"))
            if comando:
                reconhecidos.add(comando)
    except KeyboardInterrupt:
        pass
    faltam = [c for c in controle.COMANDOS if c not in reconhecidos]
    print("\n[+] Reconhecidos: {}".format(sorted(reconhecidos) or "nenhum"))
    if faltam:
        print("[!] Nao testados ou nao reconhecidos: {}".format(faltam))
        print("    Se apertou e nao apareceu: sudo python3 teste_controle.py calibrar")
    else:
        print("[+] Todos os comandos funcionam.")


def _esperar_acionamento(dispositivo, usados):
    for evento in dispositivo.read_loop():
        acionamento = controle.detectar_acionamento(evento)
        if acionamento is None:
            continue
        if acionamento in usados:
            print("    ja usado para '{}'; aperte outro.".format(usados[acionamento]))
            continue
        return acionamento


def calibrar(dispositivo):
    print("\nAperte e SOLTE exatamente o que for pedido. Ctrl+C cancela.\n")
    comandos = {}
    usados = {}
    try:
        for comando, descricao in PEDIDOS:
            controle.descartar_pendentes(dispositivo)
            print("Aperte: {}".format(descricao))
            acionamento = _esperar_acionamento(dispositivo, usados)
            comandos[comando] = acionamento
            usados[acionamento] = comando
            print("    ok: tipo {} codigo {} sentido {}".format(*acionamento))
    except KeyboardInterrupt:
        print("\n[!] Calibracao cancelada. Nada foi gravado.")
        return
    controle.salvar_mapa(comandos, dispositivo.name)
    print("\n[+] Gravado em {}".format(controle.ARQUIVO_MAPA))
    print("    Confira com: sudo python3 teste_controle.py")


def main():
    opcao = sys.argv[1] if len(sys.argv) > 1 else "testar"
    if opcao not in ("testar", "calibrar"):
        print("Uso: sudo python3 teste_controle.py [calibrar]")
        return
    try:
        dispositivo = controle.abrir()
    except controle.ControleNaoEncontrado as erro:
        print("[-] {}".format(erro))
        print("    Dispositivos de entrada encontrados:")
        listar_dispositivos()
        return
    try:
        if opcao == "calibrar":
            calibrar(dispositivo)
        else:
            monitorar(dispositivo)
    finally:
        controle.fechar(dispositivo)


if __name__ == "__main__":
    main()
