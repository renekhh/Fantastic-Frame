#!/usr/bin/env bash
# Einrichtung fuer das Kaminfeuer auf dem Raspberry Pi.
# Aufruf:  bash install.sh            (SPI einschalten + Pakete)
#          bash install.sh autostart kamin --tempo 0.3   (Feuer startet automatisch beim Einschalten)
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
CFG=/boot/firmware/config.txt
[ -f "$CFG" ] || CFG=/boot/config.txt
REBOOT=0

echo "==> Pakete installieren (python3-spidev) ..."
sudo apt-get update -qq
sudo apt-get install -y -qq python3-spidev

echo "==> SPI einschalten ..."
if ! grep -qE '^dtparam=spi=on' "$CFG"; then
  sudo raspi-config nonint do_spi 0
  REBOOT=1
fi

echo "==> Feste Taktfrequenz fuer exaktes LED-Timing (core_freq=250) ..."
if ! grep -qE '^core_freq=250' "$CFG"; then
  echo "core_freq=250" | sudo tee -a "$CFG" >/dev/null
  REBOOT=1
fi

sudo usermod -aG spi,gpio "$USER" || true

if [ "${1:-}" = "autostart" ]; then
  MODE="${2:-kamin}"
  EXTRA="${*:3}"   # optional further options, e.g. --tempo 0.3 --helligkeit 0.4
  echo "==> Autostart einrichten (Modus: $MODE) ..."
  sudo tee /etc/systemd/system/kaminfeuer.service >/dev/null <<EOF
[Unit]
Description=Kaminfeuer LED-Ring
After=multi-user.target

[Service]
User=$USER
ExecStart=/usr/bin/python3 $DIR/kaminfeuer.py --modus $MODE $EXTRA
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF
  sudo systemctl daemon-reload
  sudo systemctl enable kaminfeuer.service
  sudo systemctl restart kaminfeuer.service
  echo "    Autostart aktiv. Ausschalten mit: sudo systemctl disable --now kaminfeuer"
fi

echo
if [ "$REBOOT" = "1" ]; then
  echo "FERTIG. Bitte jetzt einmal neu starten:  sudo reboot"
  echo "Danach testen mit:  python3 $DIR/kaminfeuer.py --test"
else
  echo "FERTIG. Testen mit:  python3 $DIR/kaminfeuer.py --test"
fi
