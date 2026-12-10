# Montage-Animation (3D, im Browser)

**`montage.html`** im Browser öffnen (Doppelklick, läuft offline, auch auf dem iPhone).
Zeigt Schritt für Schritt, wie Sockel, Kopf, Kamera, Radar, LED-Ring, Pi-Platte, Pi und Kabel
auf die Rückwand kommen. Mit Finger oder Maus drehen und zoomen.

Die Rückwand und der Rahmen kommen aus der Original-STEP, die orangen Teile direkt aus
`cad/halterungen/src/fanbox_teile.py`. Kamera, Radar, Ring, Pi und Kabel sind vereinfacht dargestellt.

Neu bauen (nach Änderungen an den Teilen):
```bash
python cad/tools/load.py cad/<step-datei>.step /tmp/breps      # STEP aus dem Zip zerlegen
python cad/tools/animation_export.py /tmp/breps cad/animation/teile.json
bash cad/animation/src/build.sh
```
