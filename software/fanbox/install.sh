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
# --- Absturz-Schutz -----------------------------------------------------------
# 1) Protokoll bleibt nach einem Neustart erhalten (sonst sieht man nach einem Absturz nichts)
sudo mkdir -p /var/log/journal
sudo systemctl restart systemd-journald
# 2) Hardware-Watchdog: haengt der Pi komplett, startet er nach ca. 15 s von selbst neu
if [ -e /dev/watchdog ]; then
  sudo mkdir -p /etc/systemd/system.conf.d
  printf '[Manager]\nRuntimeWatchdogSec=15s\nRebootWatchdogSec=2min\n' | sudo tee /etc/systemd/system.conf.d/fanbox-watchdog.conf >/dev/null
  sudo systemctl daemon-reexec
fi
# 3) WLAN-Waechter: jede Minute den Router anpingen. 3 min weg -> WLAN aus/an,
#    10 min weg -> Neustart (hoechstens einmal pro Stunde)
sudo tee /usr/local/sbin/fanbox-wlan-check >/dev/null <<'CHECK'
#!/bin/sh
F=/run/fanbox-wlan-fehler
GW=$(ip route | awk '/^default/{print $3; exit}')
if [ -n "$GW" ] && ping -c 2 -W 3 "$GW" >/dev/null 2>&1; then rm -f "$F"; exit 0; fi
N=$(( $(cat "$F" 2>/dev/null || echo 0) + 1 )); echo "$N" > "$F"
logger -t fanbox-wlan "Router nicht erreichbar (seit $N min)"
if [ "$N" -eq 3 ]; then logger -t fanbox-wlan "WLAN aus/an"; nmcli radio wifi off; sleep 5; nmcli radio wifi on; fi
if [ "$N" -ge 10 ]; then
  L=/var/lib/fanbox-wlan-neustart
  if [ ! -e "$L" ] || [ $(( $(date +%s) - $(stat -c %Y "$L") )) -gt 3600 ]; then
    touch "$L"; logger -t fanbox-wlan "Neustart wegen WLAN"; systemctl reboot
  fi
fi
CHECK
sudo chmod 755 /usr/local/sbin/fanbox-wlan-check
printf '[Unit]\nDescription=Fanbox WLAN-Waechter\n[Service]\nType=oneshot\nExecStart=/usr/local/sbin/fanbox-wlan-check\n' \
  | sudo tee /etc/systemd/system/fanbox-wlan.service >/dev/null
printf '[Unit]\nDescription=Fanbox WLAN-Waechter jede Minute\n[Timer]\nOnBootSec=2min\nOnUnitActiveSec=1min\n[Install]\nWantedBy=timers.target\n' \
  | sudo tee /etc/systemd/system/fanbox-wlan.timer >/dev/null
sudo systemctl daemon-reload
sudo systemctl enable --now fanbox-wlan.timer
sudo systemctl enable fanbox
sudo systemctl restart fanbox
sleep 4
echo
echo "FERTIG. Die Fanbox laeuft jetzt immer automatisch."
echo "  Web-App:    http://$(hostname).local    (oder http://$(hostname -I | awk '{print $1}'))"
echo "  Protokoll:  journalctl -u fanbox -f"
echo "Falls SPI gerade erst eingeschaltet wurde: einmal  sudo reboot"
