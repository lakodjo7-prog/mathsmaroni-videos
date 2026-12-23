"""Ajoute la musique de fond Maths Maroni (composée par mm_video.py, libre de droits)
à une vidéo qui n'a que le son du crayon.

Usage : python3 outils/ajout_musique.py entree.mp4 sortie.mp4 "Titre de la vidéo"
"""
import os, subprocess, sys, tempfile, wave
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mm_video as m


def duree(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def main():
    src, dst, titre = sys.argv[1], sys.argv[2], sys.argv[3]
    total = duree(src)
    mus = m.music_track(total, sum(ord(c) for c in titre))
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "musique.wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(m.SR)
            w.writeframes((np.clip(mus * 0.9, -1, 1) * 32767).astype(np.int16).tobytes())
        filt = ("[1:a]volume=0.22,aresample=44100[m];[0:a]aresample=44100[v];"
                "[v][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5[a]")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-i", wav,
                        "-filter_complex", filt, "-map", "0:v", "-map", "[a]", "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", dst], check=True)


if __name__ == "__main__":
    main()
