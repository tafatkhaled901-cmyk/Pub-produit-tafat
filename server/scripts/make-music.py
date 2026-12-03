"""
Compose les 9 boucles musicales de l'app (3 par ton), entièrement par programme.
Aucun échantillon extérieur : la musique est libre de droits par construction.

    python3 scripts/make-music.py            # écrit assets/music/<ton>-<n>.mp3
"""
import os
import subprocess
import tempfile
import wave

import numpy as np

SR = 44100
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "music")


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def env(n, a=0.005, r=0.15):
    t = np.arange(n) / SR
    e = np.minimum(1, t / a) * np.exp(-t / r)
    return e


def osc(freq, n, kind="sine"):
    t = np.arange(n) / SR
    ph = 2 * np.pi * freq * t
    if kind == "sine":
        return np.sin(ph)
    if kind == "tri":
        return 2 / np.pi * np.arcsin(np.sin(ph))
    if kind == "saw":  # dents de scie adoucies (quelques harmoniques)
        return sum(np.sin(ph * k) / k for k in range(1, 8)) * 0.6
    if kind == "square":
        return sum(np.sin(ph * k) / k for k in range(1, 9, 2)) * 0.8
    raise ValueError(kind)


def kick(n):
    t = np.arange(n) / SR
    f = 50 + 110 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


def hat(n, rng):
    t = np.arange(n) / SR
    x = rng.standard_normal(n)
    x = x - np.concatenate([[0], x[:-1]])  # bruit plus aigu
    return x * np.exp(-t * 60) * 0.25


def snare(n, rng):
    t = np.arange(n) / SR
    return (rng.standard_normal(n) * 0.5 + np.sin(2 * np.pi * 190 * t)) * np.exp(-t * 18) * 0.5


def place(buf, sig, start):
    end = min(len(buf), start + len(sig))
    if start < len(buf):
        buf[start:end] += sig[: end - start]


def song(tone, variant, seconds=16.0):
    rng = np.random.default_rng(["dynamique", "professionnel", "humoristique"].index(tone) * 10 + variant)
    n = int(SR * seconds)
    mix = np.zeros(n)

    if tone == "dynamique":
        bpm, root, progs = 124, [45, 43, 41][variant], [[0, 3, 7], [-4, 0, 3], [-2, 2, 5], [-5, -1, 2]]
        lead_kind, pad_kind = "saw", "saw"
    elif tone == "professionnel":
        bpm, root, progs = 96, [48, 50, 46][variant], [[0, 4, 7, 11], [-3, 0, 4, 7], [5, 9, 12, 16], [7, 11, 14, 17]]
        lead_kind, pad_kind = "tri", "sine"
    else:  # humoristique
        bpm, root, progs = 112, [52, 50, 55][variant], [[0, 4, 7], [5, 9, 12], [7, 11, 14], [0, 4, 7]]
        lead_kind, pad_kind = "square", "tri"

    beat = 60 / bpm
    step = beat / 2  # croches
    steps = int(seconds / step)
    if variant == 1:
        progs = progs[1:] + progs[:1]
    if variant == 2:
        progs = progs[::-1]

    for s in range(steps):
        t0 = int(s * step * SR)
        bar = int(s // 8) % len(progs)
        chord = [root + 12 + x for x in progs[bar]]
        on_beat = s % 2 == 0

        # Batterie
        if tone == "dynamique":
            if on_beat:
                place(mix, kick(int(0.35 * SR)) * 0.9, t0)
            else:
                place(mix, hat(int(0.08 * SR), rng), t0)
            if s % 4 == 2:
                place(mix, snare(int(0.2 * SR), rng) * 0.6, t0)
        elif tone == "professionnel":
            if s % 8 in (0, 5):
                place(mix, kick(int(0.4 * SR)) * 0.6, t0)
            if s % 4 == 2:
                place(mix, snare(int(0.15 * SR), rng) * 0.25, t0)
            place(mix, hat(int(0.05 * SR), rng) * 0.4, t0)
        else:
            if s % 4 == 0:
                place(mix, kick(int(0.25 * SR)) * 0.7, t0)
            if s % 4 == 2:
                place(mix, snare(int(0.12 * SR), rng) * 0.45, t0)

        # Basse
        if tone == "dynamique" or (tone == "humoristique" and on_beat) or (tone == "professionnel" and s % 4 == 0):
            note = root + progs[bar][0] + (12 if (tone == "humoristique" and s % 4 == 2) else 0)
            ln = int(step * SR * (2 if tone == "professionnel" else 0.9))
            place(mix, osc(midi(note), ln, "tri") * env(ln, r=0.25) * 0.45, t0)

        # Accords (nappe au début de chaque mesure)
        if s % 8 == 0:
            ln = int(step * 8 * SR)
            pad = sum(osc(midi(c), ln, pad_kind) for c in chord) / len(chord)
            e = np.minimum(1, np.arange(ln) / (0.08 * SR)) * np.minimum(1, (ln - np.arange(ln)) / (0.3 * SR))
            place(mix, pad * e * (0.18 if tone != "dynamique" else 0.12), t0)

        # Mélodie : arpège du accord, motif différent selon la variante
        pattern = [[0, 1, 2, 1], [0, 2, 1, 2], [2, 1, 0, 1]][variant]
        play = (tone == "humoristique") or (tone == "dynamique" and s % 2 == 1) or (tone == "professionnel" and s % 2 == 0)
        if play:
            c = chord[pattern[s % 4] % len(chord)] + 12
            ln = int(step * SR * (0.6 if tone == "humoristique" else 0.9))
            r = 0.08 if tone == "humoristique" else 0.3
            place(mix, osc(midi(c), ln, lead_kind) * env(ln, r=r) * 0.16, t0)

    # Fondu en début et fin, normalisation
    fade = int(0.05 * SR)
    mix[:fade] *= np.linspace(0, 1, fade)
    mix[-fade:] *= np.linspace(1, 0, fade)
    mix = np.tanh(mix * 1.2)
    mix /= np.max(np.abs(mix)) + 1e-9
    return (mix * 0.85 * 32767).astype(np.int16)


def main():
    os.makedirs(OUT, exist_ok=True)
    for tone in ("dynamique", "professionnel", "humoristique"):
        for v in range(3):
            pcm = song(tone, v)
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                path = tmp.name
            with wave.open(path, "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(SR)
                w.writeframes(pcm.tobytes())
            out = os.path.join(OUT, f"{tone}-{v + 1}.mp3")
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", path,
                 "-af", "loudnorm=I=-16:TP=-1.5", "-ac", "2", "-ar", "44100", "-b:a", "128k", out],
                check=True,
            )
            os.remove(path)
            print("écrit", out)


if __name__ == "__main__":
    main()
