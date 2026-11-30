"""Keyframes only where a value changes: the same animation as keying every frame, at a fraction of the cost.

compile.py keys ~3000 frames; most values (lights, world, faces, off-screen actors, hidden fx) hold still for whole shots.
key(owner, path, frame) skips a frame whose value equals the previous frame's. When the value changes, the held value is
first keyed on the hold's last frame, so LINEAR interpolation between the two keys reproduces the hold exactly.
Frames in ALWAYS (each shot's first and last frame) are always keyed, so the CONSTANT key at a cut still stops blending.
Call flush() after the last frame.
"""
_S = {}          # (pointer, path) -> [owner, path, value, last frame seen, keyed on that frame]
ALWAYS = set()


def _val(v):
    try: return tuple(v)
    except TypeError: return v


def key(owner, path, frame):
    v = _val(getattr(owner, path)); k = (owner.as_pointer(), path); st = _S.get(k)
    if st and st[2] == v and frame == st[3] + 1 and frame not in ALWAYS:
        st[3] = frame; st[4] = False; return
    if st and not st[4]:   # a hold just ended: key the held value on its last frame
        setattr(owner, path, st[2]); owner.keyframe_insert(path, frame=st[3]); setattr(owner, path, v)
    owner.keyframe_insert(path, frame=frame)
    _S[k] = [owner, path, v, frame, True]


def flush():
    for owner, path, v, f, keyed in _S.values():
        if keyed: continue
        cur = getattr(owner, path); cur = tuple(cur) if not isinstance(cur, (int, float)) else cur
        setattr(owner, path, v); owner.keyframe_insert(path, frame=f); setattr(owner, path, cur)
    _S.clear()
