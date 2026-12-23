#!/usr/bin/env bash
# Fanbox einrichten: Pakete, Schnittstellen, Autostart.
#   bash install.sh        -> alles einrichten und starten
#   bash install.sh aus    -> Autostart ausschalten
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
if [ "${1:-}" = "aus" ]; then sudo systemctl disable --now fanbox; echo "Fanbox-Autostart aus."; exit 0; fi

echo "==> 1/4 Pakete (einige Minuten) ..."
sudo apt-get update -qq
sudo apt-get install -y -qq python3-picamera2 --no-install-recommends
sudo apt-get install -y -qq python3-spidev python3-gpiozero python3-lgpio python3-serial rpicam-apps-lite ffmpeg
sudo usermod -aG gpio,spi,video,dialout "$USER" || true
# serial line to the radar (Pin 8/10): interface on, login console off
sudo raspi-config nonint do_serial_cons 1
sudo raspi-config nonint do_serial_hw 0

echo "==> 2/4 LED-Ring (SPI) ..."
bash "$DIR/../kaminfeuer/install.sh" >/dev/null

echo "==> 3/4 Alte Einzelprogramme stoppen (Kaminfeuer, Zeitraffer, Livestream) ..."
for s in kaminfeuer zeitraffer livestream; do sudo systemctl disable --now "$s" 2>/dev/null || true; done

echo "==> 4/4 Autostart einrichten ..."
sudo tee /etc/systemd/system/fanbox.service >/dev/null <<UNIT
[Unit]
Description=Fanbox (Kamera, Radar, LED-Ring, Web-App)
After=network-online.target
Wants=network-online.target

[Service]
User=$USER
WorkingDirectory=$HOME
ExecStart=/usr/bin/python3 -u $DIR/app.py
Restart=always
RestartSec=3
# darf Port 80 benutzen (Adresse ohne :Nummer)
AmbientCapabilities=CAP_NET_BIND_SERVICE

[Install]
WantedBy=multi-user.target
UNIT
# WLAN-Stromsparen aus: sonst schläft das WLAN des Pi kurz ein und der Livestream reißt ab
if [ -d /etc/NetworkManager/conf.d ]; then
  printf '[connection]\nwifi.powersave = 2\n' | sudo tee /etc/NetworkManager/conf.d/fanbox-wlan.conf >/dev/null
  sudo systemctl reload NetworkManager 2>/dev/null || true
fi
sudo iw dev wlan0 set power_save off 2>/dev/null || true
# Herunterfahren-Knopf der Web-App: genau dieser eine Befehl ohne Passwort
echo "$USER ALL=(root) NOPASSWD: /usr/sbin/shutdown" | sudo tee /etc/sudoers.d/fanbox-shutdown >/dev/null
sudo chmod 440 /etc/sudoers.d/fanbox-shutdown
sudo visudo -cf /etc/sudoers.d/fanbox-shutdown >/dev/null || sudo rm -f /etc/sudoers.d/fanbox-shutdown
sudo systemctl daemon-reload
sudo systemctl enable fanbox
sudo systemctl restart fanbox
sleep 4
echo
echo "FERTIG. Die Fanbox laeuft jetzt immer automatisch."
echo "  Web-App:    http://$(hostname).local    (oder http://$(hostname -I | awk '{print $1}'))"
echo "  Protokoll:  journalctl -u fanbox -f"
echo "Falls SPI gerade erst eingeschaltet wurde: einmal  sudo reboot"
