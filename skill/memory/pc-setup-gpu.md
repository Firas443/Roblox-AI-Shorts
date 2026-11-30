---
name: pc-setup-gpu
description: "User's laptop (ASUS, RTX 4070 laptop, i9-13th, 32 GB) — dGPU must be in Standard mode or Blender renders on Intel Iris Xe"
metadata:
  node_type: memory
  type: project
  originSessionId: f92ca575-04ae-461b-b727-ec696124e566
  modified: 2026-11-29T21:13:54.750Z
---

ASUS laptop: RTX 4070 Laptop GPU, i9 13th gen, 32 GB DDR4. Blender 4.3 (not the 5.2 the Blox kit targets; a compositor fallback was added in kit/blox/sets.py). Blox kit runs from `beta-version-blox-studio-main\.venv` (Python 3.12); system Python is 3.14.

**Why:** In Eco mode / on battery the RTX 4070 is switched off (PnP Present=False) and Blender silently uses Intel Iris Xe (~7 s/frame vs ~1.2 s on the 4070). blender.exe is set to GpuPreference=2 in HKCU UserGpuPreferences.
**How to apply:** Before a long render, check `Get-PnpDevice -Class Display` shows the RTX 4070 Present; if not, ask the user to switch Armoury Crate GPU mode to Standard. Related: [[voice-brian-viral-male]].
