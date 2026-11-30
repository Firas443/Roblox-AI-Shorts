---
name: beta-version-blox-studio
description: Make a short vertical (9:16, 30 fps) animated video with blocky Roblox-style 3D characters in Blender, from an idea or the user's own script, using the Beta Version Blox Studio kit. Use whenever the user asks for a blocky / Roblox-style animation, a "blox" short, or names Blox Studio, even if they only give a one-line idea.
---

# Beta Version Blox Studio

You turn an idea or a script into a finished 9:16 short: blocky characters acting in a code-built 3D street or kitchen,
word-timed captions, a music bed and sound effects. Blender does the 3D; `kit/run.py` runs every step.

## Find the kit
The kit lives in the cloned repo (`<repo>/kit`). If you can't find it, ask the user where they cloned
`beta-version-blox-studio`; if it isn't installed, follow `SETUP.md` in the repo first.

**Windows:** the repo is wherever it was cloned (first PC: `C:\Users\firas\OneDrive\Documents\claude shorts\beta-version-blox-studio-main`).
Run the kit from that folder with the venv Python (Python 3.12; 3.14 can't run Kokoro):
`.venv\Scripts\python.exe kit\run.py kit\projects\<name> ...`. The Blender path goes in `kit\config.json` (see SETUP.md).

## House style
Before writing the script and shots, read `kit/STYLE.md` (the user's preferred style, learned from a
reference short) and follow it: script shape, sentence length, framing mix, camera always moving.

## Steps
1. **Script.** One-line idea: **write for 80-120 seconds by default** (the user's standard length; go shorter only when
   asked). At ~4.4 words/s that is **350-520 words, about 55-80 sentences of 3-8 words**, one `S(...)` per sentence.
   Long-form shape (kit/STYLE.md): rule + danger (0-10 s) -> how people live with it, 6-10 world details (10-35 s) ->
   the narrator, their role and someone they love (35-55 s) -> the rule breaks (55-75 s) -> escalation, 2-3 beats
   (75-100 s) -> quiet twist (100-115 s) -> last line calls back the title. Use 3-5 places so the eye gets new
   worlds every 15-25 s. The user's own script: use it word for word. Show the script and continue.
2. **Voice.** By default the `voice` step reads each shot's `text` aloud with Kokoro TTS (free, local) and stretches any
   shot that is shorter than its line, so you can write shot times roughly. Pick the voice with `voice=` in `timed.json`. **Default and preferred: `voice='viral_male'`** (the user's chosen voice: tuned viral
   Roblox-story narrator Brian, an Edge neural voice; needs internet, falls back to Kokoro offline). `viral` is the female
   version; Kokoro names (`am_michael`, `af_heart`, `bm_george`) and Edge ids (`en-US-GuyNeural`) also work. A shot's
   own `voice` overrides it, so characters can sound different.
   Give talking characters `talk=[0, 99]` so the mouth moves for the whole line.
   If the user brings a recording instead, save it as `<project>/vo.wav` with `<project>/words.json`
   (`[[word, start_s, end_s], ...]`, e.g. from faster-whisper) and the voice step keeps it. If Kokoro is missing, `run.py`
   installs it into the same Python on the first voice step (about 2 GB). If that fails it prints NO VOICE: fix it with
   `<the kit's python> -m pip install -r kit/requirements-voice.txt` before rendering, never ship a short without a voice.
3. **World.** List every location the script names or implies, and give each its own place; the world comes from
   the story, so two shorts should never look the same. Use a ready place or preset when it really is that location
   (`Gym`, `TownPool`, `Classroom`, `Bedroom`, ... in `kit/API.md`, **Places**); otherwise write a spec under `places`
   in `shots.py`: walls, floor, light and the props the story needs (a story about doors gets a hall of doors; a
   bakery gets a counter, shelves and a cooler). Change colours and props even on a preset so it fits this story.
   Furniture stays out of the actors' clear zone. The intro shot is in the story's first place, never a default.
   **Everything the script names is on screen.** If an object isn't in the prop catalogue, build it as a `thing`
   (`kit/API.md`, **Things**) from blocks, tubes, cones and balls, and give its line a shot (`cam='ins'`,
   `focus='<thing>'`). Keep things Roblox-blocky and simple: 3-12 chunky parts, flat bright colours, no fine detail.
   To add things to a ready place, use `base` (`dict(base='Street', props=[...])`).
4. **Shots.** Copy `kit/projects/test10` to `kit/projects/<name>` and rewrite its `shots.py` from scratch for this story:
   the cast, then one `S(...)` per caption line. test10 is a storm-cloud story: delete all of its `fx`, sets and props. Every key is in `kit/API.md`. Rules that keep it watchable:
   - Transitions are automatic and rare (effects only on place changes); choose one with `cut` (`whip`, `whip_v`, `zoom`,
     `zoom_out`, `flash`, `fade` for a time skip). Add `punchAt=[s]` on a key word in a long shot.
   - Keep it close: most shots `ms`/`mcu`/`cu`/`low`/`two`; `ws`/`ews` only to open a place or reveal something big
     (the review flags more than 25 % far time). Long shots glide closer on each sentence by themselves (`reframe`).
   - **Cast from the roster, never the same faces twice in a row.** Pick main characters from `kit/cast/roster.json`
     (`dict(preset=...)`) that fit their role, and change one thing (shirt colour, hat, hair) so they feel new. If the
     shots step prints `REPEAT LOOK`, swap that character for one of the fresh roster characters it lists.
   - **Act it, don't narrate it.** When a line says someone gives, throws, carries, drops or holds something, show it:
     `hold`/`holdAt` + `moveThings` (a pass, a throw, a drop). Touching moments use `hug` / `hold_hand` / `high_five`;
     crying uses `face='cry'` (tears), embarrassment `face='shy'` (blush). Busy places get `crowd=n` with a `crowdMood`.
   - **Cold open:** the first 2-3 s show the most striking image (the strange rule happening, a shocked face, the
     object, the crowd), not people standing around; the review warns when the opening is ordinary.
   - Reuse things from `kit/things/library.json` before building new ones; add good new ones to it.
   - Show what the line says: the shot holds the thing or person the line names ("a rainbow" -> the rainbow is in frame,
     not a face close-up). Use `cu`/`mcu` only when the line is about that person.
   - Hold each shot 3-5 s: 2-3 sentences per `S(...)` (one sentence alone only for a shock or punchline). Vary the camera (`ews` to open, `mcu`/`cu` for lines, `two` for exchanges, `ws` for payoffs).
   - Each shot's `text` is the caption shown; with a voice, shots follow the word times.
   - Keep characters 2.5+ apart; `walkTo` for entrances; face the camera side (`yaw` -60..60) when they talk.
   - Act reactions with `faceAt`/`animAt`. Use `fx` (rain cloud, storm, bolt, smoke) only when the story itself has
     that moment (bad luck, a shock, a burn); never by default, and never in a story that doesn't mention it.
4b. **Missing assets: ask before building.** The shots step runs `kit/blox/validate.py` and prints
   `MISSING ASSETS` when the video needs a pose, face, object, place or named thing the kit doesn't have yet (also in
   `<project>/missing.json`, each with the closest existing substitute when there is one). Stop there and ask the user
   with AskUserQuestion before compiling, one question per missing item (group small ones when there are more than 4):
   - "Build '<name>' for this video" (recommended when the story really needs it),
   - "Use '<substitute>' instead" (name a sensible existing one, even if the checker found none),
   - "Rewrite the line so it isn't needed".
   On "build": a pose goes in `kit/blox/chars.py` (`ANIMS` + `_static`, use `_arm_ik` for hand-to-body contact), a face in
   `EXPRS` + `_expr_shapes`, an object in `kit/things/library.json` (3-12 blocky parts, so later videos reuse it), a
   place in the story's `places` (or `PRESETS` in `kit/blox/places.py` if it is generally useful). Render a quick
   still of the new asset and show it, then rerun `shots` until the check prints everything is in the kit.
   **New characters: ask too.** When the story needs a character that is not in `kit/cast/roster.json` (the check prints
   `new-character`), ask the user before building it, even when it isn't Roblox-style (a dog, robot, monster, ghost):
   - "Add '<name>' to the roster" (a new human look, kept for later videos),
   - "Generate '<name>' as a creature" (non-human: a blocky thing in `kit/things/library.json`, 4-12 parts, that acts
     with `animThings` and travels with `moveThings`; or a costumed cast member when it must use arms and faces),
   - "Use '<roster character>' instead".
   Show a still of the new character before using it in the video.
5. **Look first.** `python kit/run.py kit/projects/<name>` runs shots, voice, compile and stills. Open `stills_sheet.jpg` and check
   every shot: the place reads as the story's location, subject in frame, faces visible, nobody blocking, nothing inside a wall, every named object visible and not stuck
   in a set prop. `compile.log` prints `clash frames`;
   0 is the goal (characters overlapping). Fix `shots.py` and rerun until it is clean.
   **Words match the picture.** compile also prints `match misses` (match.txt): a line names something (a person, prop,
   story thing, cloud, rainbow, pancake...) that is not clearly on screen for at least half of the time from that word to
   the cut. 0 is the goal, like clashes. Fix each one in `shots.py`: "not in the scene" -> build it as a `thing` (or a
   variant place that has it) or use the right `fx`; "off screen" -> a wider cam, `aimUp`, put that person in the shot,
   or `cam='ins'` + `focus`. Only when a line truly names something never meant to be seen, list it in the shot's
   `unseen` (e.g. `unseen=['school']`).
   **Get it right on the first compile.** Small story things (book, letter, ball, cup) only count as shown when they cover
   about 1 % of the picture: give them `s` 2-2.5 and keep them between the actors, not behind them. Put `moveThings`
   times on the word that names them (shot-relative, from `words.json`). Check a new character's face in a close shot on
   the stills sheet: big hair like an afro can hide the face in `cu`/`ecu`.
5b. **Preview before the full render.** `python kit/run.py kit/projects/<name> preview` renders every frame at 540x960 with
   4 samples (a few minutes), then runs post and review on it: `out/<name>_preview.mp4`, `review_preview.md`,
   `review_sheet_preview.jpg`. Do the coherence + interest pass on the preview sheet, fix `shots.py`, recompile and preview
   again until it is clean. Then do the full render once.
6. **Render and finish.** `python kit/run.py kit/projects/<name> render post review` -> `kit/projects/<name>/out/<name>.mp4`.
   Watch the start, middle and end, then give the user the path and a one-line caption for posting.
   **Review before you show it.** After `post`, run `python kit/run.py kit/projects/<name> review` (add `deep` to also
   transcribe the audio and check the voice says the script). It writes `review.md` (auto score, must-fix list,
   warnings: words not on screen, overlaps, far shots, frozen shots, choppy pacing, too many transitions, weak hook,
   loudness) and `review_sheet.jpg` (every shot: 3 frames from the final video, the line, camera, flags). Then do the
   coherence + interest pass at the end of review.md yourself: open the sheet, score story sense, characters, hook,
   interest, mistakes and ending 1-10. Fix every must-fix and anything under 7 in `shots.py`, re-render, review again.
   Only give the user a video with 0 must-fix items; tell them the score and what you fixed.

## Sound
Each place gets its own quiet ambience automatically (street, school murmur, kitchen, gym, crickets at night).
Music: the coded bed is used unless the user drops real tracks into `kit/music/<mood>/` (playful, warm, triumph,
suspense, dark, sad, hit); then those play instead, levelled and looped. Never download music yourself.

## Speed
Make each new video in a fresh Claude session when you can: a long conversation re-reads itself on every step and
costs several times more of the usage limit.
Target flow: one compile (a few minutes; `compile.log` has `[time]` lines per phase), `preview` + fixes, one full render.
Run long steps in the background and chain them (e.g. compile, then preview only when clash and match are 0).
**Fixing a few shots after the full render:** recompile, delete only those shots' frames from `frames/`
(`round(t0*30)` .. `round(t1*30)-1` from `timed.json`), render them with
`kit/blox/render_par.py <proj> 3 --frames a..b,c..d --out frames` (BLENDER set), then `run.py <proj> post review`.
Don't use `run.py render` for this: after a recompile it starts the whole render over.
The render uses several Blender processes at once (picked from free RAM): about 2 frames/s total on this PC's RTX 4070,
so **80 s ~ 20 min, 120 s ~ 30 min**. Tell the user the estimate before the full render, and run it in the background.
Before a long render check the RTX 4070 is on (`Get-PnpDevice -Class Display`: Present True), else ask the user to set
Armoury Crate GPU mode to Standard. Renders are **resumable**: rerunning `render` keeps frames already made from the same
`scene.blend` (a recompile starts clean; add `fresh` to force it).

## Don't
- Don't edit files in `kit/blox/` for one video's story choices (those go in `shots.py`); new poses, faces,
  objects and places the user approved under 4b are the exception, and they stay in the kit for later videos.
- **No Beta Version branding in the user's videos** (the user asked): `brand` stays unset/False, which removes the
  shirt/cap prints, posters, banners, watermark, caption badge and end card. Never set `brand=True` unless asked.
