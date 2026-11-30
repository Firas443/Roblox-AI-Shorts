---
name: blox-fast-turnaround
description: "User wants Blox videos made fast (~30-45 min); use the preview step and one full render, avoid repeated compiles"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 4c042a80-d2ca-4a45-82e2-70277e285a0d
  modified: 2026-11-30T16:11:10.917Z
---

On 2026-11-30 the user complained that a video went from ~30 min to ~2 h (6 compiles of 11 min each plus a 26 min full
render). They approved these speed fixes: compile keys only changing values (~3 min now), the `run.py <proj> preview`
step (540x960, 4 samples, ~8 min with post + review), one full render, and partial re-renders of only the changed shots.

**Why:** Long waits annoyed them; they care about turnaround as much as polish.
**How to apply:** Get the shots right before the first compile (scale small things, time moveThings to words, check
faces). Iterate on `preview`, not on full renders. Tell them the estimate up front. See [[video-pacing-review]],
[[ask-before-building-assets]].
