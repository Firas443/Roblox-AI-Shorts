---
name: video-pacing-review
description: "User's pacing/framing preferences for Blox shorts (long close shots, few varied quiet transitions) and the mandatory review step"
metadata:
  node_type: memory
  type: feedback
  originSessionId: f92ca575-04ae-461b-b727-ec696124e566
  modified: 2026-11-30T11:19:28.229Z
---

From 2026-11-30 the user wants:
- Shots held 3-5 s (2-3 lines each), not one transition per line. Transitions rare and varied (whip, vertical whip, zoom, zoom-out, flash, fade, punch-ins); whoosh quiet.
- Characters must not look slow-motion in long shots. Walks happen at real speed, then the character turns to camera; gestures play on each sentence.
- Mostly close framing. Far shots lose their interest, so keep wide shots to 25% of runtime or less.
- Every line's named things must be clearly visible. They noticed "greenest grass" over concrete, and a "rainbow" that wasn't there.

**Why:** They said the old cut was choppy, the long-shot version felt slowed down, and wide shots bored them.
**How to apply:** In Blox Studio, run `run.py <proj> render post review`. Fix every must-fix item and any coherence or interest score under 7 before showing a video. Report the review score. See kit/STYLE.md. Related: [[video-style-reference]], [[video-length-no-branding]].
