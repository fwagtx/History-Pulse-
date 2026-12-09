#!/usr/bin/env python3
"""
Did a day's videos go out with the narrator? This listens to the finished
videos themselves.

    python3 scripts/cc_voice_qa.py shop-2026-12-10               # the day's folder in the bucket
    python3 scripts/cc_voice_qa.py quiz-2026-12-25               # a quiz folder: its long video (Friday's)
    python3 scripts/cc_voice_qa.py --local creator-code/out/2026-12-10

For each video in the folder's manifest (cc_build writes each one's "voice" and
its "narration": every line, with when it's said):
  - it names the channel's voice (creator-code/lineup.json's "voice")
  - every line is heard where the manifest says it is, in the finished MP4's
    own sound, music and effects under it -- free speech recognition on this
    machine (Whisper base.en through sherpa-onnx; no account, no paid service)
  - the code line is heard with the code as a word ("code bad"), not spelled
    out ("B A D"): the owner's rule of 2026-12-08
  - the voice's pitch is the channel's (another narrator would be far off)
A long video (a folder's "long_videos") is checked by ear too: the narrator's
pitch, and the code as a word in its last minute.
Exit code 0 when every video passes. The recognizer isn't a person: it mishears
a name now and then, so a video passes on most of its words, and what it heard
is printed beside what was said.

Needs: pip install sherpa-onnx (done here when missing) and its Whisper model
(about 140 MB from sherpa-onnx's GitHub release, cached under out/_asr/).
"""

import json
import re
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

from cc_common import CC_DIR, OUT_DIR, log  # noqa: E402

MODEL_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-base.en.tar.bz2"
CACHE = OUT_DIR / "_asr"
MIN_HEARD = .7              # the share of a video's narrated words the recognizer must get, music and all
PITCH = {"cute": (190.0, 360.0)}        # the channel's voice sits near 260 Hz, a little higher measured over the
                                        # music (Michael, before it: about 115)
_rec = None


def recognizer():
    global _rec
    if _rec is None:
        try:
            import sherpa_onnx
        except ModuleNotFoundError:
            import cc_bootstrap
            cc_bootstrap.ensure_pip({"sherpa_onnx": "sherpa-onnx"})
            import sherpa_onnx
        if not list(CACHE.glob("*/base.en-encoder.int8.onnx")):
            CACHE.mkdir(parents=True, exist_ok=True)
            log(f"Downloading {MODEL_URL}")
            tar = CACHE / "model.tar.bz2"
            with urllib.request.urlopen(MODEL_URL, timeout=600) as r:
                tar.write_bytes(r.read())
            with tarfile.open(tar) as t:
                t.extractall(CACHE, filter="data")
            tar.unlink()
        one = lambda pat: str(next(CACHE.glob(pat)))           # noqa: E731
        _rec = sherpa_onnx.OfflineRecognizer.from_whisper(
            encoder=one("*/base.en-encoder.int8.onnx"), decoder=one("*/base.en-decoder.int8.onnx"),
            tokens=one("*/base.en-tokens.txt"), language="en", task="transcribe", num_threads=4)
    return _rec


def hear(x: np.ndarray, sr: int = 16000) -> str:
    """What the recognizer hears in mono samples `x`."""
    if sr != 16000:
        m = int(len(x) * 16000 / sr)
        x = np.interp(np.arange(m) * sr / 16000, np.arange(len(x)), x)
    x = np.asarray(x, dtype=np.float32)
    x = x / max(1e-9, float(np.max(np.abs(x)))) * .8
    quiet = np.zeros(int(.3 * 16000), dtype=np.float32)      # Whisper drops a clip's first word without a lead-in
    x = np.concatenate([quiet, x, quiet])
    st = recognizer().create_stream()
    if hasattr(st, "set_option"):
        # the recognizer stops at 6 word-pieces a second unless told otherwise: fine for slow speech, but it cut
        # the quick narrator's lines short ("19 tokens for 3.17 s of audio") and they read as missed words
        st.set_option("max_tokens_per_second", "14")
    st.accept_waveform(16000, x)
    recognizer().decode_stream(st)
    return _unloop(st.result.text.strip())


def _unloop(text: str) -> str:
    """`text` without a recognizer's stutter: Whisper sometimes writes a line it
    heard once two or three times over ("8. Stick em up ... 2025. 8. Stick em
    up ... 2025. 8. Stick em"). When the words from some point on only repeat
    the words before it (four or more of them), they're dropped."""
    ws = text.split()
    low = [w.lower() for w in ws]
    for n in range(4, len(ws) // 2 + 1):
        # the last word may be cut off where the recognizer stopped ("la" for "last")
        if (all(low[i] == low[i % n] for i in range(n, len(ws) - 1))
                and low[(len(ws) - 1) % n].startswith(low[-1])):
            return " ".join(ws[:n])
    return text


# ------------------------------------------------------------------ comparing what was said with what was heard

ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
        "seventeen eighteen nineteen").split()
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
ORD = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9,
       "tenth": 10, "eleventh": 11, "twelfth": 12, "thirteenth": 13, "fourteenth": 14, "fifteenth": 15,
       "sixteenth": 16, "seventeenth": 17, "eighteenth": 18, "nineteenth": 19, "twentieth": 20, "thirtieth": 30}


def _val(w: str):
    return ONES.index(w) if w in ONES else TENS.get(w, ORD.get(w))


def words(text: str) -> list:
    """Lower-case words, figures as digits either way they were written
    ("sixty-five" and "65", "October thirty-first" and "October 31st")."""
    s = text.lower().replace("’", "'").replace("-", " ")
    s = re.sub(r"(\d),(\d{3})", r"\1\2", s)
    s = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", s)
    ws = re.sub(r"[^a-z0-9' ]", " ", s).split()
    out, i = [], 0
    while i < len(ws):
        w, v = ws[i], _val(ws[i])
        if v is None and not (w == "a" and i + 1 < len(ws) and ws[i + 1] in ("hundred", "thousand")):
            out.append(w)
            i += 1
            continue
        total, cur = 0, (1 if w == "a" else v)
        i += 1
        while i < len(ws):
            w2, v2 = ws[i], _val(ws[i])
            if w2 == "hundred":
                cur *= 100
            elif w2 == "thousand":
                total, cur = total + cur * 1000, 0
            elif w2 == "and" and i + 1 < len(ws) and _val(ws[i + 1]) is not None and (cur >= 100 or total):
                pass
            elif v2 is not None and (cur % 100 == 0 or (cur % 10 == 0 and v2 < 10 and cur % 100 >= 20)):
                cur += v2
            else:
                break
            i += 1
        out.append(str(total + cur))
    # "twenty twenty-five" is one year ("2025", as the recognizer writes it), and "number eight" a rank it writes
    # "8." or "#8" as often as "Number 8": neither is a word missed
    merged = []
    for w in out:
        if merged and merged[-1] in ("19", "20") and w.isdigit() and len(w) <= 2:
            merged[-1] = f"{merged[-1]}{int(w):02d}"
        else:
            merged.append(w)
    return [w for i, w in enumerate(merged) if not (w == "number" and i + 1 < len(merged) and merged[i + 1].isdigit())]


def missed(said: str, heard: str) -> tuple:
    """(words of `said` the recognizer didn't get, how many it has): edit distance."""
    r, h = words(said), words(heard)
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        prev, d[0] = d[:], i
        for j in range(1, len(h) + 1):
            d[j] = min(prev[j] + 1, d[j - 1] + 1, prev[j - 1] + (r[i - 1] != h[j - 1]))
    return min(len(r), d[len(h)]), len(r)


SPELLED = re.compile(r"\bb[\s.,-]+a[\s.,-]+d\b|\bb\.a\.d\b", re.I)
AS_WORD = re.compile(r"\bcode[,:]?\s+[\"'“”‘’]?(bad|bat|bed|bud|ban|back|bath|bab)\b", re.I)   # near enough over music: a word


def code_heard(heard: str) -> str:
    """'word', 'spelled' or 'unclear': how the code came out in a line with it."""
    if SPELLED.search(heard):
        return "spelled"
    return "word" if AS_WORD.search(heard) else "unclear"


def pitch(x: np.ndarray, sr: int = 16000) -> float:
    """The median pitch of the voiced part of `x`, in Hz (autocorrelation, 60-450 Hz); 0 when nothing is voiced."""
    hop, win = int(.01 * sr), int(.04 * sr)
    lo, hi = int(sr / 450), int(sr / 60)
    level = float(np.sqrt(np.mean(x ** 2))) if len(x) else 0.0
    got = []
    for s in range(0, len(x) - win, hop):
        fr = x[s:s + win] * np.hanning(win)
        if np.sqrt(np.mean(fr ** 2)) < .5 * level:
            continue
        ac = np.correlate(fr, fr, "full")[win - 1:]
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > .5 * ac[0]:
            got.append(sr / k)
    return float(np.median(got)) if got else 0.0


# ------------------------------------------------------------------ the check

def sound(path: Path) -> np.ndarray:
    from cc_motion import find_ffmpeg
    raw = subprocess.run([find_ffmpeg() or "ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000",
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype="<f4")


def check_video(path: Path, entry: dict, want: str) -> tuple:
    """(ok, the report's lines) for one finished video against its manifest entry."""
    lines = entry.get("narration") or []
    out = [f"{entry.get('post_at_local', '')}  {entry.get('format', '')}  {path.name}: voice {entry.get('voice')!r}, "
           f"{len(lines)} lines"]
    if entry.get("voice") != want or not lines:
        return False, out + [f"  NOT OK: the manifest says voice {entry.get('voice')!r} (wanted {want!r}) with {len(lines)} lines"]
    x = sound(path)
    miss = total = 0
    code, hz = [], []
    for ln in lines:
        a = int(max(0.0, ln["at"] - .15) * 16000)
        b = int(min(len(x) / 16000, ln["at"] + ln["seconds"] + .25) * 16000)
        heard = hear(x[a:b])
        m, n = missed(ln["text"], heard)
        miss, total = miss + m, total + n
        hz.append(pitch(x[a:b]))
        if re.search(r"\bcode\b", ln["text"], re.I):
            code.append(code_heard(heard))
        out.append(f"  {ln['screen']:>6} {ln['at']:6.2f}s  said:  {ln['text']}\n{'':17}heard: {heard}")
    got = 1 - miss / max(1, total)
    hz = float(np.median([h for h in hz if h])) if any(hz) else 0.0
    lo, hi = PITCH.get(want, (0.0, 1e9))
    problems = []
    if got < MIN_HEARD:
        problems.append(f"only {got:.0%} of its words were heard")
    if "spelled" in code:
        problems.append("the code was heard SPELLED OUT")
    if not code:
        problems.append("no line says the code")
    elif "word" not in code:
        problems.append("the code wasn't heard clearly")
    if not lo <= hz <= hi:
        problems.append(f"the voice's pitch is {hz:.0f} Hz, not the {want} voice's ({lo:.0f}-{hi:.0f})")
    out.append(f"  -> {got:.0%} of {total} words heard over the music; the code: {', '.join(code) or 'not said'}; "
               f"pitch {hz:.0f} Hz; " + ("OK" if not problems else "NOT OK: " + "; ".join(problems)))
    return not problems, out


def check_long(path: Path, entry: dict, want: str) -> tuple:
    """(ok, the report's lines) for a long video: the narrator's pitch over a
    minute from its middle, and how the code is heard in its last minute (the
    outro's "...use code bad. See you next time.")."""
    out = [f"{entry.get('post_at_local', '')}  long video  {path.name}: voice {entry.get('voice')!r}, "
           f"{float(entry.get('duration') or 0) / 60:.1f} min"]
    x = sound(path)
    dur = len(x) / 16000
    mid = int(max(0.0, dur / 2 - 30) * 16000)
    hz = pitch(x[mid:mid + 60 * 16000])
    heard, t = [], max(0.0, dur - 62)
    while t < dur - 6:
        heard.append(hear(x[int(t * 16000):int(min(dur, t + 20) * 16000)]))
        t += 14
    text = " ".join(heard)
    code = code_heard(text) if re.search(r"\bcode\b", text, re.I) or SPELLED.search(text) else "not heard"
    lo, hi = PITCH.get(want, (0.0, 1e9))
    problems = []
    if entry.get("voice") not in (None, want):                # entries made before 2026-12-09 don't name their voice
        problems.append(f"the manifest says voice {entry.get('voice')!r}")
    if not lo <= hz <= hi:
        problems.append(f"the voice's pitch is {hz:.0f} Hz, not the {want} voice's ({lo:.0f}-{hi:.0f})")
    if code != "word":
        problems.append("the code was heard SPELLED OUT" if code == "spelled" else f"the code: {code}")
    out.append(f"  the last minute, as heard: {text}")
    out.append(f"  -> pitch {hz:.0f} Hz; the code: {code}; " + ("OK" if not problems else "NOT OK: " + "; ".join(problems)))
    return not problems, out


def main(argv: list) -> int:
    import cc_store as STORE
    if len(argv) >= 3 and argv[1] == "--local":
        folder = Path(argv[2])
        manifest = json.loads((folder / "manifest.json").read_text())
        get = lambda name: folder / name                    # noqa: E731
    elif len(argv) == 2:
        tag = argv[1]
        manifest = json.loads(STORE.get(f"{tag}/manifest.json"))
        tmp = OUT_DIR / "_qa" / tag
        tmp.mkdir(parents=True, exist_ok=True)

        def get(name):
            dest = tmp / name
            dest.write_bytes(STORE.fetch(tag, name, timeout=300))
            return dest
    else:
        print(__doc__)
        return 2
    try:
        want = (json.loads((CC_DIR / "lineup.json").read_text()).get("voice") or "").strip()
    except (OSError, ValueError):
        want = ""
    want = want or manifest.get("voice") or ""
    videos = [v for v in manifest.get("videos", []) if v.get("kind", "short") == "short"]
    longs = manifest.get("long_videos") or []
    print(f"{manifest.get('shop_day') or manifest.get('release')}: {len(videos)} shorts, {len(longs)} long; "
          f"the narrator should be {want!r}"
          + (f"; the build's note: {manifest['voice_problem']}" if manifest.get("voice_problem") else ""))
    ok = bool(videos or longs) and bool(want)
    for v in videos:
        good, report = check_video(get(v["file"]), v, want)
        ok &= good
        print("\n".join(report))
    for v in longs:
        good, report = check_long(get(v["file"]), v, want)
        ok &= good
        print("\n".join(report))
    print("ALL VOICED, THE CODE SAID AS A WORD" if ok else "NOT ALL OK")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
