# House style (learned from a reference short the user likes)

Measured from a 140 s viral Roblox-story short ("We Can't Turn Around"). Follow this for every short unless the user
asks otherwise. It is a style guide, not content to copy: never reuse that video's story, world or characters.

## Script
- **Open on the world's rule, in the first sentence, with no intro.** "All of us walk backward for life." Second sentence
  gives the danger: "It can't move while we're looking at it." Hook is in the first 2 s.
- **First person ("I", "we"), past tense, short declarative sentences: 3-8 words.** One fact per sentence.
  Calm, matter-of-fact tone about something insane. Fragments are fine ("Last row, farthest from it.").
- Shape: rule (0-10 s) -> how people live with it, 4-6 quick world details (10-40 s) -> the narrator's role and
  partner (40-60 s) -> something breaks the rule (middle) -> escalation -> quiet, sad twist -> last line calls back
  the title ("I can't turn around.").
- **Length 80-120 s (the user's standard).** Pace **~4.4 words/s** (our Brian voice at +18% is ~4.3-4.7, matches).
- Loudness -14 LUFS (post already does this).

## Captions
- **One word at a time** (each on screen ~0.2 s), **bright yellow fill (#FFE81A), thick black outline**, rounded bold
  font (Lilita One fits), centered, at **~74% of the frame height** (lower-middle, below the faces).
- Size ~5% of frame height; key words (`keys`) one step bigger.

## Camera (the biggest difference from a default kit short)
- **The camera never stands still.** Every shot has motion: slow push, drift, crane, orbit. Only ~7% of frames are still.
- **Hold shots longer: 3-5 s, 2-3 sentences per shot** (user preference, 2026-11-30: one transition per line felt
  like too many). The camera keeps moving inside the shot (push in to a close-up, drift, creep) instead of cutting.
- **Transitions are rare and varied.** Plain cuts inside one place; an effect only when the place changes or on a
  big beat, rotating whip-pan -> zoom punch -> vertical whip -> zoom-out, white flash on lightning, fade to black
  on time skips. Whooshes are quiet, under the voice.
- **Keep it close** (user preference, 2026-11-30: far shots lose interest): faces and bodies big in frame; at most
  ~25 % of the runtime in wide shots. Inside a shot the camera glides closer on each new sentence.
- Characters move at a real pace in long shots (walks arrive and they turn to camera; acting gestures on each sentence).
- Use **punch-ins** (`punchAt`) on a key word inside a long shot instead of cutting to a close-up.
- Framing mix (share of shots): extreme close-ups of faces filling the frame ~30% (`ecu`/`cu`), low/worm angles
  looking up at big things ~15% (`worm`/`low`), top-down / high over crowds ~15% (`top`/`high`), ground-level and
  insert shots of details (feet, shadows, objects) ~15% (`ground`/`ins`), over-the-shoulder and two-shots ~15%
  (`ots`/`two`), very wide scale shots ~10% (`ews`).
- **Scale is the spectacle:** tiny characters against something huge (giant, wall, cliff), and big crowds.
- Shallow depth of field on close-ups; sky and light shift with the mood (blue day -> purple dusk at the climax).

## Acting
- Faces carry the story: worried / sad / shocked expressions held on extreme close-ups, tears at the sad end.
- Bodies mostly stand, walk or hold still; small reactions. Characters are classic blocky avatars with bold hair.

## Branding
No Beta Version branding: leave `brand` unset (default off).

## How to apply with the kit today
- `cam` per shot: rotate `ecu`/`cu` -> `worm`/`low` -> `top`/`high` -> `ins`/`ground` -> `ots`/`two` -> `ews`,
  never the same twice in a row. Use `move='creep'`/`'drift'`/`'push'` on every shot (never `'lock'`).
- Write one `S(...)` per 2-3 sentences (a shot of 3-5 s); text = those sentences. Keep sentences 3-8 words.
  A single sentence gets its own shot only for a shock or a punchline.
- `mood`: start 'sunny', go to dusk/night lighting for the climax.
- Built in (on by default): **automatic transitions** (post step: effects on place changes only, quiet whoosh) and
  **yellow one-word captions** at 74% height. Pick one with a shot's `cut`: `'cut'` plain, `'whip'`, `'whip_v'`,
  `'zoom'`, `'zoom_out'`, `'flash'`, `'fade'` (a time skip: "the next morning").
- Not in the kit yet (ask before building): crowd fill, giant-scale creatures.
