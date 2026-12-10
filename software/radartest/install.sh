#!/usr/bin/env bash
# Serielle Schnittstelle fuer das Radar einschalten (nur fuer --entfernung noetig).
set -euo pipefail
echo "==> Pakete installieren ..."
sudo apt-get update -qq
sudo apt-get install -y -qq python3-serial python3-gpiozero
echo "==> Serielle Schnittstelle an, Konsole darauf aus ..."
sudo raspi-config nonint do_serial_cons 1   # keine Login-Konsole auf den Pins 8/10
sudo raspi-config nonint do_serial_hw 0     # Schnittstelle einschalten
sudo usermod -aG dialout,gpio "$USER" || true
echo "FERTIG. Bitte neu starten:  sudo reboot"
