# -*- coding: utf-8 -*-
"""As quatro fases da missao: gravar, patrulhar, detectar e reagir."""

import coreografia
import estado
import placa
import robo
import sensores


def gravar_trajeto(entrada, dispositivo):
    """Fase 1: teach-in. Cada comando executa o passo e entra no trajeto.

    `entrada` e o modulo de onde vem os comandos (controle ou teclado).
    """
    print("\n=== FASE 1: GRAVACAO DO TRAJETO ===")
    print("Comandos: frente | esquerda | direita | girar_esquerda | girar_direita")
    print("START encerra a gravacao e inicia a patrulha\n")

    trajeto = []
    estado.atualizar(fase="Gravacao", mensagem="Guie o robo; START encerra",
                     trajeto=[])
    while True:
        entrada.descartar_pendentes(dispositivo)
        comando = entrada.esperar_comando(dispositivo)

        if comando == "start":
            if trajeto:
                break
            print("[!] Grave pelo menos um passo antes de apertar START.")
            estado.atualizar(mensagem="Grave pelo menos um passo antes do START")
            continue

        # "tras", "danca" e "sair" so valem no modo livre.
        if comando.startswith("girar_") and not robo.giro_liberado():
            print("[!] Giro nao liberado: rode o diagnostico.py.")
            continue
        if comando not in ("frente", "esquerda", "direita",
                           "girar_esquerda", "girar_direita"):
            print("[!] '{}' nao e usado na gravacao.".format(comando))
            continue

        estado.atualizar(mensagem="Executando: {}".format(comando))
        robo.executar_passo(comando)
        trajeto.append(comando)
        print("[+] Passo {} gravado. Trajeto: {}".format(len(trajeto), trajeto))
        estado.atualizar(mensagem="Passo {} gravado".format(len(trajeto)),
                         trajeto=list(trajeto))

    print("[+] Gravacao encerrada com {} passos.".format(len(trajeto)))
    return trajeto


def inverter_trajeto(trajeto, com_giro):
    """Caminho de volta, sempre na ordem invertida. Os giros trocam de lado.

    com_giro=True: o robo girou 180 graus, entao continua andando de frente.
    O passo lateral fica IGUAL: virado ao contrario, a esquerda do robo ja
    aponta para o lado oposto do da ida.
    com_giro=False: o robo nao virou, entao desfaz cada passo: frente vira
    tras e o passo lateral vai para o outro lado.
    """
    troca = {"girar_esquerda": "girar_direita",
             "girar_direita": "girar_esquerda"}
    if not com_giro:
        troca.update({"frente": "tras", "tras": "frente",
                      "esquerda": "direita", "direita": "esquerda"})
    return [troca.get(acao, acao) for acao in reversed(trajeto)]


def _passo(acao, percurso, sentido):
    """Executa uma acao e observa. Devolve o sensor que disparou, ou None."""
    estado.atualizar(fase="Patrulha", trajeto=list(sentido),
                     mensagem="Percurso {}: {}".format(percurso, acao))
    placa.normal("PATRULHA")
    robo.executar_passo(acao)
    placa.normal("OLHANDO")
    estado.atualizar(mensagem="Percurso {}: observando".format(percurso))
    print("    observando...")
    return sensores.escutar_anormalidade()


def patrulhar(trajeto):
    """Fases 2 e 3: vai e volta pelo trajeto, observando a cada passo, ate algum
    detector disparar. Retorna "cartao", "som", "movimento" ou "parada".

    A gravacao termina no FIM do trajeto. Entao cada percurso comeca virando
    180 graus e faz o inverso do percurso anterior: o primeiro volta ao ponto
    de partida, o segundo refaz a gravacao, e assim por diante.
    """
    print("\n=== FASE 2: PATRULHA ===")
    sensores.limpar_disparo_manual()   # ignora botoes apertados antes da patrulha
    com_giro = robo.giro_liberado()
    if not com_giro:
        print("[*] Giro nao liberado: o robo vai e volta sem virar.")
    sentido = list(trajeto)
    percurso = 0
    while True:
        percurso += 1
        sentido = inverter_trajeto(sentido, com_giro)
        print("\n[*] Percurso {} ({}): {}".format(
            percurso, "volta" if percurso % 2 else "ida", sentido))
        acoes = (["giro_180"] if com_giro else []) + sentido
        for acao in acoes:
            sensor = _passo(acao, percurso, sentido)
            if sensor:
                return sensor


def reagir_anormalidade(sensor, musica):
    """Fase 4: alerta e danca propria com musica (sem o braco direito)."""
    print("\n=== FASE 4: ANORMALIDADE DETECTADA ({}) ===".format(sensor.upper()))
    estado.atualizar(fase="Alerta", mensagem="Detectado: {}. Dancando.".format(sensor))
    robo.led_alerta()
    placa.alerta(sensor)
    print("[*] Dancando com a musica '{}'...".format(musica))
    coreografia.dancar(musica)
    robo.postura_padrao()
    robo.led_normal()
