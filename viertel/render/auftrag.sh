#!/bin/sh
# Entwurf → fertiges Mailbild. Aufruf: render/auftrag.sh entwurf.json bild.jpg [Breite] [Samples]
set -e; hier=$(dirname "$0"); tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
NODE_PATH=${NODE_PATH:-$(npm root -g)} node "$hier/karte.js" "$1" "$tmp"
python3 -W ignore "$hier/rahmen.py" "$tmp" "$2" ${3:-1200} ${4:-32} | grep FERTIG
