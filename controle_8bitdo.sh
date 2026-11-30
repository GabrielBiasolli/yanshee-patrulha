#!/bin/sh
# Faz o robo reconhecer o 8BitDo (receptor 2dc8:310a). Vale ate reiniciar.
#   sh controle_8bitdo.sh
# Se o lsusb mostrar 2dc8:301c, o receptor esta sem controle: ligue o controle.

sudo modprobe joydev
sudo modprobe xpad
echo 2dc8 310a | sudo tee /sys/bus/usb/drivers/xpad/new_id
lsusb | grep -i 2dc8 || echo "[-] 8BitDo nao encontrado no USB"
