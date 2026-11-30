---
name: ask-before-building-assets
description: "When a Blox video needs a pose/face/object/place the kit lacks, ask the user (build it vs substitute vs rewrite) before compiling"
metadata:
  node_type: memory
  type: feedback
  originSessionId: f92ca575-04ae-461b-b727-ec696124e566
  modified: 2026-11-30T13:24:06.892Z
---

From 2026-11-30: whenever a video needs a pose, expression, item, place or character that is missing from the kit, ask the user whether to generate it for this video before going on. This includes new characters not in kit/cast/roster.json, and non-Roblox-style ones like animals, monsters and robots. For those, offer: add to the roster, generate as a creature, or use a roster character.

**Why:** The user said so directly. They want control over new assets rather than silent substitutions.
**How to apply:** The `shots` step of Blox Studio runs `kit/blox/validate.py`, which prints `MISSING ASSETS` and writes missing.json. Ask with AskUserQuestion: build it, use a substitute, or rewrite the line. New assets stay in the kit (chars.py, things/library.json, PRESETS). Related: [[video-pacing-review]].
