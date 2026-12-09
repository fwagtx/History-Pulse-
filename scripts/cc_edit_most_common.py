"""
MOST COMMON, as an edit: the skins that have been in the Item Shop the most
times, counted down on the countdown edit (cc_edit_countdown, which began as
this format's own cut) to a real track, the way a fan account cuts it in an
app -- the same data and truth rules as cc_fmt_most_common.

    build(ctx, kind="outfit", since=None)

  hook    frame 0 is the cover: "the most common skins in fortnite 😭" over
          them on their tiles; half-way through "wait for #1 👀"
  items   #N to #2, cut on the beat: the rank, the name, the count rolling up
          on the beat and landing with a hit, then (where the screen has the
          time) the facts (first time in the shop, last seen) and one line
          about it
  #1      "and #1 is..." over its silhouette with a riser, then the drop:
          flash, hit, shake, the reveal
  outro   all of them lined up with their counts, "how many of these do you
          own? 👇", USE CODE: BAD
Five to eight of them, as many as the day's track takes at the narrator's pace
(cc_edit_countdown.timing_for).
Every number is cc_fmt_most_common's: times in the shop (consecutive days
count once), first time in the shop (only from 2018, when the records can
vouch for it), last seen, all up to ctx.day.
"""

import random
from datetime import date

import cc_edit_countdown as CD
import cc_rarity as R
import cc_voiceover as VO
from cc_fmt_most_common import KINDS, _period, _pick, _ranked
from cc_fmt_rarity import history
from cc_formats import Ctx, Video, _caption, _hashtags, num

COUNT = CD.MAX_N                # as many as a countdown takes (CD.timing_for picks how many of them it shows)
LEAST = 5                       # fewer than this: not a countdown


def _day(d: date) -> str:
    return f"{d:%b} {d.day}, {d.year}".lower()


def _ago(last: date, day: date) -> str:
    n = (day - last).days
    if n <= 0:
        return "today"
    if n == 1:
        return "yesterday"
    return f"{n} days ago" if n < 100 else _day(last)


def _fit(text: str, width: float, size: float, lo: float = 34) -> float:
    """A font size at which `text` (TikTok Sans 800, about .56 em a letter)
    fits `width`."""
    return max(lo, min(size, width / max(1, len(text) * .56)))


def _every(r: dict, day: date) -> str:
    """How often, on average, it has come back: "about once a month"."""
    first = r["first"] or R.RECORDS_START
    per = (day - first).days / max(1, r["times"])
    if per < 10:
        return f"about once every {max(1, round(per))} days"
    if per < 45:
        weeks = round(per / 7)
        return "about once a month" if 26 <= per <= 35 else f"about once every {weeks} weeks"
    return f"about once every {round(per / 30.4)} months"


def _react(r: dict, rank: int, rows: list, day: date, rnd) -> str:
    """One line about the item, true to the data."""
    last_days = (day - r["last"]).days
    lines = [f"that's {_every(r, day)} 👀"]
    if last_days <= 21:
        lines.append(f"and it was just in the shop {_ago(r['last'], day)} 👀" if last_days > 1
                     else f"and it's in the shop {'today' if last_days == 0 else 'since yesterday'} 👀")
    if rank == 1:
        return "tied for the most in fortnite 🤝" if r.get("tied") else "no skin has been in the shop more 👑"
    if r.get("tied"):
        other = next((o for o in rows if o is not r and o["times"] == r["times"]), None)
        if other:
            return f"tied with {other['item']['name']} on {r['times']} 🤝"
    return lines[rnd.randrange(len(lines))]


def build(ctx: Ctx, kind: str = "outfit", since: int | None = None, **_):
    if kind not in KINDS:
        return None
    hist = history()
    period = _period(int(since) if since else None, ctx.day)
    ranked = _ranked(hist, ctx.day, kind, period["start"])
    # as many as a countdown takes, down to five: _pick wants every one of them to have art
    rows = next((r for r in (_pick(ctx, ranked, c) for c in range(COUNT, LEAST - 1, -1)) if r), None)
    rows = [r for r in rows or [] if r["times"] >= 2]             # "most common": in the shop twice at least
    if len(rows) < LEAST:
        return None
    timing = CD.timing_for(ctx, "most_common", len(rows), LEAST)      # the track, and how many of them it shows
    if timing is None:
        return None
    rows = rows[:timing.n]
    word, cap, one = KINDS[kind]
    rnd = random.Random(ctx.seed * 7 + 1)
    reacts = {rank: _react(r, rank, rows, ctx.day, rnd) for rank, r in reversed(list(enumerate(rows, 1)))}
    entries = []
    for rank, r in enumerate(rows, 1):
        fact1 = f"first time in the shop: {_day(r['first'])}" if r["first"] else "in the shop since 2017"
        entries.append(CD.Entry(
            r["item"], CD.Stat("in the item shop", int(r["times"]), "times"),
            [fact1, f"last seen: {_ago(r['last'], ctx.day)}"], reacts[rank],
            tag="tied" if r.get("tied") and rank > 1 else "", label=f"{r['times']}x"))
    title = (f"the most common {cap} in fortnite 😭" if not period["start"] else
             f"the most common {cap} in fortnite {period['short'].lower()} 😭")
    comp = CD.cut(ctx, entries, timing=timing, salt="most_common", title=title,
                  sub="ranked by times in the item shop 🛒", tease="the most times in the item shop 👀",
                  ask="how many of these do you own? 👇", crown="👑")
    if comp is None:
        return None

    # ------------------------------------------------------------ what the narrator says
    span = VO.said_text(period["short"].lower()).rstrip(".")          # "", "this year", "since twenty twenty-five"
    span = f" {span[0].lower()}{span[1:]}" if span else ""
    said = []
    for rank, r in enumerate(rows, 1):
        count = f"In the Item Shop {VO.said_num(r['times'])} times{span}."
        ago = (ctx.day - r["last"]).days
        seen = ("And it's in the shop today!" if ago <= 0 else "Last seen yesterday." if ago == 1 else
                f"Last seen {VO.said_num(ago)} days ago." if ago < 100 else f"Last seen {VO.said_day(r['last'], True)}.")
        top = (f"Tied for the most in Fortnite{span}." if r.get("tied") else f"No {one} has been in the shop more{span}!")
        said.append((r["item"]["name"], count, top if rank == 1 else seen))
    narration = VO.countdown((f"The most common {cap} in Fortnite{span}!", f"Fortnite's most common {cap}!"), said,
                             "How many of these do you own?")

    # ------------------------------------------------------------ the post
    top = rows[0]
    per = period["cap"]
    title_kind = cap.title() if kind != "backpack" else "Back Blings"
    body = "\n".join(
        f"{num(i)} {r['item']['name']} · in the Item Shop {r['times']:,} times{per}"
        f" · last seen {r['last']:%b %-d, %Y}" for i, r in enumerate(rows, 1))
    ties = any(r.get("tied") for r in rows)
    how = ("Ranked by separate times in the Item Shop (consecutive days count once"
           + ("; ties go to more days in the shop" if ties else "") + ") 👇")
    when = f"as of {ctx.day_label}" if not period["start"] else f"{period['start']:%b %-d, %Y} – {ctx.day:%b %-d, %Y}"
    head = (f"🔁 The most common {cap} in Fortnite {period['short'].lower() or ''}".rstrip()
            + f" — the {cap} that have been in the Item Shop the most times, {when}\n{how}")
    tags = _hashtags("mostcommonskins" if kind == "outfit" else f"fortnite{cap.replace(' ', '')}",
                     "fortniteskins", top["item"]["name"])
    span = f" {period['short'].title()}" if period["start"] else ""
    music = comp.music or {}
    credit = (f"\n🎵 {music['title']} by {music['artist']} (public domain, CC0)" if music.get("artist") else "")
    return Video(
        f"edit_most_common_{kind}{'_' + str(since) if since else ''}", comp,
        title=f"The Most Common Fortnite {title_kind}{span} — Item Shop History, {ctx.day_label}",
        yt_title=f"The Most Common Fortnite {title_kind}{span}: #1 Was in the Item Shop {top['times']:,} Times #shorts",
        caption=_caption(head + credit, body, "How many of these do you own?", tags),
        hashtags=tags, narration=narration)
