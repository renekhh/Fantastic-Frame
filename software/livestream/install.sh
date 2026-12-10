#!/usr/bin/env bash
# Livestream einrichten.
#   bash install.sh             -> Picamera2 installieren
#   bash install.sh autostart   -> Stream startet automatisch beim Einschalten
#   bash install.sh aus         -> Autostart wieder ausschalten
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
if [ "${1:-}" = "aus" ]; then sudo systemctl disable --now livestream; echo "Autostart aus."; exit 0; fi
echo "==> Picamera2 installieren (einmalig, einige Minuten) ..."
sudo apt-get update -qq
sudo apt-get install -y -qq python3-picamera2 --no-install-recommends
if [ "${1:-}" = "autostart" ]; then
  sudo tee /etc/systemd/system/livestream.service >/dev/null <<UNIT
[Unit]
Description=Fanbox Livestream
After=network-online.target

[Service]
User=$USER
ExecStart=/usr/bin/python3 $DIR/livestream.py ${*:2}
Restart=on-failure

[Install]
WantedBy=multi-user.target
UNIT
  sudo systemctl daemon-reload
  sudo systemctl enable --now livestream
  echo "Livestream laeuft automatisch: http://fanbox.local:8080"
fi
echo "FERTIG. Starten mit: python3 $DIR/livestream.py"
