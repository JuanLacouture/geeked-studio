"""Ears for Claude: turns audio or video into numbers and a picture it can look at."""
import re
import subprocess
from pathlib import Path

import numpy as np

import audio

SR = 16000


def pitch(x):
    """Fundamental frequency of the voiced parts (autocorrelation, 70-320 Hz)."""
    out, n = [], 800
    for i in range(0, len(x) - n - 240, 1600):
        a = x[i:i + n]
        e = float(np.dot(a, a))
        if e / n < 1e-3:
            continue
        lags = np.arange(50, 229)
        c = np.array([np.dot(a, x[i + k:i + k + n]) / np.sqrt(e * np.dot(x[i + k:i + k + n], x[i + k:i + k + n]) + 1e-9)
                      for k in lags])
        if c.max() > .75:
            out.append(SR / lags[c.argmax()])
    return np.array(out)


def tempo(x):
    """Strongest beat period between 80 and 180 BPM."""
    hop = 160
    e = np.log(1e-6 + np.convolve(x, np.ones(16) / 16, "same")[:len(x) // hop * hop].reshape(-1, hop).std(1))
    o = np.maximum(0, np.diff(e))
    o -= o.mean()
    best = []
    for bpm in np.arange(80, 180, .5):
        s = 0
        for m in (1, 2, 4):
            k = int(round(6000 / bpm * m))
            if k < len(o):
                s += np.dot(o[:-k], o[k:])
        best.append((s, bpm))
    return [float(b) for _, b in sorted(best, reverse=True)[:3]]


def silences(x, floor=.012, least=.35):
    quiet = np.abs(x) < floor
    edge = np.flatnonzero(np.diff(np.concatenate([[0], quiet.astype(int), [0]])))
    return [(round(float(a) / SR, 2), round(float(b) / SR, 2)) for a, b in edge.reshape(-1, 2) if (b - a) / SR > least]


def report(path):
    path = Path(path)
    x = audio.read_audio(path, SR)
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", "ebur128=peak=true",
                          "-f", "null", "-"], capture_output=True, text=True, encoding="utf8", errors="replace").stderr
    tail = log[log.rfind("Summary:"):]
    get = lambda k: (re.findall(rf"{k}:\s+(-?[\d.]+)", tail) or ["?"])[0]  # noqa: E731
    f0 = pitch(x)
    print(f"File        {path.name}")
    print(f"Duration    {len(x) / SR:.2f} s")
    print(f"Loudness    {get('I')} LUFS (TikTok target: about -14) | range {get('LRA')} LU | peak {get('Peak')} dBFS")
    if len(f0):
        p = np.percentile(f0, [10, 50, 90])
        print(f"Pitch       median {p[1]:.0f} Hz, moves between {p[0]:.0f} and {p[2]:.0f} Hz")
    print(f"Tempo       candidates: {', '.join(f'{b:.1f}' for b in tempo(x))} BPM")
    print(f"Silences    {silences(x) or 'none longer than 0.35 s'}")
    clip = int((np.abs(x) > .995).sum())
    print(f"Clipping    {clip} samples")
    png = path.with_name(path.stem + "_ears.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-filter_complex",
                    "[0:a]aformat=channel_layouts=mono,asplit[a][b];[a]showwavespic=s=1400x220:colors=#22a39a[w];"
                    "[b]showspectrumpic=s=1400x420:legend=0:stop=9000[s];[w][s]vstack", "-frames:v", "1", str(png)],
                   check=True)
    print(f"Picture     {png}")
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("Transcript  install faster-whisper to get it (optional)")
        return
    segs, _ = WhisperModel("base", device="cpu", compute_type="int8").transcribe(str(path))
    for s in segs:
        print(f"  {s.start:6.2f}-{s.end:6.2f} {s.text.strip()}")
