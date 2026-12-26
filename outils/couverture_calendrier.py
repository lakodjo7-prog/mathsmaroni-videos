#!/usr/bin/env python3
"""Ajoute une couverture de 0,7 s devant une vidéo du calendrier (miniature TikTok).

Usage : python3 couverture_calendrier.py entree.mp4 sortie.mp4 cover.json [--still]
cover.json : {"etiquette", "haut", "bas", "exemple" (facultatif), "niveau"}
La couverture = 1re image de la vidéo + textes dessinés avec text_layer de mm_video.py.
"""
import json, os, subprocess, sys, tempfile
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mm_video import text_layer

src, out, cov_path = sys.argv[1], sys.argv[2], sys.argv[3]
cov = json.load(open(cov_path, encoding="utf-8"))
tmp = tempfile.mkdtemp()
f0 = os.path.join(tmp, "f0.png")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-frames:v", "1", f0], check=True)
im = Image.open(f0).convert("RGBA")
els = [
    {"text": cov.get("etiquette", "Méthode en 30 secondes"), "font": "sans", "size": 44, "color": "green", "y": 420},
    {"text": cov["haut"], "size": cov.get("taille_haut", 100), "y": 640},
    {"text": cov["bas"], "size": cov.get("taille_bas", 130), "color": "orange", "y": 860, "highlight": "sun"},
]
if cov.get("exemple"):
    els.append({"text": cov["exemple"], "size": 120, "y": 1100})
if cov.get("niveau"):
    els.append({"text": cov["niveau"], "font": "sans", "size": 54, "color": "ink",
                "y": 1320 if cov.get("exemple") else 1110, "box": True})
for el in els:
    lay, x, y = text_layer(el)
    im.alpha_composite(lay, (x, y))
png = os.path.join(tmp, "cover.png")
im.convert("RGB").save(png)
if "--still" in sys.argv:
    im.convert("RGB").save(out[:-4] + "_cover.jpg", quality=88)
    sys.exit(0)
cv = os.path.join(tmp, "cover.mp4")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-t", "0.7", "-i", png,
                "-f", "lavfi", "-t", "0.7", "-i", "anullsrc=r=44100:cl=stereo",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-shortest", cv], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", cv, "-i", src, "-filter_complex",
                "[0:v]fps=30,format=yuv420p,setsar=1[v0];[1:v]fps=30,format=yuv420p,setsar=1[v1];"
                "[0:a]aresample=44100,aformat=channel_layouts=stereo[a0];[1:a]aresample=44100,aformat=channel_layouts=stereo[a1];"
                "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]",
                "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-r", "30",
                "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out], check=True)
print("OK", out)
