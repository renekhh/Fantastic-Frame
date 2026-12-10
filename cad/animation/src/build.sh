#!/bin/bash
# Baut cad/animation/montage.html (eine Datei, läuft offline im Browser).
# Braucht: node + npm (three, esbuild) und cad/animation/teile.json
# (erzeugt mit: python cad/tools/animation_export.py <brep-ordner> cad/animation/teile.json)
set -e
cd "$(dirname "$0")"
[ -d node_modules ] || npm install --no-save three@0.170.0 esbuild@0.24.0
npx esbuild montage.js --bundle --minify --format=iife --outfile=/tmp/montage.bundle.js
python3 - <<'PY'
from pathlib import Path
t = Path("template.html").read_text()
t = t.replace("__DATA__", Path("../teile.json").read_text()).replace("__JS__", Path("/tmp/montage.bundle.js").read_text().replace("</script", "<\\/script"))
Path("../montage.html").write_text(t)
print("montage.html", len(t) // 1024, "kB")
PY
