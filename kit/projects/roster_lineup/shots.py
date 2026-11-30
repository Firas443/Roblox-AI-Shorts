"""Roster lineup: every roster character, three per shot, for checking the looks."""
import json, os
R = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'cast', 'roster.json'), encoding='utf8'))
names = list(R); CAST = {n: dict(preset=n) for n in names}
shots, t = [], 0.0
for g in range(0, len(names), 3):
    grp = names[g:g + 3]
    acts = [dict(who=n, at=[-3.4 + 3.4 * j, 0.2], anim='idle', face='smile', yaw=0) for j, n in enumerate(grp)]
    shots.append(dict(text='[' + ', '.join(grp) + ']', set='Park', cam='two', subject=grp[0], mood='sunny', moodx=[1, 1], move='lock',
                      gestures=False, reframe=False, actors=acts, t0=t, t1=t + 1.0)); t += 1.0
json.dump(dict(dur=t, cast=CAST, shots=shots, whip=False, ambience=False), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'timed.json'), 'w'), indent=1)
print('lineup', len(shots), 'shots')
