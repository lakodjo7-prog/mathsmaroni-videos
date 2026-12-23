#!/usr/bin/env python3
"""Maths Maroni - générateur de vidéos verticales (1080x1920, 30 fps) à partir d'un fichier JSON.

Usage : python3 mm_video.py spec.json sortie.mp4 [--stills t1,t2,...]
Format : fond feuille crème, bandeau vert, écriture progressive avec bruit de crayon,
sous-titres, écran final BILAN (bleu nuit / jaune soleil).
"""
import json, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
F_HAND = os.path.join(HERE, "fonts", "Kalam-Bold.ttf")
F_HAND_R = os.path.join(HERE, "fonts", "Kalam-Regular.ttf")
F_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

CREAM = (250, 244, 228)
GRID = (214, 226, 236)
MARGIN = (232, 150, 150)
GREEN = (31, 122, 77)
INK = (27, 42, 74)
ORANGE = (240, 133, 32)
RED = (205, 52, 52)
NIGHT = (14, 27, 56)
SUN = (255, 204, 41)
WHITE = (255, 255, 255)
COLORS = {"ink": INK, "orange": ORANGE, "red": RED, "green": GREEN, "sun": SUN,
          "white": WHITE, "night": NIGHT}

_fonts = {}
def font(path, size):
    k = (path, size)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(path, size)
    return _fonts[k]

# ---------- fonds ----------
def paper_base():
    im = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(im)
    for y in range(300, H - 260, 64):
        d.line([(0, y), (W, y)], fill=GRID, width=2)
    d.line([(110, 260), (110, H - 250)], fill=MARGIN, width=3)
    # bandeau vert
    d.rectangle([0, 0, W, 230], fill=GREEN)
    d.text((W // 2, 92), "Maths Maroni", font=font(F_HAND, 92), fill=WHITE, anchor="mm")
    # petit motif de fleuve
    xs = np.linspace(300, 780, 60)
    pts = [(float(x), 172 + 10 * np.sin((x - 300) / 480 * 4 * np.pi)) for x in xs]
    d.line(pts, fill=SUN, width=6, joint="curve")
    d.text((W // 2, 210), "Cours de maths • de la 6e à la terminale", font=font(F_SANS, 26),
           fill=(220, 240, 228), anchor="mm")
    return im

def night_base():
    im = Image.new("RGB", (W, H), NIGHT)
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(7)
    syms = ["π", "√", "x²", "÷", "×", "=", "+", "%", "∞", "≈"]
    f = font(F_HAND_R, 70)
    for _ in range(26):
        x, y = rng.integers(40, W - 40), rng.integers(80, H - 80)
        d.text((int(x), int(y)), syms[rng.integers(len(syms))], font=f, fill=(34, 52, 92), anchor="mm")
    xs = np.linspace(200, 880, 80)
    d.line([(float(x), 330 + 14 * np.sin((x - 200) / 680 * 5 * np.pi)) for x in xs], fill=SUN, width=7)
    d.text((W // 2, 240), "Maths Maroni", font=font(F_HAND, 110), fill=WHITE, anchor="mm")
    return im

# ---------- éléments ----------
def text_layer(el):
    """Rend un élément texte dans un calque RGBA ajusté, et renvoie (calque, x, y)."""
    size = el.get("size", 80)
    f = font(F_SANS if el.get("font") == "sans" else F_HAND, size)
    col = COLORS.get(el.get("color", "ink"), INK)
    txt = el["text"]
    bbox = f.getbbox(txt)
    maxw = W - 120 - (int(size * 1.1) if el.get("check") else 0)
    while bbox[2] - bbox[0] > maxw and size > 30:  # réduit le texte trop large pour l'écran
        size = int(size * 0.94)
        f = font(F_SANS if el.get("font") == "sans" else F_HAND, size)
        bbox = f.getbbox(txt)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad = 30
    lw, lh = tw + 2 * pad, th + 2 * pad
    extra = 0
    if el.get("check"):
        extra = int(size * 1.1)
    lay = Image.new("RGBA", (lw + extra, lh), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if el.get("highlight"):
        hc = COLORS.get(el["highlight"], SUN)
        d.rounded_rectangle([8, pad + th * 0.35, lw - 8, lh - pad + 12], radius=18, fill=hc + (110,))
    d.text((pad - bbox[0], pad - bbox[1]), txt, font=f, fill=col)
    if el.get("box"):
        d.rounded_rectangle([4, 6, lw - 4, lh - 6], radius=26, outline=RED, width=7)
    if el.get("underline"):
        d.line([(pad, lh - 14), (lw - pad, lh - 10)], fill=ORANGE, width=8)
    if el.get("check"):
        cx = lw + 10
        cy = lh // 2
        s = size * 0.45
        d.line([(cx, cy), (cx + s * 0.6, cy + s * 0.7), (cx + s * 1.6, cy - s * 0.9)], fill=GREEN,
               width=max(8, size // 8), joint="curve")
    x = el.get("x", "center")
    x = (W - lay.width) // 2 if x == "center" else int(x)
    y = int(el["y"]) - lh // 2
    return lay, x, y

def subtitle_layer(txt):
    f = font(F_SANS, 46)
    words, lines, cur = txt.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if f.getlength(test) > W - 200 and cur:
            lines.append(cur); cur = w
        else:
            cur = test
    lines.append(cur)
    lh = 62
    bh = lh * len(lines) + 44
    lay = Image.new("RGBA", (W - 100, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, lay.width - 1, bh - 1], radius=28, fill=(10, 20, 40, 215))
    for i, ln in enumerate(lines):
        d.text((lay.width // 2, 22 + lh * i + lh // 2), ln, font=f, fill=WHITE, anchor="mm")
    return lay, 50, 1400 - bh // 2  # au-dessus de la zone recouverte par TikTok

# ---------- scènes ----------
class Scene:
    def __init__(self, spec):
        self.dur = float(spec["duration"])
        self.base = night_base() if spec.get("style") == "bilan" else paper_base()
        self.items = []
        for el in spec.get("elements", []):
            lay, x, y = text_layer(el)
            self.items.append(dict(lay=lay, x=x, y=y, t=float(el.get("t", 0)),
                                   d=float(el.get("d", 1.0)), write=el.get("write", True),
                                   pop=el.get("pop", False)))
        self.sub = None
        if spec.get("subtitle"):
            lay, x, y = subtitle_layer(spec["subtitle"])
            self.sub = dict(lay=lay, x=x, y=y, t=float(spec.get("subtitle_t", 0.2)))
        self.fade_in = float(spec.get("fade_in", 0.25))

    def writing_intervals(self):
        return [(it["t"], it["d"]) for it in self.items if it["write"]]

    def frame(self, t):
        im = self.base.copy().convert("RGBA")
        tip = None
        for it in self.items:
            if t < it["t"]:
                continue
            p = 1.0 if it["d"] <= 0 else min(1.0, (t - it["t"]) / it["d"])
            lay = it["lay"]
            if it["write"]:
                w = max(1, int(lay.width * p))
                crop = lay.crop((0, 0, w, lay.height))
                im.alpha_composite(crop, (it["x"], it["y"]))
                if p < 1.0:
                    tip = (it["x"] + w, it["y"] + lay.height // 2)
            else:  # apparition en fondu + léger zoom
                a = p
                if it["pop"]:
                    s = 0.85 + 0.15 * (1 - (1 - p) ** 3)
                    nl = lay.resize((max(1, int(lay.width * s)), max(1, int(lay.height * s))))
                    nx = it["x"] + (lay.width - nl.width) // 2
                    ny = it["y"] + (lay.height - nl.height) // 2
                    lay2, pos = nl, (nx, ny)
                else:
                    lay2, pos = lay, (it["x"], it["y"])
                if a < 1:
                    al = lay2.getchannel("A").point(lambda v: int(v * a))
                    lay2 = lay2.copy(); lay2.putalpha(al)
                im.alpha_composite(lay2, pos)
        if tip:
            d = ImageDraw.Draw(im)
            x, y = tip
            d.polygon([(x, y), (x + 26, y - 70), (x + 46, y - 60)], fill=(120, 90, 60))
            d.polygon([(x + 26, y - 70), (x + 46, y - 60), (x + 110, y - 230), (x + 90, y - 240)],
                      fill=(242, 184, 58))
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=INK)
        if self.sub and t >= self.sub["t"]:
            a = min(1.0, (t - self.sub["t"]) / 0.25)
            lay = self.sub["lay"]
            if a < 1:
                lay = lay.copy(); lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
            im.alpha_composite(lay, (self.sub["x"], self.sub["y"]))
        out = im.convert("RGB")
        if t < self.fade_in:
            k = t / self.fade_in
            out = Image.blend(Image.new("RGB", (W, H), (255, 255, 255)), out, 0.4 + 0.6 * k)
        return out

def render_scene(sc, path):
    tmp = path[:-4] + ".tmp.mp4"
    n = int(round(sc.dur * FPS))
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20",
                          "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(sc.frame(i / FPS).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("ffmpeg a échoué")
    os.replace(tmp, path)

# ---------- son ----------
SR = 44100
def pencil_audio(scenes, total):
    rng = np.random.default_rng(3)
    out = np.zeros(int(total * SR) + SR)
    off = 0.0
    for sc in scenes:
        # petit "toc" de changement d'écran
        i0 = int(off * SR)
        tt = np.arange(int(0.06 * SR)) / SR
        out[i0:i0 + len(tt)] += 0.25 * np.sin(2 * np.pi * 420 * tt) * np.exp(-tt * 60)
        for (t, d) in sc.writing_intervals():
            n = int(d * SR)
            if n <= 0:
                continue
            noise = rng.standard_normal(n)
            spec = np.fft.rfft(noise)
            fr = np.fft.rfftfreq(n, 1 / SR)
            spec *= np.exp(-((fr - 3800) / 1800) ** 2) + 0.35 * np.exp(-((fr - 900) / 500) ** 2)
            sig = np.fft.irfft(spec, n)
            sig /= np.abs(sig).max() + 1e-9
            # traits de crayon : modulation irrégulière
            tt = np.arange(n) / SR
            strokes = 0.55 + 0.45 * np.sin(2 * np.pi * (6 + rng.random() * 4) * tt + rng.random() * 6)
            strokes *= 0.7 + 0.3 * np.sin(2 * np.pi * 1.3 * tt)
            env = np.minimum(1, np.minimum(tt / 0.04, (d - tt) / 0.06))
            s = int((off + t) * SR)
            out[s:s + n] += 0.32 * sig * strokes * np.clip(env, 0, 1)
        off += sc.dur
    out = out[: int(total * SR)]
    out = np.clip(out, -1, 1)
    return (out * 32767).astype(np.int16)

# ---------- musique de fond (composée ici, libre de droits) ----------
PROGRESSIONS = [  # accords en demi-tons au-dessus de la tonique
    [[0, 4, 7, 11], [9, 12, 16, 19], [5, 9, 12, 16], [7, 11, 14, 17]],   # Imaj7 vi IVmaj7 V
    [[0, 4, 7, 14], [5, 9, 12, 16], [9, 12, 16, 19], [7, 11, 14, 19]],   # I IV vi V
    [[2, 5, 9, 12], [7, 11, 14, 17], [0, 4, 7, 11], [9, 12, 16, 19]],    # ii V I vi
]

def _note(freq, dur, kind="pad"):
    n = int(dur * SR)
    t = np.arange(n) / SR
    if kind == "pad":
        w = (np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * 2 * freq * t)
             + 0.1 * np.sin(2 * np.pi * 3 * freq * t))
        env = np.minimum(1, t / 0.35) * np.minimum(1, (dur - t) / 0.5)
        return w * np.clip(env, 0, 1)
    # pincé (type marimba douce)
    w = np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(2 * np.pi * 4 * freq * t) * np.exp(-t * 18)
    return w * np.exp(-t * 4.5) * np.minimum(1, t / 0.005)

def music_track(total, seed):
    rng = np.random.default_rng(seed)
    prog = PROGRESSIONS[seed % len(PROGRESSIONS)]
    root = 220.0 * 2 ** ((seed % 5 - 2) / 12)      # autour de La 3
    bpm = 84 + (seed % 3) * 6
    beat = 60 / bpm
    bar = 4 * beat
    out = np.zeros(int((total + 2) * SR))
    t0, k = 0.0, 0
    while t0 < total:
        ch = prog[k % len(prog)]
        for s in ch[:3]:                            # nappe
            f = root * 2 ** (s / 12)
            seg = _note(f, bar + 0.4) * 0.10
            i = int(t0 * SR); out[i:i + len(seg)] += seg[: len(out) - i]
        bass = _note(root / 2 * 2 ** (ch[0] / 12), bar, "pad") * 0.12
        i = int(t0 * SR); out[i:i + len(bass)] += bass[: len(out) - i]
        pattern = [0, 2, 1, 3, 2, 1, 3, 2]          # arpège en croches
        for j in range(8):
            if rng.random() < 0.15:
                continue
            s = ch[pattern[j]] + 12
            seg = _note(root * 2 ** (s / 12), beat * 1.5, "pluck") * 0.09
            i = int((t0 + j * beat / 2) * SR); out[i:i + len(seg)] += seg[: len(out) - i]
        t0 += bar; k += 1
    out = out[: int(total * SR)]
    # fondu d'entrée et de sortie
    n = len(out); tt = np.arange(n) / SR
    out *= np.clip(np.minimum(tt / 1.5, (total - tt) / 2.0), 0, 1)
    out /= np.abs(out).max() + 1e-9
    return out

def main():
    spec_path, out_path = sys.argv[1], sys.argv[2]
    spec = json.load(open(spec_path, encoding="utf-8"))
    scene_specs = list(spec["scenes"])
    cov = spec.get("cover")
    if cov:  # couverture : première image de la vidéo, que TikTok prend comme miniature
        els = [
            {"text": cov.get("etiquette", "Méthode en 30 secondes"), "font": "sans", "size": 44,
             "color": "green", "y": 420, "write": False, "d": 0},
            {"text": cov["haut"], "size": cov.get("taille_haut", 100), "y": 640, "write": False, "d": 0},
            {"text": cov["bas"], "size": cov.get("taille_bas", 140), "color": "orange", "y": 860,
             "write": False, "d": 0, "highlight": "sun"},
        ]
        if cov.get("exemple"):
            els.append({"text": cov["exemple"], "size": 140, "y": 1110, "write": False, "d": 0})
        if cov.get("niveau"):
            els.append({"text": cov["niveau"], "font": "sans", "size": 54, "color": "ink",
                        "y": 1330 if cov.get("exemple") else 1120,
                        "write": False, "d": 0, "box": True})
        scene_specs.insert(0, {"duration": float(cov.get("duree", 0.7)), "fade_in": 0, "elements": els})
    scenes = [Scene(s) for s in scene_specs]
    if "--stills" in sys.argv:
        ts = [float(v) for v in sys.argv[sys.argv.index("--stills") + 1].split(",")]
        for k, t in enumerate(ts):
            acc = 0
            for sc in scenes:
                if t < acc + sc.dur:
                    sc.frame(t - acc).save(f"{out_path}_still{k}.jpg", quality=88); break
                acc += sc.dur
        return
    work = out_path + "_parts"
    os.makedirs(work, exist_ok=True)
    files = []
    for i, sc in enumerate(scenes):
        f = os.path.join(work, f"s{i:02d}.mp4")
        render_scene(sc, f)
        files.append(f)
    with open(os.path.join(work, "list.txt"), "w") as fh:
        for f in files:
            fh.write(f"file '{os.path.abspath(f)}'\n")
    total = sum(sc.dur for sc in scenes)
    wav = os.path.join(work, "audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        mix = pencil_audio(scenes, total).astype(np.float64) / 32767
        if spec.get("music", True):
            seed = sum(ord(c) for c in spec.get("title", "Maths Maroni"))
            mus = music_track(total, seed)
            mix[: len(mus)] += float(spec.get("music_level", 0.16)) * mus[: len(mix)]
        mix = np.clip(mix, -1, 1)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    silent = os.path.join(work, "video.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i",
                    os.path.join(work, "list.txt"), "-c", "copy", silent], check=True)
    tmp = out_path[:-4] + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-map", "0:v",
                    "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest",
                    "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, out_path)
    print("OK", out_path, f"{total:.1f}s")

if __name__ == "__main__":
    main()
