"""Voice (Kokoro, Chatterbox or ElevenLabs), original music bed and mix."""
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


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CB_KEYS = ("voice", "exaggeration", "cfg", "temperature", "takes", "seed", "part")


def _cb_paths(text, opts, cache):
    raw = {k: opts[k] for k in CB_KEYS if k in opts}
    key = hashlib.sha1(json.dumps([text, raw], sort_keys=True).encode()).hexdigest()[:16]
    return raw, os.path.join(cache, f"cb_{key}.wav"), os.path.join(cache, f"cb_{key}.json")


def in_parts(lines, n):
    """lines: [(text, voice)] of the whole video. Splits it in n parts of similar length; inside a part, all
    the lines of one voice are said in a single take, so the emotion flows instead of restarting."""
    size = [len(t) for t, _ in lines]
    total, acc, groups, out = sum(size), 0, {}, [dict(v) for _, v in lines]
    for i, (text, v) in enumerate(lines):
        k = min(n - 1, int((acc + size[i] / 2) / total * n))
        acc += size[i]
        if v.get("engine") == "chatterbox":
            who = json.dumps({q: v[q] for q in CB_KEYS if q in v}, sort_keys=True)
            groups.setdefault((k, who), []).append(i)
    for (k, who), ids in groups.items():
        said = [lines[i][0] for i in ids]
        for j, i in enumerate(ids):
            out[i]["part"] = [k, j, hashlib.sha1("|".join(said).encode()).hexdigest()[:8]]
    return out


def prepare(lines, cache, only=None):
    """Chatterbox takes long to load, so every missing line is made in one go. only: just that part."""
    os.makedirs(cache, exist_ok=True)
    jobs = {}
    for text, v in lines:
        if v.get("engine") != "chatterbox" or (only is not None and v.get("part", [only])[0] != only):
            continue
        raw, wav, meta = _cb_paths(text, v, cache)
        part = raw.pop("part", None)
        who = json.dumps(raw, sort_keys=True)
        sample = os.path.join(ROOT, "assets", "voices", raw.pop("voice") + ".wav")
        if not os.path.exists(sample):
            raise SystemExit(f"Voice sample not found: {sample} (see docs/VOZ.md)")
        j = jobs.setdefault((part[0], part[2], who) if part else wav,
                            {**raw, "sample": sample, "who": hashlib.sha1(who.encode()).hexdigest()[:10],
                             "take": bool(part), "book": os.path.join(cache, "tone.json"), "lines": []})
        j["lines"].append(dict(text=text, wav=wav, json=meta))
    todo = [j for j in jobs.values() if not all(os.path.exists(q["wav"]) and os.path.exists(q["json"]) for q in j["lines"])]
    if not todo:
        return
    env = os.path.join(ROOT, ".cache", "venv-cb")
    py = next((q for q in (os.path.join(env, "Scripts", "python.exe"), os.path.join(env, "bin", "python"))
               if os.path.exists(q)), None)
    if not py:
        raise SystemExit("Chatterbox is not installed (see docs/VOZ.md)")
    path = os.path.join(cache, "jobs.json")
    with open(path, "w", encoding="utf8") as f:
        json.dump(todo, f)
    print(f"Acting {sum(len(j['lines']) for j in todo)} lines in {len(todo)} takes with Chatterbox", flush=True)
    subprocess.run([py, os.path.join(ROOT, "studio", "chatterbox_worker.py"), path], check=True,
                   env={**os.environ, "HF_HOME": os.path.join(ROOT, ".cache", "hf"), "PYTHONIOENCODING": "utf8"})


def tighten(x, sr, words, longest):
    """Shorten the silences between words to `longest` seconds."""
    parts, out, at, moved = [], [], 0, 0.0
    for i, (w, a, b) in enumerate(words):
        out.append([w, a - moved, b - moved])
        if i + 1 == len(words):
            break
        extra = words[i + 1][1] - b - longest
        if extra > .02:
            lo, hi = int((b + longest * .55) * sr), int((b + longest * .55 + extra) * sr)
            n = int(.012 * sr)                       # short fade so the cut is not heard
            a1, b1 = x[at:lo].copy(), x[hi:hi + n]
            a1[-n:] = a1[-n:] * np.linspace(1, 0, n) + np.pad(b1, (0, n - len(b1))) * np.linspace(0, 1, n)
            parts.append(a1)
            at, moved = hi + n, moved + extra
    parts.append(x[at:])
    return np.concatenate(parts), [[w, max(0, a), max(0, b)] for w, a, b in out]


def chatterbox(text, speed=1.0, cache="", silence=.3, **opts):
    """Expressive and local. "voice" is a sample in assets/voices; "silence", its longest pause."""
    _, wav, meta = _cb_paths(text, opts, cache)
    if not os.path.exists(wav):
        prepare([(text, {**opts, "engine": "chatterbox"})], cache)
    f = ["-af", f"atempo={speed:.4f}"] if abs(speed - 1) > .005 else []
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", wav, *f, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                                     capture_output=True, check=True).stdout, np.float32).copy()
    with open(meta, encoding="utf8") as h:
        words = [[w, a / speed, b / speed] for w, a, b in json.load(h)]
    x, words = tighten(x, SR, words, silence)
    return x, SR, words


ENGINES = {"kokoro": kokoro, "elevenlabs": elevenlabs, "chatterbox": chatterbox}


def speak(text, voice, cache):
    """Returns (samples at SR, [[word, start, end]]). Cached by text and settings."""
    os.makedirs(cache, exist_ok=True)
    key = hashlib.sha1(json.dumps([text, voice, 3], sort_keys=True).encode()).hexdigest()[:16]
    wav, meta = os.path.join(cache, key + ".wav"), os.path.join(cache, key + ".json")
    if not (os.path.exists(wav) and os.path.exists(meta)):
        opts = {k: v for k, v in voice.items() if k not in ("engine", "gap")}
        p = opts.pop("pitch", 1.0)                   # 0.85 deeper, 1.15 higher, same length
        opts["speed"] = opts.get("speed", 1.0) / p
        if voice.get("engine") == "chatterbox":
            opts["cache"] = cache
        x, sr, words = ENGINES[voice.get("engine", "kokoro")](text, **opts)
        if p != 1:
            x = np.interp(np.arange(0, len(x) - 1, p), np.arange(len(x)), x).astype(np.float32)
            words = [[w, s / p, e / p] for w, s, e in words]
        x, words = trim(x, sr, words)
        if "part" not in voice:                      # a line of a longer take keeps its own loudness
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


# --------------------------------------------------------------- music dynamics
def states(timeline):
    """[(state, start, end)] with state low, up or stop. A shot can say "music": "up",
    "low" or "stop"; without it, hype shots are up and the rest low."""
    runs = []
    for s in timeline["shots"]:
        st = s.get("music") or ("up" if s.get("mood") == "hype" else "low")
        a, b = s["start"], s["start"] + s["dur"]
        if runs and runs[-1][0] == st:
            runs[-1][2] = b
        else:
            runs.append([st, a, b])
    return runs


def glide(gain, runs, n):
    """Rises fast (.12 s), falls gently (.45 s), stops dead."""
    out = gain.copy()
    level = {"low": .62, "up": 1.25, "stop": 0.0}
    for (s0, _, _), (s1, a, _) in zip(runs, runs[1:]):
        k = int({("up", "low"): .45, ("low", "up"): .12}.get((s0, s1), .02) * SR)
        i = int(a * SR)
        m = min(k, n - i)
        if m > 0:
            out[i:i + m] = level[s0] + (level[s1] - level[s0]) * np.linspace(0, 1, k)[:m]
    f = min(n, int(.05 * SR))
    out[-f:] *= np.linspace(1, 0, f)
    return out


def find_song(cfg, project_dir):
    """The file of the storyboard or, if there is none, the only song in assets/music."""
    if cfg.get("off"):
        return None
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if cfg.get("file"):
        for p in (os.path.join(project_dir, cfg["file"]), os.path.join(root, cfg["file"]), cfg["file"]):
            if os.path.exists(p):
                return p
        raise SystemExit(f"Song not found: {cfg['file']}")
    folder = os.path.join(root, "assets", "music")
    songs = [f for f in sorted(os.listdir(folder)) if f.lower().endswith((".mp3", ".wav", ".m4a", ".flac", ".ogg"))]
    return os.path.join(folder, songs[0]) if songs else None


def lay_song(song, cfg, runs, n):
    """Lays the song on the video. With "drop" (second of the song where the chorus comes in)
    every "up" moment starts exactly there; the edit is hidden in the jump of level."""
    song = song / (np.sqrt(np.mean(song ** 2)) + 1e-6) * .16
    start, drop = cfg.get("start", 0), cfg.get("drop")
    out, pos, f = np.zeros(n, np.float32), start, int(.03 * SR)
    for i, (state, a, b) in enumerate(runs):
        if state == "up" and drop is not None:
            pos = drop
        i0, m = int(a * SR), min(n, int(b * SR) + f) - int(a * SR)
        idx = (int(pos * SR) + np.arange(m)) % len(song)
        piece = song[idx].copy()
        piece[:f] *= np.linspace(0, 1, f)[:len(piece)]
        piece[-f:] *= np.linspace(1, 0, f)[-len(piece):]
        out[i0:i0 + m] += piece
        pos += b - a
    return out


# --------------------------------------------------------------- mix
def mix(timeline, voices, project_dir, out):
    total = timeline["duration"]
    n = int(total * SR)
    voice = np.zeros(n, np.float32)
    for at, x in voices:
        _add(voice, at, x)
    cfg = timeline["music"]
    runs = states(timeline)
    path = find_song(cfg, project_dir)
    if path:
        calm = full = lay_song(read_audio(path), cfg, runs, n)
        print(f"Music: {os.path.basename(path)}")
    elif cfg.get("off"):
        calm = full = np.zeros(n, np.float32)
    else:
        calm, full = music_bed(total, timeline["bpm"])
    # the music breathes: low under the story, in front in the "up" moments, silent on "stop"
    hype, gain = np.zeros(n, np.float32), np.zeros(n, np.float32)
    for state, a, b in runs:
        a, b = int(a * SR), int(b * SR)
        hype[a:b] = state == "up"
        gain[a:b] = {"low": .62, "up": 1.25, "stop": 0.0}[state]
    k = int(.03 * SR)
    soft = lambda x: np.convolve(x, np.ones(k) / k, "same")  # noqa: E731
    hype = soft(hype)
    gain = glide(gain, runs, n)
    bed = (calm * (1 - hype) + full * hype) * gain
    # duck the music under the voice
    hop = 441
    env = np.sqrt(np.convolve(voice[::1] ** 2, np.ones(hop) / hop, "same")[::hop])
    level = np.zeros(len(env))
    v = 0.0
    for i, e in enumerate(env):
        tgt = 1.0 if e > .02 else 0.0
        v += (tgt - v) * (.35 if tgt > v else .035)
        level[i] = v
    duck = 1 - (.45 - .10 * hype) * np.interp(np.arange(n), np.arange(len(level)) * hop, level)
    y = voice + bed * duck * 10 ** (cfg.get("gain_db", 0) / 20)
    y = np.tanh(y * 1.05)
    raw = str(out) + ".raw.wav"
    write_wav(raw, np.stack([y, y], 1))
    # one fixed gain up to -14 LUFS plus a limiter: automatic levelling would flatten the swells
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", raw, "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True, encoding="utf8", errors="replace").stderr
    lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af",
                    f"volume={-14 - lufs:.2f}dB,alimiter=limit=0.75:level=false", "-ar", str(SR), str(out)], check=True)
    os.remove(raw)
