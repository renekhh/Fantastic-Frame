"""Renders an animated GIF of the effect (no hardware needed): python3 vorschau_gif.py kamin"""
import sys, math
from PIL import Image, ImageDraw, ImageFilter
import kaminfeuer as k

mode = sys.argv[1] if len(sys.argv) > 1 else "kamin"
out = sys.argv[2] if len(sys.argv) > 2 else f"vorschau_{mode}.gif"
n, size, fps, secs = 16, 260, 25, 6
fire = k.Fire(n, mode, seed=3)
frames = []
for f in range(fps * secs):
    for _ in range(2):
        px = fire.step(1 / (fps * 2))
    img = Image.new("RGB", (size, size), (8, 6, 6))
    glow = Image.new("RGB", (size, size), (0, 0, 0))
    d, g = ImageDraw.Draw(img), ImageDraw.Draw(glow)
    for i, rgb in enumerate(px):
        a = 2 * math.pi * i / n
        x, y = size / 2 + 90 * math.cos(a), size / 2 + 90 * math.sin(a)
        c = tuple(k.to_screen(v) for v in rgb)
        g.ellipse([x - 26, y - 26, x + 26, y + 26], fill=c)
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=c)
    img = Image.blend(img, glow.filter(ImageFilter.GaussianBlur(14)), 0.55)
    ImageDraw.Draw(img).ellipse([size/2-6, size/2-6, size/2+6, size/2+6], fill=(0, 0, 0))
    frames.append(img.quantize(colors=128))
frames[0].save(out, save_all=True, append_images=frames[1:], duration=int(1000 / fps), loop=0)
print(out)
