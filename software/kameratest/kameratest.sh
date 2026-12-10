#!/usr/bin/env bash
# Kameratest fuer den Raspberry Pi (Camera Module 3 Wide).
# Aufruf:  bash fantastic-frame/software/kameratest/kameratest.sh
set -u
OUT="$HOME/kameratest"
mkdir -p "$OUT"

ok()   { echo -e "  \e[32mOK\e[0m  $*"; }
fail() { echo -e "  \e[31mFEHLER\e[0m  $*"; }

echo "== 1/4  Kamera-Programme vorhanden? =="
if command -v rpicam-still >/dev/null; then P=rpicam
elif command -v libcamera-still >/dev/null; then P=libcamera
else
  echo "  Installiere Kamera-Programme (einmalig, ca. 1 Minute) ..."
  sudo apt-get update -qq && sudo apt-get install -y -qq rpicam-apps-lite
  P=rpicam
fi
ok "$P-Programme gefunden"

echo "== 2/4  Wird die Kamera erkannt? =="
LIST="$($P-hello --list-cameras 2>&1)"
echo "$LIST" | sed 's/^/     /' | head -n 8
if echo "$LIST" | grep -qi "imx708"; then
  ok "Camera Module 3 (IMX708) erkannt"
  echo "$LIST" | grep -qi "wide" && ok "Weitwinkel-Version (Wide)"
else
  fail "Keine Kamera erkannt."
  echo "     -> Pi ausschalten (sudo shutdown now), Flachbandkabel an BEIDEN Enden pruefen:"
  echo "        gerade eingesteckt? Riegel zu? Kontakte zur Platine? Dann neu starten und nochmal testen."
  exit 1
fi

echo "== 3/4  Testfoto aufnehmen (ca. 5 Sekunden) =="
F="$OUT/foto_$(date +%Y%m%d_%H%M%S).jpg"
if $P-still -n -t 3000 --autofocus-on-capture --width 2304 --height 1296 -o "$F" >/dev/null 2>"$OUT/fehler.log" \
   || $P-still -n -t 3000 --width 2304 --height 1296 -o "$F" >/dev/null 2>"$OUT/fehler.log"; then
  ok "Foto gespeichert: $F ($(du -h "$F" | cut -f1))"
else
  fail "Foto fehlgeschlagen. Letzte Meldungen:"
  tail -n 5 "$OUT/fehler.log" | sed 's/^/     /'
  exit 1
fi

echo "== 4/4  Foto im Browser ansehen =="
IP="$(hostname -I | awk '{print $1}')"
echo "  Oeffne am PC/Handy im Browser:"
echo -e "     \e[1mhttp://$(hostname).local:8000\e[0m   (oder http://$IP:8000)"
echo "  und klicke auf die Foto-Datei."
echo "  Beenden mit Strg+C."
cd "$OUT" && python3 -m http.server 8000 >/dev/null 2>&1
