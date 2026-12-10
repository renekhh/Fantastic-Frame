"""PDF: Passprobe mit dem Testteil (v2) - for Andreas. python cad/tools/testteil_anleitung.py OUT.pdf"""
import sys, importlib.util
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln, gp_Pnt, gp_Dir
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopoDS import TopoDS
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.GCPnts import GCPnts_UniformDeflection

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("t", root / "halterungen/src/fanbox_teile.py")
T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
A4 = (8.27, 11.69)
ORANGE, BLUE, GREY = "#e67300", "#1f5fa8", "#555555"


def outline(ax, shape):
    for z, c, lw in ((1.0, "#222", 1.0), (3.5, BLUE, 1.3), (4.6, BLUE, 1.3)):
        sec = BRepAlgoAPI_Section(shape.wrapped, gp_Pln(gp_Pnt(0, 0, z), gp_Dir(0, 0, 1)), False)
        sec.Build()
        ex = TopExp_Explorer(sec.Shape(), TopAbs_EDGE)
        while ex.More():
            u = GCPnts_UniformDeflection(BRepAdaptor_Curve(TopoDS.Edge(ex.Current())), 0.05)
            if u.IsDone():
                p = [u.Value(i) for i in range(1, u.NbPoints() + 1)]
                ax.plot([q.X() for q in p], [q.Y() for q in p], color=c, lw=lw)
            ex.Next()


def text_page(pdf, title, blocks):
    fig = plt.figure(figsize=A4); fig.text(0.08, 0.94, title, fontsize=17, weight="bold")
    y = 0.90
    for kind, txt in blocks:
        if kind == "h":
            y -= 0.012; fig.text(0.08, y, txt, fontsize=12.5, weight="bold", color=ORANGE); y -= 0.03
        elif kind == "p":
            for line in txt.split("\n"):
                fig.text(0.08, y, line, fontsize=10.3); y -= 0.022
            y -= 0.006
        elif kind == "box":
            lines = txt.split("\n")
            h = 0.022 * len(lines) + 0.02
            fig.patches.append(plt.Rectangle((0.07, y - h + 0.016), 0.86, h, transform=fig.transFigure,
                                              fc="#fff3e6", ec=ORANGE, lw=1))
            for line in lines:
                fig.text(0.09, y, line, fontsize=10.3); y -= 0.022
            y -= 0.02
    pdf.savefig(fig); plt.close(fig)


def main(out):
    shape = T.testteil().val()
    with PdfPages(out) as pdf:
        # ---------------------------------------------------------------- page 1
        text_page(pdf, "Fanbox-Kamera · Passprobe mit dem Testteil (v2)", [
            ("p", "Hallo Andreas, das Testteil ist ein kleines Prüfstück (90 × 45 mm). Damit prüfen wir, ob Löcher und\n"
                  "Taschen auf deinem Drucker so genau werden, dass Kamera, Raspberry Pi und Radar später in den\n"
                  "großen Halterungen sitzen. Es wird nichts dauerhaft montiert – nur auflegen, eindrehen, ansehen."),
            ("box", "WICHTIG: Bitte nur das Testteil in VERSION 2 verwenden (unten rechts steht „v2“ eingraviert).\n"
                    "In Version 1 lagen zwei Prüfstellen übereinander – das war ein Konstruktionsfehler von uns.\n"
                    "Falls du v1 schon gedruckt hast: bitte v2 neu drucken (ca. 20 min). Datei: stl/testteil.stl"),
            ("h", "Druck"),
            ("p", "PLA oder PETG · 0,2 mm Schicht · 3 Wände · 20 % Infill · keine Stützen · NICHT skalieren\n"
                  "Flache Seite aufs Druckbett (so wie die Datei liegt)."),
            ("h", "Was du zum Prüfen brauchst"),
            ("p", "• Testteil v2\n"
                  "• Raspberry Pi Camera Module 3 Wide (die kleine Kamera-Platine)\n"
                  "• Raspberry Pi Zero 2 WH\n"
                  "• Radar-Modul HLK-LD2410C (blaue Platine 16 × 22 mm)\n"
                  "• Schrauben: 2× M2 × 6 (Kamera) und 2× M2,5 × 8 (Pi) – Kreuzschlitz PH0/PH1\n"
                  "• aus der alten Fanbox: 1 Lautsprecher-Schraube (M2,6 × 10) und 1 Platinen-Schraube (1,7 × 5)\n"
                  "• die Rückwand der Fanbox (für Prüfung C)"),
            ("h", "Grundregel"),
            ("p", "Nichts mit Gewalt! Schrauben nur „handfest“ eindrehen – sie schneiden sich ihr Gewinde selbst.\n"
                  "Wenn etwas klemmt oder wackelt: nicht nacharbeiten, sondern notieren (Tabelle auf Seite 3).\n"
                  "Wir passen dann die Datei an – das geht schnell."),
        ])
        # ---------------------------------------------------------------- page 2: drawing
        fig = plt.figure(figsize=A4)
        fig.text(0.08, 0.94, "Übersicht: was ist wo?", fontsize=17, weight="bold")
        ax = fig.add_axes([0.05, 0.50, 0.9, 0.35]); outline(ax, shape)
        ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-50, 50); ax.set_ylim(-27, 27)
        notes = [((-28, 3.75), "1  KAMERA\n4 Säulchen, Abstand 21 × 12,5 mm\nLoch 1,8 mm für M2 × 6", (-46, 32)),
                 ((0, 2), "2  PI\n2 Säulen, Abstand 23 mm\nLoch 2,2 mm für M2,5 × 8", (-6, 32)),
                 ((26, -3), "3  RADAR\nTasche 22,5 × 16,5 mm", (30, 32)),
                 ((-38, -16), "A  Lautsprecher-Schraube\n(M2,6) muss durchgleiten", (-50, -34)),
                 ((-30, -16), "B  Platinen-Schraube\n(1,7) muss durchgleiten", (-24, -34)),
                 ((-18, -16), "C  Fenster 7 × 5 mm für den\nStift auf der Rückwand", (6, -34))]
        for (x, y), txt, (tx, ty) in notes:
            ax.annotate(txt, (x, y), xytext=(tx, ty), fontsize=8.6, color=ORANGE, weight="bold",
                        arrowprops=dict(arrowstyle="->", color=ORANGE, lw=1), annotation_clip=False)
        fig.text(0.08, 0.432, "Blau = erhöhte Teile (Säulen, Rand der Radar-Tasche) · Schwarz = Grundplatte, Löcher, Gravur",
                 fontsize=9.5, color=GREY)
        steps = [
            ("1  Kamera", "Kamera mit der Linse nach OBEN auf die 4 Säulchen legen (Flachbandkabel-Seite egal).\n"
                          "Alle 4 Löcher der Kamera liegen genau über den Säulchen? Dann 2 diagonale\n"
                          "M2 × 6-Schrauben eindrehen. ✓ = lässt sich mit leichtem Widerstand eindrehen, Kamera liegt plan."),
            ("2  Raspberry Pi", "Pi auf die 2 großen Säulen legen – die 2 Löcher an EINER kurzen Seite des Pi.\n"
                                "✓ = Löcher liegen genau darüber, M2,5 × 8 lässt sich eindrehen, Pi kippelt nicht."),
            ("3  Radar", "Radar-Platine (Bauteile nach unten oder oben – egal) in die Tasche legen.\n"
                         "✓ = fällt hinein, ohne zu klemmen, und hat höchstens ca. 0,5 mm Spiel."),
            ("A  Lautsprecher-Schraube", "✓ = gleitet ohne Drehen durch das große Loch A."),
            ("B  Platinen-Schraube", "✓ = gleitet ohne Drehen durch das kleine Loch B."),
            ("C  Stift der Rückwand", "In der Fanbox-Rückwand (rechts unten, wo früher die Platine saß) stehen kleine\n"
                                      "Säulen mit einem Stift oben drauf. Fenster C über so einen Stift stecken.\n"
                                      "✓ = Testteil liegt flach auf der Säule auf, der Stift schaut durchs Fenster."),
        ]
        y = 0.40
        for head, txt in steps:
            fig.text(0.08, y, head, fontsize=11, weight="bold", color=BLUE); y -= 0.021
            for line in txt.split("\n"):
                fig.text(0.10, y, line, fontsize=9.3); y -= 0.017
            y -= 0.006
        pdf.savefig(fig); plt.close(fig)
        # ---------------------------------------------------------------- page 3: result table
        fig = plt.figure(figsize=A4)
        fig.text(0.08, 0.94, "Ergebnis (bitte ausfüllen und an René schicken)", fontsize=15, weight="bold")
        rows = ["1  Kamera-Löcher / M2-Schrauben", "2  Pi-Löcher / M2,5-Schrauben", "3  Radar-Tasche",
                "A  Lautsprecher-Schraube", "B  Platinen-Schraube", "C  Stift der Rückwand"]
        tab = fig.add_axes([0.07, 0.48, 0.86, 0.42]); tab.axis("off")
        t = tab.table(cellText=[[r, "", "", "", ""] for r in rows],
                      colLabels=["Prüfung", "passt", "zu eng", "zu locker", "Bemerkung"],
                      colWidths=[0.36, 0.1, 0.1, 0.12, 0.32], loc="upper center", cellLoc="left")
        t.auto_set_font_size(False); t.set_fontsize(10); t.scale(1, 3.0)
        for (r, c), cell in t.get_celld().items():
            if r == 0:
                cell.set_facecolor("#fff3e6"); cell.set_text_props(weight="bold")
        y = 0.43
        for line in ["Gedruckt mit: Drucker ______________________   Material: ________   Düse: ______ mm",
                     "",
                     "Am hilfreichsten ist zusätzlich ein Handyfoto von jeder Stelle, die nicht passt.",
                     "„Zu eng“ / „zu locker“ möglichst grob schätzen, z. B. „Kamera-Loch ca. 0,5 mm daneben“",
                     "oder „Radar klemmt leicht“.",
                     "",
                     "Wenn alles passt: bitte die restlichen Teile aus dem Druckpaket drucken",
                     "(Kamera-Sockel, Kamera-Kopf, Pi-Platte in PETG, Zentrier-Schablone in PLA).",
                     "",
                     "Danke!"]:
            fig.text(0.08, y, line, fontsize=10.5); y -= 0.026
        pdf.savefig(fig); plt.close(fig)


if __name__ == "__main__":
    main(sys.argv[1])
