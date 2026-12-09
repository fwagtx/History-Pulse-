# Creator Code BAD — Operating Rules

## ⛔ ACCOUNT ISOLATION — read this first

This project touches **@usecodebad ONLY**.

- Metricool brand ID **7066444** — TikTok `usecodebad`, YouTube `UCA9fkJZbLeR5uXTU82Ur74Q`
- Every scheduled post, every analytics call, every account action uses that brand id and no other.
- The account holder has a separate, unrelated venture in the same Metricool account. **Never read
  it, never write to it, never schedule to it, never reference it.** If a task seems to call for
  it, stop and ask instead.
- Before any post is scheduled, confirm the brand id is 7066444. If it is not, do not proceed.

This is not a preference. Treat it as a hard boundary.

These are the guardrails the scripts in `scripts/cc_*.py` are built against. They exist because
**the code is the asset.** A revoked code earns $0 permanently, which is strictly worse than a
slower compliant ramp. Don't trade the asset for a short-term spike.

Epic's Support-A-Creator Terms prohibit **spam, scams, and deceptive practices**, and require
**disclosure** of your commercial relationship with Epic.

---

## Green — automate freely

These touch only channels you own, or your own content.

| Action | Notes |
|---|---|
| Auto-generate unlimited content (cards, Shorts, captions, pages) | Production is never the problem |
| Auto-publish to **your own** YouTube / TikTok / IG / Threads / X / Telegram | Your channels, your rules |
| Auto-post to **your own** Discord server and subreddit | Ownership is the distinction |
| Auto-rebuild your own website | GitHub Pages, daily |
| Re-entry reminders to people who **opted in** | The highest-ROI system you have |
| Show the code on every asset you make | Overlays, bios, outros, pinned comments |
| Alert your own channels during 2x/3x boost windows | Free multiplier |
| Run giveaways with clear, honest rules | Keep entry genuinely voluntary |

## Red — never automate, never do

These are the ones that get codes revoked and accounts banned.

| Action | Why not |
|---|---|
| Mass DMs on any platform | Textbook spam; ban on both platform and SAC |
| Comment-spam under other people's videos | Same, and it's the most-reported behaviour there is |
| Posting into Discords/subreddits **you don't own** | Not your space; mods report it, Epic acts on it |
| Bot accounts, sockpuppets, purchased engagement | Deceptive practice; also destroys your analytics |
| Claiming the code is free / gives the buyer a discount | **It does not.** That's a deceptive claim |
| Implying Epic endorses you | False affiliation |
| Hiding the commercial relationship | Epic requires disclosure; so does consumer law in most places |
| Entering your own code on your own purchases | Self-referral |
| Scraping/automating behind a login or against a ToS | Separate legal problem |

## Amber — human judgement required, keep the volume low

- **Creator co-promos** — fine when it's a real relationship, spam when it's a mass template.
- **Answering "what's a good creator code?" threads** — fine occasionally as a genuine
  participant, spam if you automate it or do it constantly.
- **Paid ads** — allowed but costs money, so it's out of scope for this free-tier build.

---

## Mandatory disclosure

Every promotional post needs it: **#EpicPartner**, on screen and in the description. The
generators (`scripts/cc_formats.py`, `scripts/cc_quiz.py`) end every description with
`💚 Creator Code: BAD · #EpicPartner` and keep #EpicPartner on screen for the whole video —
don't strip either out. TikTok posts also carry TikTok's branded-content label.

On 2026-09-23 the owner dropped the longer "I get a commission from purchases made with code
BAD" sentence from the posts (screen and descriptions), and the "costs you nothing extra" line
from everything: videos, descriptions, filmed scripts and pinned comments. Never use either,
or a reworded version of them.

In a filmed script, a short spoken form works: "Use code BAD in the Item Shop — I'm an Epic
partner." The narrator says it as each video's end card types the code in, after a few
words of lead-in ("Buying something? Use code bad in the Item Shop! I'm an Epic partner.").

**The code is said as a word.** On 2026-12-08 the owner asked: "When saying our code don't
say the letters B.A.D. Actually say the word Bad." A text-to-speech voice spells capitals
out, so everything the narrator is given goes through `cc_voice.spoken()`, which turns the
code into the word "bad" whatever the script wrote; the on-screen text keeps **BAD**. Never
write a line that spells it ("B-A-D", "bee ay dee").

It is **not a discount**. Never imply otherwise.

## No "made with AI" labels

On 2026-09-29 the owner asked for no "Made with AI"-type labels on any post. On 2026-11-09
they said it again, for good: "turn those labels off and never use it" (the voiced Pirate
Shop Access shorts had been scheduled with the labels on; they were turned off that day).
Keep every platform's AI flag off when scheduling, on every post, voiced or not: TikTok
`isAigc: false`, YouTube `isAiGeneratedContent: false` (Shorts and long videos), Instagram
`isAiGenerated: false` (Metricool has no such flag for Facebook or Threads). Never add AI
wording to a caption, title or description, and never embed AI/"Content Credentials"
metadata in a video or thumbnail.

That is accurate, not a dodge: every picture is Epic's own item art and our own graphics,
every fact comes from the shop records, and the narrator is a generic text-to-speech voice,
not an imitation of any real person, over graphics. Since 2026-12-09 that is the channel's
own voice on every video, shorts and long: "cute", the anime-style voice the owner picked
on 2026-12-08, made in `scripts/cc_voice.py` from Kokoro's stock voices (a blend of two of
them, a third one's way of talking, raised in pitch). Before it: Kokoro's `am_michael` on
the long videos and the Pirate Shop Access shorts. The platforms' labels are for realistic
AI-made people, real people's voices and made-up scenes. So never use a cloned or real
person's voice (the channel's voice is never tuned to copy a real person or another
creator's narrator), or AI-generated footage or people: those would need the label, and
the owner wants none.

## The voice comes first

The owner, 2026-12-09, after the first narrated video: "Make sure to remove any background
music that interferes with the voice", and "I need you to make the voice quicker please
along with the videos if possible".

- **Music never competes with the narrator.** While she talks it sits about 24 dB under her
  and doesn't swell back between her lines (`scripts/cc_voiceover.py`). Don't raise it, and
  don't add a track or an effect that talks over her. `python3 scripts/cc_voice_qa.py`
  hears each line in the finished video; a line that is harder to hear over the music than
  without it is a bug.
- **The voice is quick**, about 260 words a minute (`scripts/cc_voice.py`). Don't slow it
  down, or speed it up by making the model talk faster: above its own pace it drops words.
- **No dead air.** A screen lasts about as long as its line. The shorts still run a minute
  or more (the posting job schedules nothing shorter; TikTok's one-minute bar), so a
  quicker video shows more items, never the same five for longer.

---

## If something goes wrong

- **Code stops attributing** → check the creator portal first; supporters' codes silently expire
  at 14 days, so a drop is usually expiry, not a ban.
- **Warning from Epic** → stop the relevant automation immediately, keep the rest running.
- **Platform strike** → that channel's automation pauses until resolved; don't migrate the same
  behaviour to another platform.
