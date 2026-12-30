"""Voice (Kokoro local or ElevenLabs), original music bed, sound effects and mix."""
import base64
import hashlib
import json
import os
import re
import subprocess
import urllib.request

import numpy as np

SR = 44100


# --------------------------------------------------------------- helpers
def read_audio(path, sr=SR):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def write_wav(path, x, sr=SR):
    import soundfile as sf
    sf.write(str(path), x, sr, subtype="PCM_16")


def trim(x, sr, words, floor=.012, pad=.03):
    """Cut leading/trailing silence and move the word times accordingly."""
    loud = np.flatnonzero(np.abs(x) > floor)
    if not len(loud):
        return x, words
    a = max(0, loud[0] - int(pad * sr))
    b = min(len(x), loud[-1] + int(.06 * sr))
    off, end = a / sr, (b - a) / sr
    return x[a:b], [[w, max(0, s - off), min(end, max(0, e - off))] for w, s, e in words]


def align(text, tokens, total):
    """tokens: [(text, start, end)] in any split -> one [word, start, end] per word."""
    words = text.split()
    squeeze = lambda s: re.sub(r"\s", "", s)  # noqa: E731
    spans, pos = [], 0
    flat = squeeze(text)
    for tx, s, e in tokens:
        tx = squeeze(tx)
        at = flat.find(tx, pos) if tx else -1
        if at < 0 or s is None or e is None:
            continue
        spans.append((at, at + len(tx), s, e))
        pos = at + len(tx)
    out, p, last = [], 0, 0.0
    for w in words:
        hit = [x for x in spans if x[0] < p + len(w) and x[1] > p]
        s = hit[0][2] if hit else last
        e = max((x[3] for x in hit), default=s + .06 * len(w))
        out.append([w, max(last, s), max(last, s, e)])
        last, p = out[-1][1], p + len(w)
    if not spans:                                   # no timings: spread by length
        n = sum(len(w) + 1 for w in words)
        acc = 0
        for o in out:
            o[1] = acc / n * total
            acc += len(o[0]) + 1
            o[2] = acc / n * total
    return out


# --------------------------------------------------------------- voices
_PIPES = {}


def kokoro(text, voice="bm_george", speed=1.2, **_):
    from kokoro import KPipeline
    lang = voice[0]                                  # a = US, b = UK, e = Spanish...
    if lang not in _PIPES:
        _PIPES[lang] = KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M")
    chunks, tokens, off = [], [], 0.0
    for r in _PIPES[lang](text, voice=voice, speed=speed):
        a = r.audio.numpy()
        for t in (r.tokens or []):
            if t.start_ts is not None and t.end_ts is not None:
                tokens.append((t.text, t.start_ts + off, t.end_ts + off))
        chunks.append(a)
        off += len(a) / 24000
    x = np.concatenate(chunks)
    return x, 24000, align(text, tokens, off)


def elevenlabs(text, voice, speed=1.1, model="eleven_multilingual_v2", stability=.35,
               similarity=.75, style=.45, **_):
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise SystemExit("ELEVENLABS_API_KEY is not set (see docs/VOZ.md)")
    body = dict(text=text, model_id=model, voice_settings=dict(
        stability=stability, similarity_boost=similarity, style=style, speed=speed))
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_128",
        json.dumps(body).encode(), {"xi-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        d = json.load(r)
    x = np.frombuffer(subprocess.run(
        ["ffmpeg", "-v", "error", "-i", "-", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
        input=base64.b64decode(d["audio_base64"]), capture_output=True, check=True).stdout,
        np.float32).copy()
    al = d["alignment"]
    toks = list(zip(al["characters"], al["character_start_times_seconds"],
                    al["character_end_times_seconds"]))
    return x, SR, align(text, toks, len(x) / SR)


ENGINES = {"kokoro": kokoro, "elevenlabs": elevenlabs}


def speak(text, voice, cache):
    """Returns (samples at SR, [[word, start, end]]). Cached by text and settings."""
    os.makedirs(cache, exist_ok=True)
    key = hashlib.sha1(json.dumps([text, voice, 3], sort_keys=True).encode()).hexdigest()[:16]
    wav, meta = os.path.join(cache, key + ".wav"), os.path.join(cache, key + ".json")
    if not (os.path.exists(wav) and os.path.exists(meta)):
        opts = {k: v for k, v in voice.items() if k not in ("engine", "gap")}
        x, sr, words = ENGINES[voice.get("engine", "kokoro")](text, **opts)
        x, words = trim(x, sr, words)
        x = x / (np.abs(x).max() + 1e-6) * .85
        write_wav(wav, x, sr)
        with open(meta, "w", encoding="utf8") as f:
            json.dump(words, f)
    with open(meta, encoding="utf8") as f:
        return read_audio(wav), json.load(f)


# --------------------------------------------------------------- music
def _env(n, a, d, sr=SR):
    t = np.arange(n) / sr
    return np.minimum(1, t / a) * np.exp(-t / d)


def _saw(f, n, harm=9, phase=0.0):
    t = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * k * t + phase * k) / k for k in range(1, harm + 1)) * .6


def _add(buf, at, x, g=1.0):
    i = int(at * SR)
    if i < len(buf):
        x = x[:len(buf) - i]
        buf[i:i + len(x)] += x * g


def music_bed(seconds, bpm=123.5):
    """Original, royalty-free synth-pop loop. Returns (calm, full): the full version adds
    the drums and lead for the hype moments."""
    n = int(seconds * SR) + SR
    calm, drums = np.zeros(n, np.float32), np.zeros(n, np.float32)
    beat = 60 / bpm
    rng = np.random.default_rng(3)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)  # noqa: E731
    # Cm9 - Abmaj7 - Fm9 - G7sus
    chords = [[60, 63, 67, 74], [56, 60, 63, 67], [53, 60, 63, 68], [55, 60, 62, 65]]
    roots = [36, 32, 29, 31]
    arp = [0, 2, 1, 3, 2, 1, 3, 0, 1, 3, 2, 0, 3, 1, 2, 3]
    kn = int(.32 * SR)
    t = np.arange(kn) / SR
    kick = np.sin(2 * np.pi * (48 * t + 26 * (1 - np.exp(-t * 32)) / 8)) * np.exp(-t * 9)
    hat = np.diff(rng.standard_normal(int(.05 * SR) + 1)) * _env(int(.05 * SR), .001, .012)
    cn = int(.18 * SR)
    clap = np.convolve(rng.standard_normal(cn), np.ones(4) / 4, "same") * _env(cn, .002, .05)
    cache = {}

    def note(kind, m, length):
        k = (kind, m, round(length, 4))
        if k not in cache:
            ln = int(length * SR)
            if kind == "bass":
                cache[k] = _saw(hz(m), ln, 5) * _env(ln, .004, .16)
            elif kind == "pluck":
                cache[k] = (_saw(hz(m), ln, 6) + _saw(hz(m) * 1.004, ln, 6)) * _env(ln, .003, .13)
            elif kind == "pad":
                x = _saw(hz(m) * .998, ln, 4) + _saw(hz(m) * 1.003, ln, 4, .7)
                f = int(.12 * SR)
                x[:f] *= np.linspace(0, 1, f)
                x[-f:] *= np.linspace(1, 0, f)
                cache[k] = x
        return cache[k]

    bars = int(seconds / (4 * beat)) + 1
    lead = [(0, 79), (1.5, 77), (2, 75), (3, 74), (3.5, 75)]
    for b in range(bars):
        c, t0 = chords[b % 4], b * 4 * beat
        for m in c:
            _add(calm, t0, note("pad", m, 4 * beat), .035)
        for s in range(16):
            at = t0 + s * beat / 4
            _add(calm, at, note("pluck", c[arp[s]] + 12, beat * .5), .05 * (1.25 if s % 4 == 0 else .9))
            if s % 4 != 0:
                _add(calm, at, note("bass", roots[b % 4] + 12 * (s % 4 == 2), beat * .24), .20)
        for q in range(4):
            _add(calm, t0 + q * beat, kick, .42)
            _add(drums, t0 + q * beat, kick, .45)
            _add(calm, t0 + (q + .5) * beat, hat, .05)
            _add(drums, t0 + (q + .5) * beat, hat, .15)
            if q % 2:
                _add(drums, t0 + q * beat, clap, .34)
        if b % 2 == 0:
            for q, m in lead:
                _add(drums, t0 + q * beat, note("pluck", m + (0 if b % 4 == 0 else -2), beat * 1.2), .12)
    return calm[:int(seconds * SR)], (calm + drums)[:int(seconds * SR)]


# --------------------------------------------------------------- sound effects
def sfx(name):
    rng = np.random.default_rng(5)
    T = lambda s: np.arange(int(s * SR)) / SR  # noqa: E731
    if name == "ding":
        t = T(1.1)
        return .35 * (np.sin(2 * np.pi * 1318.5 * t) + .5 * np.sin(2 * np.pi * 2637 * t)) * np.exp(-t * 4)
    if name == "whoosh":
        t = T(.4)
        x = np.convolve(rng.standard_normal(len(t)), np.ones(18) / 18, "same")
        return 1.1 * x * np.sin(np.pi * t / .4) ** 2
    if name == "boom":
        t = T(1.0)
        return .9 * np.sin(2 * np.pi * (38 * t + 3.2 * (1 - np.exp(-t * 14)))) * np.exp(-t * 4)
    if name == "pop":
        t = T(.09)
        return .6 * np.sin(2 * np.pi * (500 * t + 2600 * t * t)) * np.exp(-t * 36)
    if name == "click":
        t = T(.04)
        return .5 * np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 160)
    if name == "scratch":
        t = T(.38)
        f = 900 - 760 * np.sin(np.pi * t / .38)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) + .5 * rng.standard_normal(len(t))
        return .35 * x * np.sin(np.pi * t / .38) ** .6
    if name == "crowd":
        t = T(1.7)
        x = np.zeros(len(t))
        for _ in range(150):
            i = rng.integers(0, len(t) - 900)
            x[i:i + 900] += rng.standard_normal(900) * np.exp(-np.arange(900) / 130) * rng.uniform(.2, 1)
        return .16 * x * np.minimum(1, t / .1) * np.minimum(1, (1.7 - t) / .6)
    if name == "sob":
        t = T(.9)
        f = 620 + 130 * np.sin(2 * np.pi * 5.5 * t) - 190 * t
        return .13 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / .9)
    raise ValueError(f"unknown sfx: {name}")


# --------------------------------------------------------------- mix
def mix(timeline, voices, project_dir, out):
    total = timeline["duration"]
    n = int(total * SR)
    voice, fx = np.zeros(n, np.float32), np.zeros(n, np.float32)
    for at, x in voices:
        _add(voice, at, x)
    cfg = timeline["music"]
    path = cfg.get("file")
    if path:
        path = next((p for p in (os.path.join(project_dir, path), path) if os.path.exists(p)), path)
        track = read_audio(path)[int(cfg.get("start", 0) * SR):]
        track = np.tile(track, int(np.ceil(n / max(1, len(track)))))[:n]
        track = track / (np.sqrt(np.mean(track ** 2)) + 1e-6) * .16
        calm = full = track
    elif cfg.get("off"):
        calm = full = np.zeros(n, np.float32)
    else:
        calm, full = music_bed(total, timeline["bpm"])
    # per-shot state of the music: calm, hype or stopped
    hype, gate = np.zeros(n, np.float32), np.ones(n, np.float32)
    for s in timeline["shots"]:
        a, b = int(s["start"] * SR), int((s["start"] + s["dur"]) * SR)
        hype[a:b] = 1.0 if s.get("mood") == "hype" else 0.0
        gate[a:b] = 0.0 if s.get("music") == "stop" else 1.0
        for e in s.get("sfx", []):
            e = {"name": e} if isinstance(e, str) else e
            _add(fx, s["start"] + e.get("at", 0), sfx(e["name"]), e.get("gain", 1.0))
    k = int(.03 * SR)
    soft = lambda x: np.convolve(x, np.ones(k) / k, "same")  # noqa: E731
    hype, gate = soft(hype), soft(gate)
    bed = (calm * (1 - hype) + full * hype * 1.15) * gate
    # duck the music under the voice
    hop = 441
    env = np.sqrt(np.convolve(voice[::1] ** 2, np.ones(hop) / hop, "same")[::hop])
    level = np.zeros(len(env))
    v = 0.0
    for i, e in enumerate(env):
        tgt = 1.0 if e > .02 else 0.0
        v += (tgt - v) * (.35 if tgt > v else .035)
        level[i] = v
    duck = 1 - .55 * np.interp(np.arange(n), np.arange(len(level)) * hop, level)
    y = voice + bed * duck * 10 ** (cfg.get("gain_db", 0) / 20) + fx * .5
    y = np.tanh(y * 1.05)
    raw = str(out) + ".raw.wav"
    write_wav(raw, np.stack([y, y], 1))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.2:LRA=9",
                    "-ar", str(SR), str(out)], check=True)
    os.remove(raw)
