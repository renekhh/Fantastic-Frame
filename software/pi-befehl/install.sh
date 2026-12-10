#!/usr/bin/env bash
# Richtet den Befehl "pi" ein (einmalig).
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
chmod +x "$DIR/pi"
sudo ln -sf "$DIR/pi" /usr/local/bin/pi
echo "Fertig. Ab jetzt einfach eingeben:  pi update   (oder nur 'pi' fuer alle Befehle)"
