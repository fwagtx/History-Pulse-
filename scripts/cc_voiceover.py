"""
A narrator over the edits: one line on each screen of an edit (the edits record
when each screen runs, comp.timeline), mixed over the edit's own track and
effects.

    narrate(comp, lines)                    # lines: {"hook": ..., 5: ..., "build": ..., 1: ..., "outro": ..., "end": ...}
    cc_audio.soundtrack(comp, ...)          # mixes comp.voiceover in (voiced_mix)

The voice is the channel's (cc_voice.VOICE): since 2026-12-09 "cute", the
anime-style voice the owner picked from the lineups ("use number 2... add this
new voice to our future videos"), on every video. Before it, Michael (Kokoro
am_michael; the owner's pick of 2026-11-09 for the Pirate Shop Access shorts)
-- still here as "michael", for a remake.

Each line starts a beat after its screen's cut (LEAD) and has to end before
the next screen: one that runs long is said a touch faster (HURRY), then
tried in its shorter wordings (a line can be a tuple of ways to say it, best
first), the last of them up to the voice's top speed, and a line that still
doesn't fit is an error -- or, in the unattended builds (strict=False), left
out, so nothing is ever talked over. "end" goes on the end card, as BAD is
typed in.

The code is always said as a word, "use code bad", never spelled out (the
owner, 2026-12-08: "don't say the letters B.A.D. Actually say the word Bad"):
cc_voice.spoken() sees to it whatever a line wrote, and narrate() checks.

The sound: high-passed at 80 Hz, a little presence (+3 dB from 2.5 kHz) and
air, a gentle compressor so every word sits at the same level, at -14 LUFS.
The voice is in front: the owner, 2026-12-09, on the first narrated video
(the music dipped 10 dB under her then): "Make sure to remove any background
music that interferes with the voice". While she talks the music sits 22 dB
down, a faint bed about 24 dB under her, and the edits' hits and swooshes
14 dB down; both stay there through the short gaps between her lines, so
nothing pumps, and only come part of the way back (8 and 4 dB down) where she
says nothing for over a second. cc_voice_qa hears every line as well over
the music as without it.

Posting a voiced video changes nothing about its labels: every platform's AI
flag stays off, as on every post (creator-code/RULES.md, "No made with AI
labels"; the owner, 2026-11-09: "never use it"). The voices are generic
text-to-speech, made from Kokoro's stock voices, not anyone's real one -- keep
it that way: no cloned or real voices here.

Also here, for the formats' lines: the words a number, a price, a date or an
item's name is said with (said_num, said_vb, said_day, said_name, a).
"""

import re
from datetime import date

import numpy as np

import cc_voice as V
from cc_common import log

VSR = V.SR                  # Kokoro's rate
VOICE = V.VOICE             # the channel's voice
SPEED = 1.12                # the older voices' TikTok-voiceover pace (the channel's voice has its own: cc_voice.CUSTOM)
MAX_SPEED = 1.32
LEAD = .22                  # after a screen's cut
GAP = .15                   # clear of the next screen
HURRY = 1.04                # how much faster a line may be said before its shorter wording is tried
MUSIC_UNDER_DB = 22.0       # how far down the music sits while the narrator talks ("remove any background music
MUSIC_GAP_DB = 8.0          # that interferes with the voice"), and where she says nothing for a while
FX_UNDER_DB = 14.0          # the same for the edits' effects: short, and part of the cut, so not as far
FX_GAP_DB = 4.0
DUCK_PRE = .15              # the music is already down when a line starts,
DUCK_HOLD = 1.2             # stays down through the gaps between lines (it used to swell back in every one),
DUCK_ATTACK = .06
DUCK_RELEASE = .5           # and comes back smoothly where there's a real gap
VOICE_LUFS = -14.0
OPTIONAL = {"build"}        # a line on the short "and #1 is..." screen is left out when it can't fit


def speeds(voice: str) -> tuple:
    """(the voice's own pace, the fastest a long line may be said)."""
    if voice in V.CUSTOM:
        return V.default_speed(voice), V.max_speed(voice)
    return SPEED, MAX_SPEED


def _say(text: str, voice: str, speed: float) -> np.ndarray:
    if voice in V.CUSTOM:
        return V.speak(text, voice, speed).astype(np.float64)      # trimmed and tightened already
    import cc_ingame as G
    mix = G.VOICES.get(voice, {voice: 1.0})
    lang = "en-gb" if next(iter(mix)).startswith("b") else "en-us"
    audio, sr = G.engine().create(V.spoken(text), voice=G._style(voice), speed=speed, lang=lang)
    assert sr == VSR
    return _trim(audio.astype(np.float64))


_trim = V.trim


# ------------------------------------------------------------------ the words

ORDINAL = ("first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth "
           "fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth").split()
RANK = ("one", "two", "three", "four", "five", "six", "seven", "eight")


def _num_words(n: int) -> str:
    """745 -> 'seven hundred and forty-five'."""
    ones = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
            "sixteen seventeen eighteen nineteen").split()
    tens = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()

    def two(k):
        return ones[k] if k < 20 else tens[k // 10] + ("-" + ones[k % 10] if k % 10 else "")

    def three(k):
        h, r = divmod(k, 100)
        if not h:
            return two(r)
        return ("a" if h == 1 and k == n else ones[h]) + " hundred" + (" and " + two(r) if r else "")
    if n < 1000:
        return three(n)
    th, r = divmod(n, 1000)
    return three(th) + " thousand" + ((" and " if r < 100 else ", ") + three(r) if r else "")


def said_num(n: int) -> str:
    """A count the way it's said: 73 -> 'seventy-three', 193 -> 'a hundred and
    ninety-three', 2931 -> 'two thousand, nine hundred and thirty-one'."""
    return _num_words(int(n))


def said_vb(n: int) -> str:
    """A price the way people say it: 1,600 -> 'sixteen hundred', 4,000 -> 'four
    thousand', 1,250 -> 'twelve fifty'."""
    n = int(n)
    if n % 1000 == 0:
        return f"{_num_words(n // 1000)} thousand"
    if n % 100 == 0 and n < 10000:
        return f"{_num_words(n // 100)} hundred"
    if 1000 < n < 10000 and n % 50 == 0:
        return f"{_num_words(n // 100)} {_num_words(n % 100)}"
    return said_num(n)


def said_year(y: int) -> str:
    """2018 -> 'twenty eighteen', 2020 -> 'twenty twenty', 2009 -> 'two thousand and nine'."""
    if 2010 <= y <= 2099:
        return f"twenty {_num_words(y % 100)}"
    return _num_words(y)


def said_day(d: date, year: bool = False) -> str:
    """'October thirty-first' (+ ', twenty twenty-five')."""
    n = d.day
    word = ORDINAL[n - 1] if n <= 20 else ("twenty-" + ORDINAL[n - 21] if n < 30 else
                                             "thirtieth" if n == 30 else "thirty-first")
    return f"{d:%B} {word}" + (f", {said_year(d.year)}" if year else "")


def said_name(name: str) -> str:
    """An item's name the way it's said: no brackets ("Rush (Mega Man)" ->
    "Rush"), no symbols a voice trips on."""
    n = re.sub(r"\s*\([^)]*\)", "", name).replace("$", "S").replace("&", " and ").replace("+", " plus ")
    n = re.sub(r"\bvs\.?(?=\s)", "versus", n, flags=re.I)
    n = re.sub(r"[\"“”™®©*_|/\\]+", " ", n)
    return re.sub(r"\s+", " ", n).strip() or name


def a(word: str) -> str:
    """'an epic outfit', 'a rare glider'."""
    return ("an " if word[:1].lower() in "aeiou" else "a ") + word


def said_season(text: str) -> str:
    """Epic's 'Chapter 1, Season 3' as it's said: 'Chapter one, Season three'
    ('Season X', 'Season OG' and 'Season Remix' stay as they are)."""
    return re.sub(r"\b(\d+)\b", lambda m: _num_words(int(m.group(1))), text)


EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2190-\u2BFF\uFE0F\u200D\u20E3]")


def a_kind(kind: str) -> str:
    """'an emote', 'a back bling'; a plural kind stands alone ('shoes')."""
    kind = kind.strip().lower()
    return kind if kind.endswith("s") and not kind.endswith("ss") else a(kind)


def said_text(text: str) -> str:
    """One of the edits' caption lines as it's said: no emojis, figures in
    words ("2,931 days" -> "two thousand, nine hundred and thirty-one days",
    "since 2018" -> "since twenty eighteen", "7 PM ET" -> "seven PM Eastern"),
    a capital on each sentence, a full stop when it has no ending of its own."""
    t = EMOJI.sub("", text or "").replace("·", ",").replace("…", "...").replace("–", " to ")
    t = re.sub(r"#(\d+)", lambda m: "number " + _num_words(int(m.group(1))), t)
    t = re.sub(r"\b(\d{1,2}) ?(AM|PM) ET\b", lambda m: f"{_num_words(int(m.group(1)))} {m.group(2)} Eastern", t)
    t = re.sub(r"\b(\d{1,3}(?:,\d{3})+)\b", lambda m: _num_words(int(m.group(1).replace(",", ""))), t)
    t = re.sub(r"\b(20[1-9]\d)\b(?! (?:days|times|v-bucks|items)\b)", lambda m: said_year(int(m.group(1))), t)
    t = re.sub(r"\b(\d+)\b", lambda m: _num_words(int(m.group(1))), t)
    t = re.sub(r"\bv-bucks\b", "V-Bucks", t, flags=re.I)
    t = re.sub(r"\bog\b", "OG", t)
    t = re.sub(r"\bfortnite\b", "Fortnite", t)
    t = re.sub(r"\bitem shop\b", "Item Shop", t)
    t = re.sub(r"\s+", " ", t).strip(" ,")
    t = re.sub(r"\s+([.,!?])", r"\1", t)
    if not t:
        return ""
    if t[-1] not in ".!?":
        t += "."
    t = re.sub(r"([.!?] )([a-z])", lambda m: m.group(1) + m.group(2).upper(), t)
    return t[:1].upper() + t[1:]


# ------------------------------------------------------------------ the lines on the screens

# The code, as BAD is typed into the end card: said as a word (cc_voice.spoken),
# with the short spoken disclosure of creator-code/RULES.md. A few words lead
# into it, so "use code bad" lands mid-sentence, where it's heard best (and the
# day's videos don't all end on the same words: end_line takes them in turn).
ENDS = ("Buying something? Use code bad in the Item Shop!",
        "Don't forget: use code bad in the Item Shop!",
        "And if you're buying, use code bad in the Item Shop!",
        "Support the channel: use code bad in the Item Shop!")
PARTNER = "I'm an Epic partner."


def end_line(turn: int = 0) -> tuple:
    """The end card's line, the `turn`-th of ENDS: with the spoken disclosure,
    and without it for a card too short for both."""
    lead = ENDS[turn % len(ENDS)]
    return (f"{lead} {PARTNER}", lead)


END = end_line(0)
FOLLOW = "Follow for the Item Shop every day!"
FOLLOW_SHOP = "Follow for tomorrow's shop!"
BUILD = ("And number one?",)
WAIT = "Wait for number one!"           # the hook screens' own second line ("wait for #1"), said when there's room


def varied(texts: list, again: tuple) -> list:
    """`texts` in the order they're said, with a sentence that repeats the one
    before it reworded from `again` (taken in turn), so a narrator never says
    the same sentence five screens running."""
    out, k = [], 0
    for i, t in enumerate(texts):
        if i and t and t == texts[i - 1]:
            out.append(again[k % len(again)])
            k += 1
        else:
            out.append(t)
    return out


def ways(*parts) -> tuple:
    """A line and its shorter wordings, best first: all the parts, then
    without the last one, and so on ("A B C", "A B", "A")."""
    parts = [x.strip() for x in parts if x and x.strip()]
    out = []
    for n in range(len(parts), 0, -1):
        text = " ".join(parts[:n])
        if text not in out:
            out.append(text)
    return tuple(out)


def _called(name: str) -> str:
    """A name called out: 'Red Alert!' (its own '!' or '?' kept)."""
    name = said_name(name).rstrip(" .,:;")
    return name if name[-1:] in "!?" else name + "!"


def countdown(hook, rows: list, ask: str, follow: str = FOLLOW) -> dict:
    """narrate()'s lines for a countdown edit (cc_edit_countdown.cut's screens).
    rows, #1 first: (name, what's said about it, most important first...). Each
    rank's line is "Number five: <name>! ..." (#1's just "<name>! ..."), with
    shorter wordings that drop what's said from the end."""
    hook = tuple(hook) if isinstance(hook, (list, tuple)) else (hook,)
    lines = {"hook": (f"{hook[0]} {WAIT}",) + hook, "build": BUILD, "outro": ways(ask, follow), "end": END}
    for rank, (name, *parts) in enumerate(rows, 1):
        head = _called(name) if rank == 1 else f"Number {RANK[rank - 1]}: {_called(name)}"
        lines[rank] = ways(head, *parts)
    return lines


def narrate(comp, lines: dict, voice: str = VOICE, speed: float | None = None, strict: bool = True) -> list:
    """Speak `lines` on the screens of `comp` (an edit, end card added):
    comp.voiceover = [(start, samples)]. Returns [(key, start, seconds)].
    A line can be a tuple of ways to say it, best first: the first that fits
    its screen is used. strict=False (the unattended builds) leaves out a line
    that can't fit instead of raising. comp.voice_left_out lists those, and
    comp.voice_said what was said: [{"screen", "at", "seconds", "text"}]."""
    tl = dict(getattr(comp, "timeline", {}) or {})
    if not tl:
        raise ValueError("this edit doesn't record its screens (comp.timeline)")
    base, top = speeds(voice)
    speed = speed or base
    content_end = tl["outro"][1]
    if comp.duration > content_end + 1:                       # the end card (cc_end_card: from content_end - .3)
        tl["end"] = (content_end - .3 + .35, comp.duration)
    order = sorted(((k, se) for k, se in tl.items() if lines.get(k)), key=lambda kv: kv[1][0])
    out, said, long, left, words = [], [], [], [], []
    for i, (key, (a_, b_)) in enumerate(order):
        start = a_ + (LEAD if key != "end" else 0)
        stop = (order[i + 1][1][0] if i + 1 < len(order) else comp.duration) - GAP
        room = stop - start
        wordings = lines[key] if isinstance(lines[key], (list, tuple)) else (lines[key],)
        for j, text in enumerate(wordings):
            spelled = V.check_spoken(text)
            if spelled:                                       # can't happen: spoken() says the code as a word
                log(f"::error::narration: {spelled[0]}; that wording isn't used")
                audio, sp = np.zeros(int((room + 1) * VSR)), speed
                continue
            sp = speed
            audio = _say(text, voice, sp)
            if len(audio) / VSR > room:
                # a touch faster is fine; the voice's top speed is kept for the last (shortest) wording:
                # a shorter line at its own pace sounds better than a long one rushed
                limit = top if j == len(wordings) - 1 else min(top, speed * HURRY)
                sp = min(limit, speed * (len(audio) / VSR) / room * 1.03)
                audio = _say(text, voice, sp)
            if len(audio) / VSR <= room:
                break
        if len(audio) / VSR > room:
            if key in OPTIONAL or not strict:    # the drum roll can go unsaid
                log(f"  voice {key!s:>5} left out: {len(audio) / VSR:.1f}s on a {room:.1f}s screen: {text}")
                left.append(key)
                continue
            long.append(f"the {key!r} line runs {len(audio) / VSR:.1f}s on a {room:.1f}s screen: {text!r}")
            continue
        out.append((start, audio))
        said.append((key, round(start, 2), round(len(audio) / VSR, 2)))
        words.append({"screen": str(key), "at": round(start, 2), "seconds": round(len(audio) / VSR, 2),
                      "text": V.spoken(text)})
        log(f"  voice {key!s:>5} {start:6.2f}s {len(audio) / VSR:4.1f}s of {room:4.1f}s  x{sp:.2f}  {text}")
    if long:
        raise ValueError("; ".join(long))
    comp.voiceover = out
    comp.voice = voice                  # which narrator, what it said and what had to be left out: for the manifest
    comp.voice_said = words
    comp.voice_left_out = left
    return said


# ------------------------------------------------------------------ the sound

_eq, _compress = V.eq, V.compress


def _resample(x: np.ndarray, sr_in: int, sr_out: int) -> np.ndarray:
    m = int(round(len(x) * sr_out / sr_in))
    spec = np.fft.rfft(x)
    out = np.zeros(m // 2 + 1, dtype=complex)
    k = min(len(spec), len(out))
    out[:k] = spec[:k]
    return np.fft.irfft(out, m) * (m / len(x))


def _voice_track(comp, sr: int) -> np.ndarray:
    """comp.voiceover as one mono track at `sr`, with the narrator's sound (eq,
    compressor) at VOICE_LUFS."""
    import cc_audio as A
    n = int(comp.duration * sr)
    v24 = np.zeros(int(comp.duration * VSR) + VSR)
    for start, audio in comp.voiceover:
        a = int(start * VSR)
        seg = audio[:max(0, len(v24) - a)]
        v24[a:a + len(seg)] += seg
    v24 = _compress(_eq(v24, VSR), VSR)
    voice = _resample(v24, VSR, sr)[:n]
    if len(voice) < n:
        voice = np.pad(voice, (0, n - len(voice)))
    return voice * 10 ** ((VOICE_LUFS - A.loudness(voice)) / 20)


def voiced_parts(comp, seed: int) -> tuple:
    """(music, effects, voice) as they go into a narrated edit's mix, before
    the mix is brought to the edits' loudness: the music and the effects
    already set down under the voice (_duck). For voiced_mix, and for checking
    how far under the voice the music sits."""
    import cc_audio as A
    n = int(comp.duration * A.SR)
    fit = lambda x: x[:n] if len(x) >= n else np.pad(x, ((0, n - len(x)), (0, 0)))      # noqa: E731
    music, fx = (fit(x) for x in A.stems(comp.duration, comp.cues, comp.music, seed))
    voice = _voice_track(comp, A.SR)
    down = _duck(voice, A.SR)
    level = lambda under, gap: 10 ** (-(gap + (under - gap) * down) / 20)                # noqa: E731
    return (music * level(MUSIC_UNDER_DB, MUSIC_GAP_DB)[:, None], fx * level(FX_UNDER_DB, FX_GAP_DB)[:, None],
            voice)


def voiced_mix(comp, seed: int) -> np.ndarray:
    """The edit's track and effects (cc_audio.stems), set down under the voice,
    and the voice on top; the whole at the edits' loudness."""
    import cc_audio as A
    music, fx, voice = voiced_parts(comp, seed)
    out = music + fx + voice[:, None]
    out *= 10 ** ((A.LUFS - A.loudness(out)) / 20)
    return A.limit(out, .84)


def _duck(voice: np.ndarray, sr: int, fr: int = 100) -> np.ndarray:
    """How far down the music is under `voice`, 0 (a gap) to 1 (she's
    talking), per sample: down from DUCK_PRE before each line, held through
    gaps shorter than DUCK_HOLD, back up over DUCK_RELEASE once there's a
    longer one -- a ducker, worked out on a 10 ms grid."""
    hop = sr // fr
    nf = -(-len(voice) // hop)
    pad = np.zeros(nf * hop)
    pad[:len(voice)] = voice
    on = np.sqrt((pad.reshape(nf, hop) ** 2).mean(axis=1)) > 10 ** (-45 / 20)
    pre, hold = int(DUCK_PRE * fr), int(DUCK_HOLD * fr)
    # down at frame i when the voice speaks anywhere in [i - hold, i + pre]
    near = np.convolve(on.astype(float), np.ones(hold + pre + 1))[pre:pre + nf] > 0
    first = np.argmax(on) if on.any() else nf
    if first < .5 * fr:                       # a line right at the start: down from frame 0
        near[:first] = True
    target = near.astype(float)
    att, rel = 1 - np.exp(-1 / (DUCK_ATTACK * fr)), 1 - np.exp(-1 / (DUCK_RELEASE * fr))
    down, cur = np.empty(nf), target[0]
    for i in range(nf):
        cur += (target[i] - cur) * (att if target[i] > cur else rel)
        down[i] = cur
    return np.interp(np.arange(len(voice)) / sr, (np.arange(nf) + .5) / fr, down)
