#!/bin/sh
# Instala as dependencias do controle USB no Yanshee. Rodar uma vez:
#   ./instalar.sh
# YanAPI e RPi.GPIO ja vem instalados no robo. Sem o evdev, o programa
# ainda roda: ele usa o modo web (celular) no lugar do controle.

echo "[*] Instalando evdev e evtest..."
if ! sudo apt-get install -y python3-evdev evtest; then
    echo "[!] apt falhou; tentando pelo pip (versao que aceita Python 3.5)"
    # Sem fixar a versao, o pip pode baixar um evdev que nao roda no 3.5.
    # O pip compila o pacote: precisa de gcc e python3-dev no robo.
    sudo pip3 install "evdev==1.3.0"
fi

echo "[*] Biblioteca I2C do display da placa de expansao..."
python3 -c "import smbus2" 2>/dev/null || python3 -c "import smbus" 2>/dev/null \
    || sudo pip3 install "smbus2==0.6.1"

echo "[*] Conferindo..."
python3 -c "import smbus2" 2>/dev/null || python3 -c "import smbus" 2>/dev/null \
    && echo "[+] I2C OK" || echo "[-] sem smbus: o display nao vai funcionar"
python3 -c "import evdev; print('[+] evdev OK')" || echo "[-] evdev NAO instalado"
python3 -c "import YanAPI; print('[+] YanAPI OK')" || echo "[-] YanAPI NAO encontrado"
python3 -c "import RPi.GPIO; print('[+] RPi.GPIO OK')" || echo "[-] RPi.GPIO NAO encontrado"
