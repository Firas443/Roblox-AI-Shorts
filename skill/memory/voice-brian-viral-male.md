---
name: voice-brian-viral-male
description: "User's chosen narrator voice for all shorts: Brian viral male, fast (+18%) with per-sentence emotion 1.4"
metadata:
  node_type: memory
  type: feedback
  originSessionId: f92ca575-04ae-461b-b727-ec696124e566
  modified: 2026-11-29T21:42:21.300Z
---

Always use the "Brian viral male" voice when making shorts, in both tools.
- Roblox Story Shorts: `en-US-BrianNeural`, rate +18%, pitch auto (+25Hz), emotion 1.4, voice_polish on — defaults in roblox_story.py.
- Blox Studio: `voice='viral_male'` (preset +18% +25Hz in kit/blox/voice.py), `emotion` 1.4 default.

**Why:** 2026-11-29 the user picked Brian from 11 samples, then said it was "too slow and devoid of emotions"; fixed with +18% speed, trimmed Edge silences, and per-sentence/per-line rate+pitch boosts (capped +15%/+22Hz to avoid chipmunk sound).
**How to apply:** Never switch voices unless asked. If they still want more energy, raise `emotion` (max ~2) or offer Andrew (`en-US-AndrewMultilingualNeural` / `expressive_male`), the most expressive Edge voice measured. Related: [[pc-setup-gpu]].
