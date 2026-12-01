# yanshee-patrulha

Patrulha autônoma para o robô humanoide **UBTECH Yanshee** (Raspberry Pi 3B, Python 3.5).

1. **Gravação (teach-in):** o usuário guia o robô com um controle USB (8BitDo ou genérico): frente, esquerda, direita. Cada passo é executado e gravado. START encerra.
2. **Patrulha:** do fim do trajeto, o robô vira 180° e volta ao início; lá vira de novo e refaz a gravação, repetindo. Sem o giro liberado, vai e volta sem virar (de ré).
3. **Detecção:** a cada passo, o robô para e escuta um sensor de som e um PIR. O que os sensores captam enquanto ele anda é descartado, para que o barulho dos servos não dispare alarme.
4. **Reação:** ao detectar som alto ou movimento, pisca o LED vermelho, dança uma coreografia própria com música e encerra.

**O braço direito nunca se mexe** (os fios dos sensores passam por ele).

## Teste rápido do controle

Um arquivo só, sem instalação do projeto nem calibração: **segure** o direcional para o robô andar e solte para parar. Esquerda e direita são passos laterais. Com `girar` no fim do comando, o analógico direito gira usando uma cópia do giro do robô sem os comandos do braço direito (ainda em teste). **Desconecte antes os fios dos sensores.**

```bash
git clone https://github.com/GabrielBiasolli/yanshee-patrulha.git
cd yanshee-patrulha
sudo python3 teste_controle_simples.py
```

Se aparecer `evdev nao instalado`: `sudo apt-get install python3-evdev`.

## Controle 8BitDo

A cada vez que o robô ligar: `sh controle_8bitdo.sh`. Com o braço esquerdo, **Y** dá um soco para o lado e **B** um jab para a frente. **X** chuta. No `teste_controle_simples.py`, segurando: **LT/RT** ombro, **LB/RB** cotovelo e **L3/R3** rotação do ombro, só do braço esquerdo (programe L4 = L3 e R4 = R3 no controle). **A** agacha e, apertado de novo, levanta.

## Placa de expansão

Com a [Yanshee Expansion Board Rev. 1.0](https://github.com/brunonunesbr/yanshee_expansion_board), a patrulha usa o LED RGB (verde patrulhando, vermelho piscando no alerta) e o display OLED (o que foi detectado). Teste só a placa com `sudo python3 placa.py`. Sem a placa, use `PLACA_EXPANSAO = False`.

## Rodar sem editar nada no robô

```bash
git pull
sh controle_8bitdo.sh
sudo python3 main.py            # controle USB
sudo python3 main.py web        # celular, com botões que simulam os sensores
```

## Detecção, parada e calibração

```bash
sudo python3 testar_deteccao.py   # o que a camera e os sensores veem (nao mexe o robo)
sudo python3 calibrar_giro.py     # uma vez: ajusta o giro de 90 graus
sudo python3 main.py
```

- **Detecta:** **cartão vermelho** mostrado à câmera (e som/PIR, se ligados). Só nas pausas, quando o display mostra `OLHANDO`.
- **Para a patrulha:** KEY1/KEY2 da placa, START/SELECT do controle ou Ctrl+C.

## Documentação

- [COMO_TESTAR.md](COMO_TESTAR.md): guia de trabalho no robô, do setup aos testes finais. **Comece por aqui.**
- [MODOS_DE_TESTE.md](MODOS_DE_TESTE.md): teste e calibração do controle, modo livre e dança.

## Hardware

| Sensor | GPIO (BCM) | Pino físico |
|---|---|---|
| Som KY-037/KY-038 (DO) | 17 | 11 |
| PIR HC-SR501 (OUT) | 27 | 13 |

> O GPIO aceita no máximo **3.3 V**. Alimente o KY-037 em 3.3 V; em 5 V a saída DO pode queimar o pino.

## Estrutura

| Arquivo | Responsabilidade |
|---|---|
| `config.py` | Todas as constantes configuráveis |
| `robo.py` | YanAPI: caminhada, giro, servos, LED e música |
| `seguranca.py` | Vigia do braço direito e parada de emergência |
| `diagnostico.py` | Mede quais movimentos mexem o braço direito |
| `coreografia.py` | Dança com música e soco |
| `placa.py` | LED RGB e display OLED da placa de expansão |
| `giro.py` | Cópia temporária do giro sem o braço direito |
| `sensores.py` | RPi.GPIO: som e PIR |
| `controle.py` | evdev: controle USB e mapeamento |
| `teste_controle.py` | Testa e calibra o controle |
| `livre.py` | Modo livre: andar e dançar |
| `web.py` | Controle pelo celular (página com botões) |
| `teclado.py` | Substituto do controle pelo terminal |
| `estado.py` | Estado da missão exibido na página |
| `patrulha.py` | As fases: gravar, patrulhar, reagir |
| `main.py` | Ponto de entrada |

## Como rodar

No terminal do robô (SSH):

```bash
git clone https://github.com/GabrielBiasolli/yanshee-patrulha.git
cd yanshee-patrulha
sh instalar.sh                              # uma vez: instala evdev e evtest
sudo python3 teste_controle.py calibrar     # uma vez por controle
sudo python3 diagnostico.py                 # fios dos sensores DESCONECTADOS
sudo python3 main.py
```

Rode sempre de dentro da pasta do projeto. O `YanAPI` e o `RPi.GPIO` já vêm no Yanshee. A patrulha só roda depois que o resultado do diagnóstico estiver em `MOVIMENTOS_LIBERADOS`.

O programa procura sozinho o controle USB conectado. Se não encontrar o controle, ou se o `evdev` não estiver instalado, ele avisa e usa o **modo web**: o terminal mostra um endereço para abrir no celular.

### Modos de entrada

Escolha em `MODO_ENTRADA`, no `config.py`:

- `"controle"` (padrão): controle USB via `evdev`.
- `"web"` (para testes): o robô serve uma página em `http://<IP_DO_ROBO>:8000`. Pelo celular, na mesma rede Wi-Fi, você tem as setas, o START, botões para simular o som e o movimento, e um **PARAR PATRULHA**, que encerra sem dançar.
- `"teclado"`: grave o trajeto digitando `w` (frente), `a` (esquerda), `d` (direita) e `p` (START) no terminal via SSH.
- `"fixo"`: pula a gravação e patrulha direto o `TRAJETO_FIXO`.

Nesses modos o `evdev` não é necessário.

## Calibração

- Controle: `sudo python3 teste_controle.py calibrar`. `DEVICE_PATH = None` detecta o controle sozinho.
- Movimentos: `sudo python3 diagnostico.py`, depois `MOVIMENTOS_LIBERADOS`.
- Caminhada, giro e dança: veja as fases 3 e 4 do [guia](COMO_TESTAR.md).
