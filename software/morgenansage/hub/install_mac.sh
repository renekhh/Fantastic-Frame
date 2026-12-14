#!/bin/bash
# Morgen-Ansage auf dem Mac einrichten.
#   bash install_mac.sh         -> nur vorbereiten (SoX, Python, Kalender-Test), startet NICHTS
#   bash install_mac.sh start   -> Dienst mit Autostart einschalten (erst wenn der ESP32 fertig ist)
#   bash install_mac.sh aus     -> Dienst und Autostart ausschalten
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
NAME="de.fanbox.morgenansage"
PLIST="$HOME/Library/LaunchAgents/$NAME.plist"

if [ "${1:-}" = "aus" ]; then
  launchctl bootout "gui/$(id -u)/$NAME" 2>/dev/null || true
  rm -f "$PLIST"
  echo "Morgen-Ansage: Autostart aus."
  exit 0
fi

if ! command -v brew >/dev/null; then
  echo "Homebrew fehlt. Erst installieren (siehe README), dann nochmal starten."
  exit 1
fi

echo "==> 1/4 SoX (Audio-Werkzeug) ..."
brew list sox >/dev/null 2>&1 || brew install sox

echo "==> 2/4 Python-Umgebung mit Kalender-Zugriff ..."
PY="$(brew --prefix)/bin/python3"
[ -x "$PY" ] || { brew install python; }
"$PY" -m venv "$DIR/.venv"
"$DIR/.venv/bin/pip" install -q --upgrade pip pyobjc-framework-EventKit

echo "==> 3/4 Test: Texte bauen. Fragt macOS nach dem Kalender -> 'Erlauben' klicken."
"$DIR/.venv/bin/python" "$DIR/morgenansage.py" --text

if [ "${1:-}" != "start" ]; then
  echo
  echo "Vorbereitet. Es laeuft noch KEIN Dienst."
  echo "Probehoeren:  $DIR/.venv/bin/python $DIR/morgenansage.py --test vader"
  echo "Wenn der ESP32 fertig ist:  bash $DIR/install_mac.sh start"
  exit 0
fi

echo "==> 4/4 Dienst mit Autostart einschalten ..."
mkdir -p "$HOME/Library/LaunchAgents" "$HOME/Library/Logs"
cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$NAME</string>
  <key>ProgramArguments</key><array>
    <string>$DIR/.venv/bin/python</string><string>-u</string><string>$DIR/morgenansage.py</string>
  </array>
  <key>EnvironmentVariables</key><dict>
    <key>PATH</key><string>$(brew --prefix)/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
  </dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>$HOME/Library/Logs/morgenansage.log</string>
  <key>StandardErrorPath</key><string>$HOME/Library/Logs/morgenansage.log</string>
</dict></plist>
PL
launchctl bootout "gui/$(id -u)/$NAME" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
sleep 3
echo
echo "Fertig. Test im Browser:  http://localhost:8765/neu"
echo "Log ansehen:              tail -f ~/Library/Logs/morgenansage.log"
