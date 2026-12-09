# How the videos get posted, automatically

**Nothing to set up. It runs by itself every day, and posts by itself, for years.**

From **October 1, 2026**: **5 short videos every day** (TikTok, YouTube Shorts, Facebook
Reels, Instagram Reels, and the two shop videos on **Threads** too) and, from **September
30, 2026**, **1 long video every weekday** on YouTube — all in the edit style picked on
2026-09-28: real music cut to the beat, big app-style captions, a camera that moves with the
music, each cosmetic on its tile over a blurred copy of itself, and **USE CODE: BAD** on
screen the whole time.

---

## Every day: 5 short videos

**Right after the shop resets (7 PM Central now, 6 PM after Nov 1)** the nightly build
makes the next day's five from fresh data and puts them online in the video bucket (folder
`shop-YYYY-MM-DD`).
**The same evening, about two hours after the reset (9:10 PM Central now, 8:10 PM after
Nov 1)**, the posting job schedules them in Metricool for brand **7066444** (`usecodebad`),
so the whole next day is queued the night before. At **6:53 AM Central** it runs again as a
backup and adds anything the evening run missed. They **post by themselves**:

| Time (Central) | What it is |
|---|---|
| 8:00 AM | **A countdown from the shop's history**, rotating: Most Common · Rarest · Gone the Longest (skins, pickaxes, emotes, back blings, gliders) |
| 11:00 AM | **Today's shop** — Shop Recap (or OG Check / Last Chance on a thin day). *Also on Threads* |
| 1:00 PM | **Another look at today's shop** — OG Check or Last Chance, else a countdown |
| 4:00 PM | **Back in the Shop After N Days** (else OG Check · Last Chance · Guess the Price). *Also on Threads* |
| 7:00 PM | **A countdown from the shop's history** (as at 8 AM, a different one) |

(The quizzes, On This Day and the throwbacks left the lineup on October 30, 2026, at the
owner's request.)

Both shop videos post before the shop resets, so none ever shows items that are gone. The
7 PM video isn't about the day's shop.

**Every video is narrated (since December 9, 2026).** The owner picked the channel's voice
on December 8 from the voice lineups: an energetic, anime-style female voice ("cute" in
`scripts/cc_voice.py`; the setting is `"voice"` in `creator-code/lineup.json`, and `""`
turns the narrator off). It says a line on each screen: the opening, every item with its
number, "and number one?", the question, "follow for the Item Shop every day", and, as the
end card types the code in, the code line: "Buying something? Use code bad in the Item
Shop! I'm an Epic partner." (four wordings, taken in turn through the day). The code is
always said as the word "bad", never spelled out. Each format writes its own lines from the
same data as its captions (`Video.narration`), a line that can't fit its screen is said
faster or in a shorter wording, and nothing is ever talked over. The voice is free and runs
on the build machine (Kokoro, open source): no account, no paid service. No AI labels, as
on every post (see RULES.md).

**Quicker, with the voice in front (since the December 9 posts).** The owner watched the
first narrated video and asked for three things:

- **A quicker voice.** She talks about a quarter faster, about 260 words a minute, at the
  same pitch (`"tempo"` and `"speed"` in `scripts/cc_voice.py`). She is played faster, not
  made to talk faster: the voice model starts dropping words above its own pace, and played
  faster every word is still heard (checked with speech recognition).
- **No music in the voice's way.** While she talks the music is a faint bed about 24 dB
  under her (it used to be 12) and stays there through the short gaps between her lines.
  It only comes part of the way back where she says nothing for over a second
  (`MUSIC_UNDER_DB` in `scripts/cc_voiceover.py`). The check below hears every line as
  well over the music as without it.
- **Quicker videos.** Every screen is timed to her line: a countdown item gets about 6.5
  seconds (it was 10), a shop item about 4 (it was 5 to 6). The videos are still 62 seconds
  or more, because the posting job only schedules a video of at least a minute (TikTok's
  one-minute bar), so a quicker video shows more: countdowns count down **7 or 8** items
  (5 before), Back After shows up to 8 comebacks of 90 days or more, and the shop recap
  shows **9 to 12** offers (7 or 8 before). A day without enough items gets longer screens,
  as before. To make them shorter than a minute instead, the posting job's rule has to
  change too (`creator-code/ROUTINE_PROMPT.md`, step 3b).

To check a day by ear, `python3 scripts/cc_voice_qa.py shop-YYYY-MM-DD` listens to that
day's finished videos (free speech recognition on the machine) and says, video by video,
whether the narrator is on it, what was heard against what was written, and that the code
came out as a word. Each video's manifest entry lists what the narrator says and when
(`"voice"`, `"narration"`). `python3 scripts/cc_voice.py "any line" out.wav` says a line
in the channel's voice.

**Quality gate — a video is only published when all of these hold** (otherwise that slot
tries its next format, and if none passes it stays empty rather than posting something
worse):

- every frame keeps its text, cosmetics and the code clear of the apps' buttons,
  captions and headers (checked automatically, 4 times a second, on the real video)
- 62–90 seconds long (TikTok's one-minute bar, Facebook's 90-second Reel limit)
- it has its music, its words are postable (titles, hashtags, disclosure)
- the narrator never says the code as letters (checked on every line before it's spoken)
- every fact comes from Epic's item data or the Item Shop's own records

If the whole five-video build ever fails (say the emoji font can't be installed), that
day falls back to three classic shop videos instead of posting nothing. If the voice can't
be made one night (its model didn't download after three tries), the videos still post,
without it, and the night's status says so (`_status/nightly.json`, "problems"; each
video's `"voice"` in the manifest is empty).

## Until December 5: 3 Pirate Shop Access videos a day

The owner asked on November 11, 2026 for three extra videos a day about Pirate Shop Access
"until it gets removed from the shop". The nightly build makes them right after the five,
with the Michael voiceover, and adds them to the same folder and list, so the posting job
schedules them with the rest (no AI labels, as on every post):

| Time (Central) | What it is |
|---|---|
| 9:30 AM | **Today's 5 best grabs** — the priciest outfit, emote, pickaxe, glider and back bling in today's shop |
| 2:30 PM | **Today's best** skins, emotes, pickaxes, back blings or gliders & wraps, or what leaves tonight and tomorrow (rotating) |
| 8:00 PM | **Your odds so far** · **The countdown** · **The One Piece items to claim** (rotating, with that day's numbers) |

The last day is December 5, the One Piece items' last day in the shop (`END` in
`scripts/cc_edit_pirate.py`); a day whose shop has no One Piece items gets none. They only
say what the guides agree on: no bundle is ever called free, and nothing about Treasure
Hours (the outlets' numbers disagree).

## Fridays: 1 long video on YouTube (3:00 PM Central)

**One a week since November 20, 2026.** Until then there was one every weekday; the owner
asked for far fewer: 13 of the first 28 got 10 views or fewer, while the Shorts get
hundreds each. Friday's series did best (median 22 views, against 4–9 on the other days),
so Friday is the one that stays. The days are `long_days` in `creator-code/lineup.json`
(remove it to go back to every weekday); on the other days nothing is built, so the
posting job has nothing to schedule.

About 4–7 minutes (8–10 before December 9, 2026: the new narrator talks faster), 16:9,
narrated by the channel's voice (the same one as the shorts, at the same quick pace, with
the music as far under it; free and open source, made with Kokoro), with subtitles,
YouTube chapters, a custom thumbnail, a new public-domain music track about every minute,
a "use code BAD" moment before the top ten and the code-entry card at the end.

| Day | Series |
|---|---|
| **Friday** | **The rarest <Icon Series / Marvel / DC / Star Wars / Gaming Legends / a big set> skins** (the one that posts) |
| Monday *(paused)* | This Week in the Item Shop — last week's biggest comebacks |
| Tuesday *(paused)* | The 30 … — a countdown that rotates weekly: gone the longest · the rarest · the most common |
| Wednesday *(paused)* | <Season>: where are they now? — one season's shop skins, down to the rarest |
| Thursday *(paused)* | The 30 … — a second countdown |

Built every night by the nightly build (with the quiz day two weeks out, from that
morning's shop records), put in that night's `quiz-…` folder, and scheduled for 3 PM by
the same posting job, the evening before —
YouTube only. The same quality gate applies, with YouTube's frame: nothing under the
player's controls or title bar, 3–14.5 minutes, title/description/tags within YouTube's
limits, valid chapters, thumbnail under 2 MB. A topic that can't pass falls back to
another one.

**One thing only you can do:** verify the YouTube channel with a phone number
(YouTube Studio → Settings → Channel → Feature eligibility, or youtube.com/verify). Until
then YouTube ignores custom thumbnails (the video still posts, with a frame YouTube picks).

## Why it never runs out

- The quizzes, On This Day and the seasonal series come from a plan
  (`creator-code/quiz/plan.json`) that **extends itself** 180 days at a time before it
  runs out.
- Everything else is computed from each day's shop and the Item Shop's records, which grow
  every day, so the rotations keep producing new numbers.
- The music is a library of 102 public-domain (CC0) tracks by human producers, rotated so
  consecutive videos don't repeat; Halloween tracks only in October, Christmas ones only
  in December.

## Before the switch (until September 30)

Three shop videos a day from the nightly shop build, plus the quiz folders' quizzes, On
This Day and the seasonal videos (built two weeks ahead). Threads started on September 29
with the day's shop game and Last Chance; on September 30 it gets the 10 AM shop video and
the 1:30 PM game. Quiz posts were already queued in Metricool through October 11 when the
switch was made. From October 1, each morning the Routine first schedules the day's five new
videos and **then** sets that day's old queued quiz posts to **draft**, so no day gets more
than five — and if the new videos ever fail to build, the old ones still go out and the day
is never empty. The old posts are listed by their Metricool ids in
`creator-code/published/old-quiz-posts.json` (their folders never made it into the new
bucket), so the Routine retires exactly those and never mistakes one for a new video with
the same title.

---

## Every post includes

- **A cover on the first frame**: the title, the video's own items and **USE CODE: BAD**.
  TikTok uses a video's first frame as its cover when none is picked, so this is what
  shows on the profile grid. (Long videos get their own 1280x720 thumbnail.)
- **The full date with the year** ("September 23, 2026") in the titles, the description
  and on screen
- **A clean description**, same layout every time:

  ```
  ⚔️ THIS OR THAT — Fortnite Item Shop, September 23, 2026
  5 rounds, every item from today's shop. Pick A or B 👇

  1️⃣ ISuperSpeed 🆚 Aeronaut
  2️⃣ PAC-MAN's Gloves 🆚 Bow of the Vanquisher
  …

  💬 Comment your picks in order, like ABBAB

  💚 Creator Code: BAD · #EpicPartner

  #usecodebad #creatorcodebad #codebad #fortnite …
  ```

  Games never list prices in the description (they're the answers). If a description
  ever runs long, list lines drop from the end — the disclosure and hashtags never do.
- `#usecodebad #creatorcodebad #codebad` first in the hashtags, every time
- `#EpicPartner` on screen and in every description (the owner dropped the longer
  "I get a commission…" sentence on 2026-09-23)
- TikTok's **branded content** switch on (the rules require it for a creator code)
- On Facebook, each video goes out as a **Reel** (a normal video post if one is ever over
  90 seconds, Facebook's Reel limit)
- On Instagram, each video goes out as a **Reel** in its own post, because Instagram allows
  only **5 hashtags** (since December 2025) and #EpicPartner is one of them: the same
  description, with the hashtags cut to `#EpicPartner #usecodebad #creatorcodebad #codebad
  #fortnite`. So in Metricool's planner every video shows twice at the same time, and
  that's intended: don't tick Instagram on the main post, or Instagram gets it twice
- On **Threads** (added 2026-09-29), the two videos about today's shop go out in their own
  posts too, with a shorter copy because Threads allows only **500 characters**: the title
  lines, the first items of the list, the question, `#fortnite #usecodebad #creatorcodebad
  #codebad` (Threads makes the first hashtag, #fortnite, the post's topic), then
  `💚 Creator Code: BAD · #EpicPartner` and Epic's notice. No music credit there (the music is
  public domain and owes none). Quizzes, On This Day, the history videos and the long
  videos don't go to Threads
- Never the word "discount" — the code isn't one
- No "Made with AI" labels: TikTok's AI-generated flag, YouTube's "altered or synthetic
  content" flag and Instagram's "AI info" flag are all off on every post (checked on
  2026-09-29 across the whole queue), no caption mentions AI, and the files carry no AI
  metadata the apps could read. None of it is needed: the art is Epic's, the facts are the
  shop's records, and the long videos' narrator is a generic voice, not anyone real's

---

## Where it runs (since September 30, 2026)

GitHub no longer builds or hosts anything: its Actions and releases stopped working for
this account on September 29. Three pieces do the job now, all free:

| Piece | What it does | Where |
|---|---|---|
| **Video bucket** | Holds every video, cover and list. When a post is scheduled, Metricool copies its video through a signed link to that one file (the posting job gets a day's links with one command, `python3 scripts/cc_store.py links FOLDER`), valid for 6 hours: since October 1 it often can't fetch from the public link, which Cloudflare rate-limits | Cloudflare R2 (free tier): bucket `usecodebad-media`, public link `https://pub-3f1b6462fa8a4a69aeb545c6ece93d92.r2.dev` (for looking at things). Keeps each day's folder for 7 days (see below) |
| **Nightly build** | Makes the day's shorts and long video and uploads them, at 00:22, 03:22 and 06:22 UTC, right after the shop resets (7:22 PM, 10:22 PM and 1:22 AM Central; an hour earlier after November 1). Each run finishes what an earlier one couldn't | The Claude Code session *usecodebad · nightly build (automatic, keep)*, woken by the Routine *Nightly @usecodebad video build* |
| **Posting** | Writes the day's filming script and schedules what the nightly build made, in Metricool: the evening before at 02:10 UTC (9:10 PM Central; 8:10 PM after November 1), and again at 6:53 AM Central as a backup that adds only what's missing | The Claude Code session *usecodebad · daily posting (automatic, keep)*, woken by the Routines *usecodebad · evening posting (queues the next day)* and *usecodebad · morning posting backup (6:53 AM Central)* (since October 12, 2026; the old *usecodebad · daily posting 7 AM Central* is paused) |

Both sessions run in the **USECODEBAD** workspace with this project attached, so they
have the bucket's key and the project's own settings. **Keep both sessions: don't archive
or delete them.** The Routines wake them up; without them nothing runs.

The project's permission file, `.claude/settings.json` (added by the owner on September
30), lets them run exactly two commands without stopping to ask: the nightly build
(`python3 scripts/cc_nightly.py`) and the storage tool (`python3 scripts/cc_store.py`).
Keep it as it is.

The old jobs are paused, not deleted: the Cowork task *Daily @usecodebad script + shop
video* (it had no key and could no longer download the project) and the Routine *Nightly
@usecodebad video build (R2)*.

The workspace (**USECODEBAD**: cloud icon above the message box → hover
**USECODEBAD** → gear) needs two settings:

- **Environment variables:** only Code Bad's key, from the `usecodebad-pipelineR2` token:
  `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` (or the clearer
  `CODEBAD_R2_ACCESS_KEY_ID` and `CODEBAD_R2_SECRET_ACCESS_KEY`, which win when both pairs
  are there). They're secrets: they live only there. Code Bad reads no other storage
  variable: `R2_BUCKET`, `R2_PUBLIC_URL`, `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID` and
  `R2_SECRET_ACCESS_KEY` are ignored, so another project's settings in the same workspace
  can never point it at another bucket. (Since September 30, 2026; `python3
  scripts/cc_store.py where` shows what it uses.)
- **Network access:** **Custom**, with the default list included, plus `fortnite-api.com`
  (the item pictures), `*.r2.cloudflarestorage.com` (uploading to the bucket), `*.r2.dev`
  (the bucket's public link), `archive.org` and `*.archive.org` (the music library).

The bucket's name, account and public link aren't secrets; they're in
`creator-code/storage.json`.

**The bucket stays inside the free 10 GB by itself.** Each day adds about 0.24 GB, so on
September 30, 2026 the owner added two lifecycle rules in Cloudflare (R2 → `usecodebad-media`
→ Settings → Object Lifecycle Rules): **Delete old shop videos** (prefix `shop-`) and
**Delete old long videos** (prefix `quiz-`), each deleting files 7 days after upload. Nothing
is lost: every video is scheduled within hours of being made, and Metricool plays each post
from its own copy, made when it was scheduled. The music (`music-library/`), the item data
(`cosmetics-data/`) and the status note (`_status/`) don't start with those names, so the
rules never touch them. The third rule there, *Default Multipart Abort Rule*, is
Cloudflare's own: it only clears half-finished uploads. Leave all three as they are.

## Check on it

- **Last night's build:** open `https://pub-3f1b6462fa8a4a69aeb545c6ece93d92.r2.dev/_status/nightly.json`. `"ok": true` with a count per
  folder under `"published"` means it worked. Otherwise `"problems"` says why in plain
  words, and `"log"` links the full log.
- **A day's videos** (the last 7 days): open `https://pub-3f1b6462fa8a4a69aeb545c6ece93d92.r2.dev/shop-YYYY-MM-DD/manifest.json` (the date in UTC). It lists
  the videos with their links, times and captions. Each video's `-qa.jpg` quick-look sheet
  sits beside it.
- **Build again now:** ask Claude to run the nightly build Routine. It skips anything
  that's already published.

To see a long video without posting it, ask Claude for a sample. It's rendered and sent
to you, and nothing schedules it.

---

## Draft or live?

**Live.** On 2026-09-23 the owner asked for posts to go out automatically, with no
approval step. Because nobody looks at a video before it's public, the Routine only
schedules a video when all of these hold, and skips it otherwise:

- the manifest exists and is for **that day's** shop
- the video is in the bucket, it's at least 60 seconds long, and its caption carries
  `#EpicPartner` and `#usecodebad`
- its time hasn't passed, and a video about the shop posts before the shop resets
- it isn't already scheduled (checked by title)
- a long video: its video and thumbnail are in the bucket, it's 3–14.5 minutes, its YouTube title is
  within 100 characters and its description carries `#EpicPartner` and `#usecodebad`;
  it goes to YouTube only
- a Threads post: only for the two videos the build marks for Threads, and only when its
  copy fits in 500 characters with `#EpicPartner` and `#usecodebad` in it

Each run also reports any of the previous day's posts that didn't go out. To go back to
drafts, say so and the Routine's `draft` setting flips back to `true`.

---

## If something breaks

| Symptom | What it means |
|---|---|
| The Cosmetics data run fails | Nothing stops: every video already planned still builds. Only extending the plan needs it; it retries next Monday |
| Build step says "Shop source still shows …" | Neither shop source had the new day yet. Each run waits 50 min before giving up, on purpose, so it never posts yesterday's shop, and the nightly build tries again at 03:22 and 06:22 UTC (the last about 1:22 AM Central). Nothing to do unless every try fails. |
| Fewer than 5 videos | A slot had no format that passed the quality gate that day (rare: each slot has several fallbacks). |
| Only 3 videos, in the old look | The five-video build failed as a whole that night, so it fell back to the classic three. The run's log names why |
| No long video on a weekday | Its build didn't pass the gate or the nightly build failed. The status note (Check on it, above) says why; the Routine's summary says which day is missing |
| No folder for the day | The nightly build didn't finish. The status note's `"problems"` says why; send it to me |
| Status note: "fortnite-api.com isn't reachable" | The workspace's network access is missing `fortnite-api.com`, so nothing was built (videos without pictures never go out). Add it back (Where it runs, above) |
| Status note: `"can_push"` isn't `"yes"` | The nightly build couldn't save its copy of the day's list into the project. Posting still works (the posting job reads the bucket itself), but send it to me |
| Nothing ran at all (no status note from last night, no posts, no script) | One of the two sessions marked *(automatic, keep)* was archived or deleted, or its Routine was paused. Tell me and I'll set it up again |
| Nothing scheduled in Metricool | The day's folder wasn't there for the evening run or the 6:53 AM backup; the Routine skips rather than guessing |
| Tomorrow's posts aren't in Metricool by bedtime | The evening run found the day's folder not built yet (the nightly build retries at 03:22 and 06:22 UTC), or it stopped. The 6:53 AM backup schedules whatever is missing before the first post at 8 AM |
| The day's script is in the project but no new videos were scheduled, and the posting session says the link step was blocked | The job couldn't get the signed links Metricool needs (this happened October 4–6, 2026; only older queued posts went out). Since October 7 it gets each folder's links with one plain command that the permission file allows. If it happens again, tell me: I'll schedule that day by hand and find what changed |
| You get "Allow Claude to use Create Scheduled Post?" (or Update / Get Scheduled Posts) | The Metricool connector is set to ask before those actions, which also stops the posting job, since nobody is there to tap Allow (this was why posts waited for a tap until October 12, 2026). Set them to always allowed: open https://claude.ai/customize/connectors, choose Metricool, and under its tool permissions allow Create Scheduled Post, Update Scheduled Post and Get Scheduled Posts |
| A video is missing and the Routine's summary says "Failed to normalize media" | Metricool couldn't copy the video. The Routine already tried a second fresh link; if it keeps happening, send it to me (on October 1 the cause was Metricool being unable to reach the bucket's public link) |
| A post shows an error in Metricool | TikTok or YouTube refused it; the next posting run's summary names it |
| A video went to TikTok and YouTube but not Facebook | Facebook refused it, or the Page came unlinked in Metricool. The Routine posts to the other two anyway and names the error; if it says the Page is disconnected, reconnect it in Metricool |
| A shop video is everywhere except Threads | Threads refused it, or the Threads account came unlinked in Metricool. Nothing else is affected; the next posting run's summary names the error. If it says Threads is disconnected, reconnect it in Metricool |
