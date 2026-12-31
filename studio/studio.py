"""Command line of the studio.

  python studio/studio.py doctor                   check the installation
  python studio/studio.py new <name>               create projects/<name>
  python studio/studio.py check <name>             validate the storyboard
  python studio/studio.py voice <name>             voice + timing (no render)
  python studio/studio.py preview <name>           contact sheet, one frame per shot
  python studio/studio.py audit <name>             find bodies going through walls or objects
  python studio/studio.py build <name> [--draft]   full video
  python studio/studio.py blend <name> <shot>      save one shot as an editable .blend
  python studio/studio.py ears <file>              audio report (loudness, silences, pitch...)
"""
import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RENDER = ROOT / "studio" / "blender" / "render.py"
warnings.filterwarnings("ignore")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
os.environ.setdefault("HF_HOME", str(ROOT / ".cache" / "hf"))
sys.path.insert(0, str(ROOT / "studio"))
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")

CUT_LEAD = 0.10          # the picture cuts slightly before the caption changes
MAX_SHOT = 3.2
INHERIT = ("set", "set_options", "mood")


# --------------------------------------------------------------- environment
def find_blender():
    local = ROOT / "studio.local.json"
    if os.environ.get("BLENDER"):
        return os.environ["BLENDER"]
    if local.exists():
        p = json.loads(local.read_text(encoding="utf8")).get("blender")
        if p:
            return p
    if shutil.which("blender"):
        return shutil.which("blender")
    spots = ["/Applications/Blender.app/Contents/MacOS/Blender", "C:/Blender/blender.exe",
             "D:/Blender/blender.exe", "/snap/bin/blender"]
    base = Path("C:/Program Files/Blender Foundation")
    if base.exists():
        spots = [str(p) for p in sorted(base.glob("*/blender.exe"), reverse=True)] + spots
    for s in spots:
        if os.path.exists(s):
            return s
    raise SystemExit("Blender not found. Set the BLENDER variable or create studio.local.json "
                     'with {"blender": "path/to/blender"}')


def project_dir(name):
    for p in (Path(name), ROOT / "projects" / name):
        if (p / "storyboard.json").exists():
            return p.resolve()
    raise SystemExit(f"projects/{name}/storyboard.json does not exist")


# --------------------------------------------------------------- script text
MARK = re.compile(r"([*_])(.+?)\1")


def parse_say(say):
    """'You're so *geeked* | that _wow_' -> (clean text, [(word, segment, colour)])."""
    words = []
    for seg, part in enumerate(say.split("|")):
        pos = 0
        for m in MARK.finditer(part):
            words += [(w, seg, "w") for w in part[pos:m.start()].split()]
            words += [(w, seg, "r" if m[1] == "*" else "y") for w in m[2].split()]
            pos = m.end()
        words += [(w, seg, "w") for w in part[pos:].split()]
    glued = []                                       # punctuation left alone after a mark
    for w in words:
        if glued and re.fullmatch(r"[^\w\s]+", w[0]):
            glued[-1] = (glued[-1][0] + w[0], *glued[-1][1:])
        else:
            glued.append(w)
    return " ".join(w for w, _, _ in glued), glued


def names_in(file, pattern):
    return set(re.findall(pattern, (ROOT / "studio" / "blender" / file).read_text(encoding="utf8"), re.M))


def table_keys(file, table):
    src = (ROOT / "studio" / "blender" / file).read_text(encoding="utf8")
    body = src.split(f"\n{table} = {{", 1)[1].split("\n}", 1)[0]
    return set(re.findall(r'"(\w+)":\s*(?:dict|_REST|\()', body))


def guard(pdir, sb):
    """A storyboard may come from somebody else: its files must live inside the project or the studio,
    and voices are plain names. Nothing on disk or on the network is touched before this passes."""
    def inside(p):
        p = str(p)
        if re.match(r"[\\/]|[A-Za-z][A-Za-z0-9+.-]*:", p) or "\0" in p:      # absolute, drive, UNC or URL
            return False
        return any((base / p).resolve().is_relative_to(base.resolve()) for base in (pdir, ROOT))

    def walk(o, where):
        if isinstance(o, dict):
            for k, v in o.items():
                at = f"{where}.{k}" if where else k
                if k in ("file", "image") and isinstance(v, str) and not inside(v):
                    raise SystemExit(f"{at}: '{v}' must be a relative path inside the project or the studio")
                if k == "voice" and isinstance(v, str) and not re.fullmatch(r"[\w-]+(,[\w-]+)*", v, re.ASCII):
                    raise SystemExit(f"{at}: '{v}' is not a valid voice name")
                walk(v, at)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{where}[{i}]")
    walk(sb, "")


def check(pdir, sb):
    """Returns (errors, warnings)."""
    err, warn = [], []
    reg = r"@register\({}\)\ndef (\w+)"
    sets, props = names_in("stage.py", reg.format("SETS")), names_in("stage.py", reg.format("PROPS"))
    custom = pdir / "custom.py"
    if custom.exists():
        src = custom.read_text(encoding="utf8")
        sets |= set(re.findall(r"@(?:stage\.)?register\((?:stage\.)?SETS\)\ndef (\w+)", src))
        props |= set(re.findall(r"@(?:stage\.)?register\((?:stage\.)?PROPS\)\ndef (\w+)", src))
    faces, poses = table_keys("characters.py", "FACES"), table_keys("characters.py", "POSES")
    if custom.exists():
        faces |= set(re.findall(r'FACES\["(\w+)"\]', src))
        poses |= set(re.findall(r'POSES\["(\w+)"\]', src))
    moods, cams = table_keys("stage.py", "MOODS"), table_keys("stage.py", "SHOTS")
    cast, last_cam = sb.get("cast", {}), None

    def known(value, options, what, where):
        for v in value if isinstance(value, list) else [value]:
            if v not in options:
                err.append(f"{where}: unknown {what} '{v}' (options: {', '.join(sorted(options))})")

    for b, beat in enumerate(sb["beats"]):
        where = f"beat {b}"
        segs = len(beat["say"].split("|")) if "say" in beat else 1
        shots = beat.get("shots", [])
        if len(shots) != segs:
            err.append(f"{where}: {segs} segments ('|') but {len(shots)} shots")
        if "say" not in beat and "hold" not in beat:
            err.append(f"{where}: needs 'say' or 'hold'")
        if beat.get("speaker") and beat["speaker"] not in cast:
            err.append(f"{where}: speaker '{beat['speaker']}' is not in the cast")
        for i, s in enumerate(shots):
            w = f"{where} shot {i}"
            if "set" in s:
                known(s["set"], sets, "set", w)
            if "mood" in s:
                known(s["mood"], moods, "mood", w)
            cam = s.get("cam", "medium")
            cam = {"type": cam} if isinstance(cam, str) else cam
            known(cam.get("type", "medium"), cams, "camera", w)
            ids = [a if isinstance(a, str) else a["id"] for a in s.get("actors", [])]
            for a in ids:
                if a not in cast:
                    err.append(f"{w}: actor '{a}' is not in the cast")
            for a in s.get("actors", []):
                if isinstance(a, dict):
                    known(a.get("face", "neutral"), faces, "face", w)
                    known(a.get("pose", "idle"), poses, "pose", w)
            for p in s.get("props", []):
                known(p["type"], props, "prop", w)
            on = cam.get("on")
            for o in ([on] if isinstance(on, str) else on or []):
                if o not in ids:
                    err.append(f"{w}: the camera follows '{o}', who is not in the shot")
            sig = (cam.get("type"), str(on), s.get("set"))
            if sig == last_cam:
                warn.append(f"{w}: same framing as the previous shot")
            last_cam = sig
    return err, warn


# --------------------------------------------------------------- timeline
def make_timeline(pdir, sb):
    import numpy as np
    import audio
    fps, bpm = sb.get("fps", 30), sb.get("music", {}).get("bpm", 123.5)
    base = {"engine": "kokoro", "voice": "bm_george", "speed": 1.2, "gap": .07, **sb.get("voice", {})}
    voice_of = lambda beat: {**base, **sb["cast"].get(beat.get("speaker"), {}).get("voice", {}),  # noqa: E731
                             **beat.get("voice", {})}
    says = [q for q in sb["beats"] if "say" in q]
    lines = [(parse_say(q["say"])[0], voice_of(q)) for q in says]
    if base.get("parts"):
        lines = [(t_, v_) for (t_, _), v_ in zip(lines, audio.in_parts(lines, base["parts"]))]
    voice_at = {id(q): v_ for q, (_, v_) in zip(says, lines)}
    audio.prepare(lines, str(pdir / "build" / "voice"))
    t, shots, captions, voices, prev, spoken = 0.0, [], [], [], {}, 0
    for b, beat in enumerate(sb["beats"]):
        start = t + beat.get("before", 0)
        if "say" in beat:
            text, words = parse_say(beat["say"])
            v = voice_at[id(beat)]
            x, times = audio.speak(text, v, str(pdir / "build" / "voice"))
            voices.append((start, x))
            spoken += len(words)
            end = start + len(x) / audio.SR + beat.get("pause", v["gap"])
            nseg = words[-1][1] + 1
            cuts = [t] + [start + next(tm[1] for tm, w in zip(times, words) if w[1] == s) - CUT_LEAD
                          for s in range(1, nseg)] + [end]
            captions += chunk(words, times, start, end, beat)
            hop = audio.SR // fps
            env = [float(np.sqrt(np.mean(x[i:i + hop] ** 2))) for i in range(0, len(x), hop)]
            top = np.percentile(env, 92) + 1e-6
            env = [round(min(1, max(0, e / top - .12) * 1.15), 3) for e in env]
        else:
            end, nseg, env = start + beat["hold"], 1, []
            cuts = [t, end]
        for i, s in enumerate(beat["shots"]):
            s = {**{k: prev[k] for k in INHERIT if k in prev and not (k == "set_options" and "set" in s)}, **s}
            prev = s
            f0, f1 = round(cuts[i] * fps), round(cuts[i + 1] * fps)
            s.update(beat=b, first_frame=f0, frames=max(1, f1 - f0), start=f0 / fps,
                     dur=max(1, f1 - f0) / fps)
            if beat.get("speaker") and env:
                s["speaker"] = beat["speaker"]
                lag = round(start * fps)
                s["env"] = [env[f - lag] if 0 <= f - lag < len(env) else 0
                            for f in range(f0, f1)]
            shots.append(s)
        t = end
    total = shots[-1]["first_frame"] + shots[-1]["frames"]
    tl = dict(title=sb.get("title", pdir.name), fps=fps, bpm=bpm, duration=total / fps, frames=total,
              cast=sb["cast"], music=sb.get("music", {}), project_dir=str(pdir), shots=shots,
              captions=captions, wpm=round(spoken / (total / fps) * 60))
    (pdir / "build").mkdir(exist_ok=True)
    (pdir / "build" / "timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding="utf8")
    return tl, voices


def chunk(words, times, start, end, beat):
    """Groups words in captions of 1 to 4 words that never cross a cut or a sentence."""
    out, cur = [], []

    def flush():
        if cur:
            out.append(dict(start=start + cur[0][1], end=0, color=cur[0][2],
                            text=" ".join(c[0] for c in cur)))
            cur.clear()
    for (w, seg, col), (_, s, _e) in zip(words, times):
        if cur and (seg != cur[-1][3] or col != cur[0][2] or len(cur) >= 4
                    or len(" ".join(c[0] for c in cur)) + len(w) > 17
                    or re.search(r"[.,!?:;…]$", cur[-1][0])):
            flush()
        cur.append((w, s, col, seg))
    flush()
    if beat.get("caption") == "yellow":
        for o in out:
            o["color"] = "y"
    for a, b in zip(out, out[1:]):
        a["end"] = b["start"]
    out[-1]["end"] = end
    return out


# --------------------------------------------------------------- captions
def write_ass(tl, path):
    def tc(s):
        s = max(0, s)
        return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: cap,Poppins,{size},&H00FFFFFF,&H00FFFFFF,&H00180C14,&H80000000,-1,0,0,0,100,100,0,0,1,10,3,5,40,40,0,1
Style: hud,Poppins,62,&H003DD2FF,&H003DD2FF,&H00180C14,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    col = {"w": "", "y": r"\c&H3DD2FF&", "r": r"\c&H6E5AFF&"}
    out = head.replace("{size}", str(tl.get("caption_size", 122)))
    for c in tl["captions"]:
        out += (f"Dialogue: 1,{tc(c['start'])},{tc(c['end'] - .04)},cap,,0,0,0,,"
                f"{{\\pos(540,1258){col[c['color']]}}}{c['text']}\n")
    for s in tl["shots"]:
        if s.get("hud"):
            out += (f"Dialogue: 0,{tc(s['start'])},{tc(s['start'] + s['dur'])},hud,,0,0,0,,"
                    f"{{\\pos(540,300)}}{s['hud']}\n")
    path.write_text(out, encoding="utf8")


# --------------------------------------------------------------- render
def run_blender(tl_path, out, groups, extra, quiet=False):
    blender, jobs = find_blender(), []
    for g in groups:
        if g:
            jobs.append(subprocess.Popen(
                [blender, "-b", "--factory-startup", "-P", str(RENDER), "--", "--timeline", str(tl_path),
                 "--out", str(out), "--shots", ",".join(map(str, g)), *map(str, extra)],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf8",
                errors="replace"))
    import threading
    logs, done, total = [[] for _ in jobs], [0], sum(map(len, groups))

    def follow(j, log):
        for line in j.stdout:
            log.append(line)
            if line.startswith("HIT"):
                print("  " + line.strip()[4:], flush=True)
            if line.startswith(("SHOT", "SAVED")) and quiet:
                done[0] += 1
            elif line.startswith(("SHOT", "SAVED")):
                done[0] += 1
                print(f"  [{done[0]}/{total}] {line.strip()}", flush=True)
    threads = [threading.Thread(target=follow, args=a) for a in zip(jobs, logs)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    for j, log in zip(jobs, logs):
        if j.wait():
            raise SystemExit("Blender failed:\n" + "".join(log[-25:]))


def split(shots, workers, weight):
    groups, load = [[] for _ in range(workers)], [0] * workers
    for i in sorted(shots, key=weight, reverse=True):
        k = load.index(min(load))
        groups[k].append(i)
        load[k] += weight(i)
    return [sorted(g) for g in groups]


def code_hash(pdir):
    h = hashlib.sha1()
    for f in sorted((ROOT / "studio" / "blender").glob("*.py")) + [pdir / "custom.py"]:
        if f.exists():
            h.update(f.read_bytes())
    return h.hexdigest()


def render(pdir, tl, args):
    """Renders only the shots that changed since last time. --part 2/5: only that fifth of the video."""
    percent, samples = (40, 8) if args.draft else (args.percent, args.samples)
    out = pdir / "build" / ("frames_draft" if args.draft else "frames")
    out.mkdir(parents=True, exist_ok=True)
    book = out / "shots.json"
    old = json.loads(book.read_text()) if book.exists() else {}
    base = f"{code_hash(pdir)}{percent}{samples}{tl['bpm']}"
    new, todo = {}, []
    for i, s in enumerate(tl["shots"]):
        cast = {a if isinstance(a, str) else a["id"]: 0 for a in s.get("actors", [])}
        cast = {k: tl["cast"][k] for k in cast}
        key = hashlib.sha1((base + json.dumps([s, cast], sort_keys=True)).encode()).hexdigest()
        new[str(i)] = key
        files = [out / f"{s['first_frame'] + f:05d}.jpg" for f in range(s["frames"])]
        if old.get(str(i)) != key:
            for f in files:
                f.unlink(missing_ok=True)
        mine = args.part is None or args.part[0] - 1 == int((s["first_frame"] + s["frames"] / 2) / tl["frames"] * args.part[1])
        if mine and not all(f.exists() for f in files):
            todo.append(i)
    book.write_text(json.dumps(new))
    if todo:
        w = lambda i: tl["shots"][i]["frames"]  # noqa: E731
        print(f"Rendering {len(todo)} of {len(tl['shots'])} shots, {sum(map(w, todo))} frames", flush=True)
        run_blender(pdir / "build" / "timeline.json", out, split(todo, args.workers, w),
                    ["--percent", percent, "--samples", samples])
    return out


def compose(pdir, tl, frames, draft):
    build = pdir / "build"
    ass = build / "captions.ass"
    write_ass(tl, ass)
    dst = pdir / ("draft.mp4" if draft else f"{pdir.name}.mp4")
    rel = lambda p: os.path.relpath(p, ROOT).replace("\\", "/")  # noqa: E731
    vf = f"scale=1080:1920:flags=lanczos,ass='{rel(ass)}':fontsdir='{rel(ROOT / 'assets' / 'fonts')}'"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(tl["fps"]), "-i", str(frames / "%05d.jpg"),
                    "-i", str(build / "mix.wav"), "-frames:v", str(tl["frames"]), "-vf", vf, "-c:v", "libx264",
                    "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", str(dst)], check=True, cwd=ROOT)
    return dst


def preview(pdir, tl, args):
    out = pdir / "build" / "stills"
    shutil.rmtree(out, ignore_errors=True)
    n = len(tl["shots"])
    run_blender(pdir / "build" / "timeline.json", out, [list(range(n))[k::args.workers] for k in range(args.workers)],
                ["--percent", 34, "--samples", 8, "--stills", "--at", args.at])
    cols = 8
    dst = pdir / "build" / "preview.jpg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out / "shot_%03d.jpg"), "-vf",
                    f"scale=270:-1,tile={cols}x{math.ceil(n / cols)}:padding=4", "-frames:v", "1", str(dst)], check=True)
    return dst


# --------------------------------------------------------------- commands
def summary(tl):
    d = sorted(s["dur"] for s in tl["shots"])
    print(f"Duration {tl['duration']:.1f}s | {len(d)} shots | median {d[len(d) // 2]:.2f}s, max {d[-1]:.2f}s"
          f" | {tl['wpm']} words/min")
    for i, s in enumerate(tl["shots"]):
        if s["dur"] > MAX_SHOT:
            print(f"  warning: shot {i} (beat {s['beat']}) lasts {s['dur']:.1f}s; split it with '|'")


def doctor():
    ok = True

    def line(name, good, info):
        nonlocal ok
        ok &= bool(good)
        print(f"  {'OK  ' if good else 'FALTA'} {name}: {info}")
    for tool in ("ffmpeg", "ffprobe"):
        line(tool, shutil.which(tool), shutil.which(tool) or "install it and add it to PATH")
    try:
        b = find_blender()
        v = subprocess.run([b, "--version"], capture_output=True, text=True).stdout.split("\n")[0]
        line("Blender", int(re.search(r"(\d+)\.", v)[1]) >= 5, f"{v} ({b})")
    except (SystemExit, OSError, TypeError) as e:
        line("Blender", False, e)
    try:
        import kokoro  # noqa: F401
        line("Kokoro voice", True, "installed")
    except Exception as e:  # noqa: BLE001
        line("Kokoro voice", False, f"{type(e).__name__}: {e}")
    line("Caption font", (ROOT / "assets/fonts/Poppins-Bold.ttf").exists(), "Poppins Bold")
    print("  --   ElevenLabs (optional):", "key found" if os.environ.get("ELEVENLABS_API_KEY") else "no key")
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["doctor", "new", "check", "voice", "preview", "audit", "build", "blend", "ears"])
    ap.add_argument("target", nargs="?")
    ap.add_argument("shot", nargs="?", type=int, default=0)
    ap.add_argument("--draft", action="store_true", help="fast, low resolution")
    ap.add_argument("--percent", type=int, default=67, help="67 = 720x1280 upscaled, 100 = native 1080x1920")
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--workers", type=int, default=1, help="parallel Blender processes; more than 1 only with 8 GB of VRAM or more")
    ap.add_argument("--at", type=float, default=.6)
    ap.add_argument("--part", type=lambda x: tuple(map(int, x.split("/"))), help="build only a piece, e.g. 2/5")
    args = ap.parse_args()

    if args.command == "doctor":
        sys.exit(0 if doctor() else 1)
    if not args.target:
        ap.error("missing name")
    if args.command == "ears":
        import ears
        return ears.report(args.target)
    if args.command == "new":
        dst = ROOT / "projects" / args.target
        if dst.exists():
            raise SystemExit(f"{dst} already exists")
        shutil.copytree(ROOT / "projects" / "_plantilla", dst)
        return print(f"Created {dst}")

    pdir = project_dir(args.target)
    sb = json.loads((pdir / "storyboard.json").read_text(encoding="utf8"))
    guard(pdir, sb)
    err, warn = check(pdir, sb)
    for w in warn:
        print("  warning:", w)
    if err:
        raise SystemExit("Storyboard errors:\n  " + "\n  ".join(err))
    if args.command == "check":
        return print("Storyboard OK")

    t0 = time.time()
    tl, voices = make_timeline(pdir, sb)
    summary(tl)
    import audio
    if args.command in ("voice", "build"):
        audio.mix(tl, voices, str(pdir), pdir / "build" / "mix.wav")
        print(f"Audio ready: {pdir / 'build' / 'mix.wav'}")
    if args.command == "preview":
        print("Preview:", preview(pdir, tl, args))
    if args.command == "audit":
        run_blender(pdir / "build" / "timeline.json", pdir / "build", split(range(len(tl["shots"])), max(2, args.workers),
                    lambda i: 1), ["--audit"], quiet=True)
    if args.command == "blend":
        out = pdir / "build" / f"shot_{args.shot:03d}.blend"
        run_blender(pdir / "build" / "timeline.json", pdir / "build", [[args.shot]], ["--save-blend", out])
        print("Editable scene:", out)
    if args.command == "build":
        frames = render(pdir, tl, args)
        if args.part:
            return print(f"Part {args.part[0]} of {args.part[1]} ready, {time.time() - t0:.0f}s")
        print("Video:", compose(pdir, tl, frames, args.draft))
    print(f"{time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
