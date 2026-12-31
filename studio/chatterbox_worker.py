"""Expressive voices with Chatterbox. Runs in its own environment (.cache/venv-cb): see docs/VOZ.md.

    python chatterbox_worker.py jobs.json
jobs: [{"lines": [{"text", "wav", "json"}], "sample", "who", "take", "book", "exaggeration", "cfg", "temperature",
"takes", "seed"}]. The lines of a job are said in one breath and then cut. Of several takes, keeps the one that says
the text best and whose tone, range and pace are closest to what that voice did before ("book").
"""
import json
import os
import re
import sys
import warnings
import wave

warnings.filterwarnings("ignore")
import numpy as np  # noqa: E402
import torch  # noqa: E402
import torchaudio  # noqa: E402


def main(path):
    from chatterbox.tts import ChatterboxTTS
    dev = "cuda" if torch.cuda.is_available() and os.environ.get("STUDIO_VOICE") != "cpu" else "cpu"
    with open(path, encoding="utf8") as f:
        jobs = json.load(f)
    tts = ChatterboxTTS.from_pretrained(device="cpu")
    if dev == "cuda":                                      # half precision: fits in a 4 GB card
        half, run = torch.bfloat16, tts.t3.inference
        tts.device = dev
        tts.t3.to(device=dev, dtype=half)
        tts.s3gen.to(dev)
        tts.ve.to(dev)
        tts.conds = None

        def inference(*, t3_cond, **kw):
            with torch.autocast(dev, dtype=half):
                return run(t3_cond=t3_cond.to(device=dev, dtype=half), **kw)
        tts.t3.inference = inference
        torch.cuda.empty_cache()
    bundle = torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H
    asr, labels = bundle.get_model().eval(), bundle.get_labels()
    code = {c: i for i, c in enumerate(labels)}

    def times(x, text):
        """Forced alignment: how well it was said (0..1) and when each word starts and ends."""
        y = torchaudio.functional.resample(torch.tensor(x)[None], tts.sr, bundle.sample_rate)
        with torch.inference_mode():
            em = torch.log_softmax(asr(y)[0], -1)
        words = text.split()
        clean = [re.sub(r"[^A-Z']", "", w.upper().replace("’", "'")) for w in words]
        chars, owner = [], []
        for i, w in enumerate(clean):
            for c in w:
                chars.append(code[c]); owner.append(i)
            chars.append(code["|"]); owner.append(-1)
        path_, score = torchaudio.functional.forced_align(em, torch.tensor([chars]), blank=0)
        spans = torchaudio.functional.merge_tokens(path_[0], score[0].exp())
        k = y.shape[1] / em.shape[1] / bundle.sample_rate
        at = {}
        for s, o in zip(spans, owner):
            if o >= 0:
                a = at.setdefault(o, [s.start * k, s.end * k, []])
                a[1] = s.end * k
                a[2].append(s.score)
        out, last = [], 0.0
        for i, w in enumerate(words):
            a = at.get(i, [last, last + .05, [1]])
            out.append([w, round(max(last, a[0]), 3), round(max(last, a[1] + .03), 3)])
            last = out[-1][1]
        each = [float(np.mean(at[i][2])) if i in at else 1.0 for i in range(len(words))]
        return float(np.mean(each)), out, each

    def tone(x):
        """Median pitch (semitones), how much it moves, and loudness."""
        f0 = torchaudio.functional.detect_pitch_frequency(torch.tensor(x)[None], tts.sr, freq_low=65, freq_high=350)[0].numpy()
        n = len(x) // len(f0)
        loud = np.array([np.sqrt((x[k * n:(k + 1) * n] ** 2).mean()) for k in range(len(f0))])
        st = 12 * np.log2(f0[loud > .25 * loud.max()] / 100)
        return float(np.median(st)), float(np.percentile(st, 85) - np.percentile(st, 15))

    for i, j in enumerate(jobs):
        text = " ".join(q["text"] for q in j["lines"])
        count = [len(q["text"].split()) for q in j["lines"]]
        book = {}
        if os.path.exists(j["book"]):
            with open(j["book"], encoding="utf8") as f:
                book = json.load(f)
        ref, best = book.get(j["who"]), None
        for k in range(j.get("takes", 4 if len(count) > 1 else 2)):
            torch.manual_seed(j.get("seed", 7) * 100 + k)
            with torch.inference_mode():
                x = tts.generate(text, audio_prompt_path=j["sample"], exaggeration=j.get("exaggeration", .7),
                                 cfg_weight=j.get("cfg", .4), temperature=j.get("temperature", .8))
            x = x[0].cpu().numpy().astype(np.float32)
            if dev == "cuda":
                torch.cuda.empty_cache()
            good, words, each = times(x, text)
            lines, p = [], 0
            for c in count:                                       # the worst line decides
                lines.append(float(np.mean(each[p:p + c])))
                p += c
            pitch, move = tone(x)
            pace = len(words) / words[-1][2]
            rank = .5 * good + .5 * min(lines) - .1 * max(0, len(x) / tts.sr - words[-1][2] - .6)
            if ref:
                rank -= .035 * abs(pitch - ref[0]) + .015 * abs(move - ref[1]) + .10 * abs(pace - ref[2])
            print(f"  take {k + 1}: said {good:.2f}, worst line {min(lines):.2f}, pitch {pitch:.1f}, moves {move:.1f}, "
                  f"{pace:.2f} words/s, rank {rank:.2f}", flush=True)
            if best is None or rank > best[0]:
                best = (rank, x, words, [pitch, move, pace], min(lines))
        _, x, words, mine, worst = best
        if not ref and sum(count) > 25:                           # the first long take sets the tone
            book[j["who"]] = mine
            with open(j["book"], "w", encoding="utf8") as f:
                json.dump(book, f)
        if j["take"]:                                             # same level in every part
            loud = np.abs(x) > .02
            x = np.tanh(x / (np.sqrt((x[loud] ** 2).mean()) + 1e-6) * .20) * .95
        else:
            x = x / (np.abs(x).max() + 1e-6) * .9
        p = 0
        for q, c in zip(j["lines"], count):
            w = words[p:p + c]
            a = (words[p - 1][2] + w[0][1]) / 2 if p else 0
            b = (w[-1][2] + words[p + c][1]) / 2 if p + c < len(words) else w[-1][2] + .18
            a, b = max(a, w[0][1] - .12), min(b, w[-1][2] + .22)
            y = x[int(a * tts.sr):int(b * tts.sr)].copy()
            n = min(len(y) // 4, int(.012 * tts.sr))
            y[:n] *= np.linspace(0, 1, n)
            y[-n:] *= np.linspace(1, 0, n)
            with wave.open(q["wav"], "wb") as f:
                f.setnchannels(1)
                f.setsampwidth(2)
                f.setframerate(tts.sr)
                f.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
            with open(q["json"], "w", encoding="utf8") as f:
                json.dump([[t, round(max(0, s - a), 3), round(max(0, e - a), 3)] for t, s, e in w], f)
            p += c
        print(f"VOICE {i + 1}/{len(jobs)} {worst:.2f} {len(count)} lines, pitch {mine[0]:.1f}, moves {mine[1]:.1f}, "
              f"{mine[2]:.2f} words/s | {text[:50]}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
