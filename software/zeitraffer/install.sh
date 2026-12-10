#!/usr/bin/env bash
# Zeitraffer automatisch beim Einschalten starten.
# Aufruf:  bash install.sh 5        (alle 5 Minuten; weitere Optionen anhaengen, z. B. --tage 3)
#          bash install.sh aus      (Autostart wieder ausschalten)
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
if [ "${1:-}" = "aus" ]; then
  sudo systemctl disable --now zeitraffer && echo "Zeitraffer-Autostart ausgeschaltet."; exit 0
fi
MIN="${1:-5}"; EXTRA="${*:2}"
if systemctl is-active --quiet kaminfeuer; then
  echo "Hinweis: Kaminfeuer-Autostart wird gestoppt (LED-Ring kann nur ein Programm nutzen)."
  sudo systemctl disable --now kaminfeuer
fi
sudo tee /etc/systemd/system/zeitraffer.service >/dev/null <<UNIT
[Unit]
Description=Fanbox Zeitraffer
After=network-online.target

[Service]
User=$USER
ExecStart=/usr/bin/python3 $DIR/zeitraffer.py --minuten $MIN $EXTRA
Restart=on-failure

[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now zeitraffer
echo "Zeitraffer laeuft jetzt automatisch (alle $MIN Minuten)."
echo "Ansehen: http://fanbox.local:8000   ·   Ausschalten: bash $DIR/install.sh aus"
