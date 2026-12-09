"""
The channel's voice: free, open-source text-to-speech running on the CPU --
Kokoro-82M (Apache-2.0) through kokoro-onnx (MIT). No account, key or paid
service. The model files come from kokoro-onnx's GitHub release and are cached
under out/_voice/. About 0.3x real time on one CPU: a 10-minute script takes ~3.

    pip install kokoro-onnx soundfile onnx

    speak(text)                 one line, as samples (the shorts' voiceover: cc_voiceover)
    say(lines, out_dir)         lines -> WAV files and their lengths (the long videos time
                                every scene to the line it goes with: cc_edit_long, cc_long)

THE VOICE. Since 2026-12-09 every video is narrated by CUTE: the owner picked it
on 2026-12-08 from the voice lineups made in the session ("use number 2", the
anime round's second voice, after "make it sound less ai... more energetic and
quick and flow naturally", "a female version of 4, i like that flow", "more
Anime like"). It isn't one of Kokoro's stock voices; it's made here from them
(CUSTOM), all of it Kokoro's own synthesis, nobody's real voice:

  who it sounds like   af_bella 60% + jf_nezumi 40%: the first half of Kokoro's
                       style vector (the timbre)
  how it talks         am_fenrir's delivery -- the second half of the vector,
                       which drives timing and the ups and downs -- pushed 1.5x
                       as far from the average male voice's ("voice 4"'s flow)
  pitch                raised inside the model: one Mul after the pitch
                       predictor (_pitched_model), so the decoder itself sings
                       higher and nothing is pitch-shifted afterwards
  resonance            2 semitones up, by resampling (younger, brighter); the
                       model is run that much slower, so the pace comes out right
  pace                 1.66. She talks at 1.33, the pace of the lineup the owner
                       picked from, and is then played 1.25 times as fast at
                       the same pitch (quicken): the owner, 2026-12-09, on the
                       first narrated video, "I need you to make the voice
                       quicker please". Pauses over 0.16 s are cut to 0.1 s
                       (tighten), the way a TikTok voiceover is cut
  first words          a silent run-up before each line (CUSTOM's "run_up"), so
                       its first word is said in full, not swallowed

THE CODE IS A WORD. The owner, 2026-12-08: "When saying our code don't say the
letters B.A.D. Actually say the word Bad." Kokoro spells capitals out ("BAD" ->
"bee ay dee"), so spoken() turns the code into "bad" before anything is said,
whatever the script wrote; the captions keep BAD. check_spoken() is the test.
"""

import hashlib
import re
import urllib.request
import wave
from pathlib import Path

import numpy as np

from cc_common import OUT_DIR, log

RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
MODEL, VOICES = "kokoro-v1.0.onnx", "voices-v1.0.bin"
CACHE = OUT_DIR / "_voice"
SR = 24000
VOICE = "cute"              # the channel's voice (CUSTOM); a Kokoro name ("am_michael") works too
SPEED = 1.05                # a stock Kokoro voice's pace when none is given

# name -> how it's made (see the top of the file)
CUSTOM = {
    "cute": {
        "timbre": {"af_bella": .6, "jf_nezumi": .4},
        "delivery": {"am_fenrir": 1.0},
        "push": 1.5,
        "pitch": 1.775567,      # 285 Hz over am_fenrir's own 143, less the 2 semitones the resampling adds
        "formant": 2.0,         # semitones
        "tempo": 1.25,          # how much of the pace is playing her faster at the same pitch (quicken). Kokoro's
                                # own speed can't do it: checked with speech recognition over 30 of the videos'
                                # lines, it's as clear at 1.42 as at 1.33 (33 words of 384 missed, names mostly),
                                # misses 49 at 1.5 and 92 at 1.6, where it drops words. Played faster instead she
                                # stays as clear: 33, 31, 34, 34 and 35 missed at 1.15, 1.2, 1.25, 1.3 and 1.4.
                                # (The long video's 94 lines, many of them a second long and dense: 76 of 928
                                # missed at 1.0, 85 at 1.15, 91 at 1.2, 90 at 1.25. Holding the densest lines
                                # back made no difference, so the tempo is the same for every line.)
        "speed": 1.66,          # the pace: 1.33 x the tempo (about 260 words a minute; 1.33 was about 215)
        "max_speed": 1.77,      # a line that runs long may be said this fast (Kokoro's 1.42 x the tempo)
        "run_up": "... ",       # said (silently) before every line: see speak()
        "lang": "en-us",
    },
}
# "the average male voice": what a delivery is pushed away from
AVERAGE = ("am_puck", "am_fenrir", "am_michael", "am_echo", "am_eric", "am_liam", "am_onyx", "am_adam")
F0_NODE = "/encoder/F0_proj/Conv_output_0"      # the pitch predictor's output in kokoro-v1.0.onnx
MAX_GAP, KEEP_GAP = .16, .10                    # tighten(): pauses longer than this are cut to this

_engine = None
_pitched = {}
_styles = {}


def _fetch(name: str) -> Path:
    path = CACHE / name
    if not path.exists() or path.stat().st_size < 1_000_000:
        CACHE.mkdir(parents=True, exist_ok=True)
        log(f"Downloading {RELEASE + name}")
        for attempt in range(3):                # a nightly build shouldn't lose its voice to one dropped download
            try:
                with urllib.request.urlopen(RELEASE + name, timeout=600) as resp:
                    path.write_bytes(resp.read())
                break
            except OSError as e:
                path.unlink(missing_ok=True)
                if attempt == 2:
                    raise
                log(f"  {e!r}; trying again"[:200])
    return path


def engine():
    global _engine
    if _engine is None:
        from kokoro_onnx import Kokoro
        _engine = Kokoro(str(_fetch(MODEL)), str(_fetch(VOICES)))
    return _engine


# ------------------------------------------------------------------ the custom voices

def _onnx():
    try:
        import onnx
    except ModuleNotFoundError:
        import cc_bootstrap
        cc_bootstrap.ensure_pip({"onnx": "onnx"})
        import onnx
    return onnx


def timed_model() -> Path:
    """kokoro-v1.0.onnx with the duration predictor's frames per sound exposed
    as a second output, "duration" (what kokoro-onnx reads timings from). The
    model is unchanged otherwise: same voice, same speed. With timings
    kokoro-onnx also puts its pause after every comma and full stop, not only
    where it had to split a long text -- part of how the channel's voice flows."""
    src = _fetch(MODEL)
    dst = src.with_name("kokoro-v1.0-timed.onnx")
    if dst.exists() and dst.stat().st_size > 1_000_000:
        return dst
    onnx = _onnx()
    from onnx import TensorProto, helper
    m = onnx.load(str(src))
    # Round -> Clip(min 1) -> Cast(int64) -> Gather: the frames per token that
    # the decoder repeats each token for (Kokoro's pred_dur).
    m.graph.node.append(helper.make_node("Identity", ["/encoder/Gather_output_0"], ["duration"],
                                         name="duration_out"))
    m.graph.output.append(helper.make_tensor_value_info("duration", TensorProto.INT64, ["tokens"]))
    tmp = dst.with_suffix(".tmp")
    onnx.save(m, str(tmp))
    tmp.replace(dst)
    return dst


def _pitched_model(scale: float) -> Path:
    """The timed model with every pitch value it predicts multiplied by
    `scale`: one Mul after the pitch predictor, feeding everything that read
    the pitch. Timing and loudness are untouched; the decoder renders the voice
    at the new pitch itself."""
    src = timed_model()
    dst = src.with_name(f"kokoro-v1.0-timed-f0x{scale:.6f}.onnx")
    if dst.exists() and dst.stat().st_size > 1_000_000:
        return dst
    onnx = _onnx()
    from onnx import helper, numpy_helper
    m = onnx.load(str(src))
    at = next((i for i, n in enumerate(m.graph.node) if F0_NODE in n.output), None)
    readers = 0
    for node in m.graph.node:
        for i, name in enumerate(node.input):
            if name == F0_NODE:
                node.input[i] = "f0_scaled"
                readers += 1
    if at is None or not readers:
        raise RuntimeError(f"{MODEL} has no pitch output named {F0_NODE}: the custom voices can't be made from it")
    m.graph.node.insert(at + 1, helper.make_node("Mul", [F0_NODE, "f0_scale"], ["f0_scaled"], name="f0_scale_mul"))
    m.graph.initializer.append(numpy_helper.from_array(np.array([scale], dtype=np.float32), "f0_scale"))
    tmp = dst.with_suffix(".tmp")
    onnx.save(m, str(tmp))
    tmp.replace(dst)
    return dst


def _engine_for(scale: float):
    if scale not in _pitched:
        from kokoro_onnx import Kokoro
        _pitched[scale] = Kokoro(str(_pitched_model(scale)), str(_fetch(VOICES)))
    return _pitched[scale]


def _style(name: str) -> np.ndarray:
    """A custom voice's style vectors (one per line length, as Kokoro's own):
    the timbre half from its `timbre` voices, the delivery half from its
    `delivery` voices, `push` times as far from the average male delivery."""
    if name not in _styles:
        spec = CUSTOM[name]
        k = _engine_for(spec["pitch"])
        mix = lambda part: sum(w * k.get_voice_style(v) for v, w in spec[part].items())   # noqa: E731
        style = np.array(mix("timbre"), dtype=np.float64)
        mean = np.mean([k.get_voice_style(v) for v in AVERAGE], axis=0)[..., 128:]
        style[..., 128:] = mean + spec["push"] * (mix("delivery")[..., 128:] - mean)
        _styles[name] = style.astype(np.float32)
    return _styles[name]


def _stretch(x: np.ndarray, m: int) -> np.ndarray:
    """x resampled to m samples (band-limited): played back at the same rate,
    its pitch, resonance and pace all change by len(x) / m."""
    spec = np.fft.rfft(x)
    out = np.zeros(m // 2 + 1, dtype=complex)
    k = min(len(spec), len(out))
    out[:k] = spec[:k]
    return np.fft.irfft(out, m) * (m / len(x))


def quicken(x: np.ndarray, rate: float, sr: int = SR, win: float = .025, tol: float = .006) -> np.ndarray:
    """x played `rate` times as fast at the same pitch and resonance (WSOLA):
    25 ms windows taken from x every rate * 12.5 ms and overlapped every
    12.5 ms, each slid up to `tol` either way to where it lines up best with
    the wave so far. Every sound is still there, just for less time -- which is
    why the voice stays clear where a faster Kokoro starts dropping words."""
    if abs(rate - 1) < 1e-3 or len(x) < 4 * int(win * sr):
        return x
    n = int(win * sr) // 2 * 2
    hs, t = n // 2, int(tol * sr)
    ha = hs * rate
    w = np.hanning(n + 1)[:n]                       # at half overlap these add up to 1
    xp = np.concatenate([np.zeros(t), np.asarray(x, dtype=np.float64), np.zeros(n + 2 * t)])
    frames = max(1, int((len(x) - n) / ha) + 1)
    out = np.zeros(frames * hs + n)
    pos = t
    for k in range(frames):
        a = int(round(k * ha)) + t
        if k:
            follows = xp[pos + hs:pos + hs + n]     # what came next in x after the last window
            seg = xp[a - t:a + t + n]
            cc = np.correlate(seg, follows, "valid")
            cs = np.concatenate([[0.0], np.cumsum(seg ** 2)])
            pos = a - t + int(np.argmax(cc / (np.sqrt(cs[n:n + 2 * t + 1] - cs[:2 * t + 1]) + 1e-9)))
        else:
            pos = a
        out[k * hs:k * hs + n] += w * xp[pos:pos + n]
    return out[:int(len(x) / rate) + hs]


def trim(x: np.ndarray, floor_db: float = -45.0, pad: float = .03) -> np.ndarray:
    """Without the silence Kokoro leaves at both ends (30 ms kept), so a line
    starts right on its beat and the lines run tight."""
    blk = int(.01 * SR)
    nb = len(x) // blk
    if nb < 3:
        return x
    rms = np.sqrt((x[:nb * blk].reshape(nb, blk) ** 2).mean(axis=1))
    loud = np.where(rms > rms.max() * 10 ** (floor_db / 20))[0]
    if not len(loud):
        return x
    return x[max(0, loud[0] * blk - int(pad * SR)):min(len(x), (loud[-1] + 1) * blk + int(pad * SR))]


def tighten(x: np.ndarray, max_gap: float = MAX_GAP, keep: float = KEEP_GAP, floor_db: float = -38.0) -> np.ndarray:
    """Pauses inside a line longer than `max_gap` cut down to `keep` (half of it
    kept on each side, 5 ms fades): the sentences run into each other the way
    people talk, and the way a TikTok voiceover is cut."""
    hop = int(.01 * SR)
    nb = len(x) // hop
    if nb < 3:
        return x
    rms = np.sqrt((x[:nb * hop].reshape(nb, hop) ** 2).mean(axis=1))
    quiet = rms < rms.max() * 10 ** (floor_db / 20)
    fade = int(.005 * SR)
    half = int(keep / 2 * SR)
    out, pos, i = [], 0, 0
    while i < nb:
        if not quiet[i]:
            i += 1
            continue
        j = i
        while j < nb and quiet[j]:
            j += 1
        if (j - i) * hop > max_gap * SR and i > 0 and j < nb:
            a, b = i * hop + half, j * hop - half
            seg = x[pos:a].copy()
            if len(seg) > fade:
                seg[-fade:] *= np.linspace(1, 0, fade)
            out.append(seg)
            pos = b
        i = j
    tail = x[pos:].copy()
    if out and len(tail) > fade:
        tail[:fade] *= np.linspace(0, 1, fade)
    out.append(tail)
    return np.concatenate(out)


# ------------------------------------------------------------------ what's said

# The code written to be spelled -- "BAD", "B.A.D.", "B, A, D", "B-A-D", "B A D" -- in what the narrator is given.
CODE_DOTTED = re.compile(r"(?<![A-Za-z.])B\.\s?A\.\s?D(?![A-Za-z])(\.?)(?=(\s+[A-Z]|\s*$)?)")
CODE_SPELLED = re.compile(r"(?<![A-Za-z])B(?:,\s?|\s|-)A(?:,\s?|\s|-)D(?![A-Za-z])|\bBAD\b")
# ...and how the letters come out of the phonemizer ("bee ay dee"), however they were written
LETTERS = re.compile(r"b[ˈˌ]?iː[ˈˌ.,\- ]*eɪ[ˈˌ.,\- ]*d[ˈˌ]?iː")


def spoken(text: str) -> str:
    """The text as the narrator is given it: the code as a word. Kokoro spells
    capitals ("BAD" -> "bee ay dee"), and older scripts spelled it on purpose
    ("code B, A, D."); the owner wants the word "bad" (2026-12-08)."""
    def dotted(m):
        # "B.A.D." closing a sentence keeps the full stop; inside one it doesn't
        return "bad." if m.group(1) and m.group(2) is not None else "bad"
    return CODE_SPELLED.sub("bad", CODE_DOTTED.sub(dotted, text))


_tokenizer = None


def phonemes(text: str, lang: str = "en-us") -> str:
    """The sounds Kokoro is given for `text` (after spoken()): what it will say."""
    global _tokenizer
    if _tokenizer is None:
        from kokoro_onnx.tokenizer import Tokenizer
        _tokenizer = Tokenizer()
    return _tokenizer.phonemize(spoken(text), lang)


def check_spoken(text: str, lang: str = "en-us") -> list:
    """What's wrong with how `text` would be said ([] = fine): the code spelled
    out as letters instead of said as the word. The builds check every line."""
    return [f"the code would be spelled out in {text!r}"] if LETTERS.search(phonemes(text, lang)) else []


def default_speed(voice: str = VOICE) -> float:
    return CUSTOM[voice]["speed"] if voice in CUSTOM else SPEED


def max_speed(voice: str = VOICE) -> float:
    """How fast a line that runs long may be said in this voice."""
    return CUSTOM[voice]["max_speed"] if voice in CUSTOM else SPEED * 1.18


def speak(text: str, voice: str = VOICE, speed: float | None = None) -> np.ndarray:
    """`text` in `voice`: mono float32 at SR. A custom voice comes back trimmed
    and tightened; a stock Kokoro voice as Kokoro makes it."""
    text = spoken(text)
    spec = CUSTOM.get(voice)
    if spec is None:
        lang = "en-gb" if voice.startswith("b") else "en-us"
        audio, sr = engine().create(text, voice=voice, speed=speed or SPEED, lang=lang)
        assert sr == SR
        return audio.astype(np.float32)
    r = 2 ** (spec["formant"] / 12)
    tempo = spec.get("tempo", 1.0)
    # The run-up: with nothing before it the model swallows a line's first, unstressed word ("Use code bad" was
    # heard as "If code bad", "It came out in" as "Come on in", "And that's the list" as "Naturalist"; over 16
    # typical lines speech recognition missed 16 words of 159 without it, 2 with it). A silent "... " in front
    # gives it the run-up a sentence has in mid-speech; the pause it makes is trimmed off below.
    audio, sr = _engine_for(spec["pitch"]).create(spec.get("run_up", "") + text, voice=_style(voice),
                                                  speed=(speed or spec["speed"]) / r / tempo, lang=spec["lang"])
    assert sr == SR
    x = audio.astype(np.float64)
    if r != 1:
        x = _stretch(x, int(round(len(x) / r)))     # resonance and pitch up by r; the pace back to speed / tempo
    x = quicken(x, tempo)                           # ...and on to `speed`, at the same pitch
    return tighten(trim(x)).astype(np.float32)


def eq(x: np.ndarray, sr: int = SR) -> np.ndarray:
    """High-pass at 80 Hz, +3 dB presence from 2.5 kHz, +1.5 dB air from 8 kHz (zero-phase)."""
    n = len(x)
    f = np.fft.rfftfreq(n, 1 / sr)
    hp = (f / 80) ** 4 / (1 + (f / 80) ** 4)
    shelf = lambda fc, db: 1 + (10 ** (db / 20) - 1) * ((f / fc) ** 2 / (1 + (f / fc) ** 2))   # noqa: E731
    return np.fft.irfft(np.fft.rfft(x) * hp * shelf(2500, 3) * shelf(8000, 1.5), n)


def compress(x: np.ndarray, sr: int = SR, ratio: float = 3.0, knee_db: float = -22.0) -> np.ndarray:
    """A gentle RMS compressor (5 ms blocks, 10 ms attack, 120 ms release), so
    every word sits at the same level."""
    blk = int(.005 * sr)
    nb = -(-len(x) // blk)
    pad = np.zeros(nb * blk)
    pad[:len(x)] = x
    rms = np.sqrt((pad.reshape(nb, blk) ** 2).mean(axis=1) + 1e-12)
    peak = np.percentile(rms[rms > 1e-4], 95) if np.any(rms > 1e-4) else 1.0
    level = 20 * np.log10(rms / peak)
    over = np.maximum(0.0, level - knee_db)
    want = -over * (1 - 1 / ratio)                    # dB of gain
    a, r = 1 - np.exp(-blk / (.010 * sr)), 1 - np.exp(-blk / (.120 * sr))
    g, cur = np.empty(nb), 0.0
    for i in range(nb):
        cur += (want[i] - cur) * (a if want[i] < cur else r)
        g[i] = cur
    gain = np.repeat(10 ** (g / 20), blk)[:len(x)]
    return x * gain


def _write(path: Path, samples: np.ndarray, sr: int):
    pcm = (np.clip(samples, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def say(lines: list, out_dir: Path, voice: str = VOICE, speed: float | None = None) -> list:
    """Each line -> (wav path, seconds). Lines already spoken with the same voice
    and speed are reused from out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    speed = speed or default_speed(voice)
    made = json_key(CUSTOM[voice]) if voice in CUSTOM else ""
    result = []
    for text in lines:
        text = spoken(text)
        for problem in check_spoken(text):        # can't happen (spoken() says the code as a word): say so if it does
            log(f"::error::narration: {problem}")
        key = hashlib.sha1(f"{voice}{made}|{speed}|{text}".encode()).hexdigest()[:16]
        path = out_dir / f"line-{key}.wav"
        if not path.exists():
            samples = speak(text, voice, speed)
            if voice in CUSTOM:
                # the shorts' voice chain (cc_voiceover.voiced_mix), so the long videos' narrator is the same sound
                samples = compress(eq(samples.astype(np.float64)))
                samples = samples / max(1e-9, float(np.max(np.abs(samples)))) * .7
            _write(path, samples, SR)
        with wave.open(str(path)) as w:
            result.append((path, w.getnframes() / w.getframerate()))
    return result


def json_key(spec: dict) -> str:
    import json
    return "|" + hashlib.sha1(json.dumps(spec, sort_keys=True).encode()).hexdigest()[:8]


def read(path: Path) -> tuple:
    """(mono float samples, sample rate) of a narration WAV."""
    with wave.open(str(path)) as w:
        data = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32767
        return data, w.getframerate()


if __name__ == "__main__":
    # python3 scripts/cc_voice.py "Use code BAD in the Item Shop!" [out.wav] [voice] [speed]
    # Says a line in the channel's voice (or `voice`), prints the sounds it's given
    # and whether the code would be spelled out, and writes the WAV.
    import sys
    line = sys.argv[1] if len(sys.argv) > 1 else "Use code BAD in the Item Shop! I'm an Epic partner."
    dest = Path(sys.argv[2] if len(sys.argv) > 2 else "voice.wav")
    name = sys.argv[3] if len(sys.argv) > 3 else VOICE
    pace = float(sys.argv[4]) if len(sys.argv) > 4 else None
    print("said as:", spoken(line))
    print("sounds: ", phonemes(line, CUSTOM.get(name, {}).get("lang", "en-us")))
    print("code:   ", "SPELLED OUT" if check_spoken(line) else "a word (or not in the line)")
    audio = speak(line, name, pace)
    _write(dest, audio / max(1e-9, float(np.max(np.abs(audio)))) * .8, SR)
    print(f"{dest}: {len(audio) / SR:.2f}s in the {name} voice")
