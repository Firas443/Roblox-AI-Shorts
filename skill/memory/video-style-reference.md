---
name: video-style-reference
description: "User's target video style (learned from \"We Can't Turn Around\" reference) — saved as kit/STYLE.md in Blox Studio"
metadata:
  node_type: memory
  type: project
  originSessionId: f92ca575-04ae-461b-b727-ec696124e566
  modified: 2026-11-30T10:01:27.126Z
---

On 2026-11-29 the user gave a reference short (Downloads, "We Can't Turn Around.mp4", 140 s, 720x960) as the style to learn.
Measured: one-word yellow captions with black outline at ~74% height; camera always moving, few hard cuts (median 2.6 s),
scenes joined by motion-blurred whip-pans; ~4.4 words/s first-person short sentences opening on the world's rule;
heavy use of face ECUs, worm/low angles on giant things, top-down crowd shots; -14 LUFS.

**Why:** The user wants their Blox Studio shorts to look like this.
**How to apply:** The guide lives in `beta-version-blox-studio-main/kit/STYLE.md` and the skill tells Claude to read it.
Built 2026-11-29: whip-pan transitions + yellow captions (post.py, on by default). Not built yet: crowd fill, giant-scale creatures.
2026-11-30: user complained "the words sometimes don't match the video" — captions/voice were in sync (Whisper-checked);
the problem was lines naming things not on screen. compile.py now writes match.txt / prints `match misses` (0 is the goal);
fix with things, fx, wider cams, or a shot's `unseen=[...]` for deliberate off-screen words.
Related: [[voice-brian-viral-male]].
