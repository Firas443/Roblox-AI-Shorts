"""5-second demo of the new character models (limbs + hair). Writes timed.json next to this file."""
import json, os

CAST = {
    'Max': dict(skin=[0.96, 0.8, 0.6], shirt=[0.9, 0.2, 0.18], pants=[0.15, 0.22, 0.6], shoes=[0.12, 0.12, 0.14],
                hair='short', hair_color=[0.3, 0.17, 0.08], height=1.0),
    'Lily': dict(skin=[1.0, 0.82, 0.68], shirt=[1.0, 0.55, 0.7], pants=[0.2, 0.3, 0.6], shoes=[0.9, 0.3, 0.35],
                 hair='pigtails', hair_color=[0.85, 0.45, 0.15], cap_color=[0.2, 0.45, 0.95], height=0.95),
}
MAX = [-1.4, -0.3]; LILY = [1.6, 0.2]


def A(who, at, **kw): return dict(who=who, at=at, **kw)
def S(t0, t1, text, cam, subject, actors, **kw):
    return dict(t0=t0, t1=t1, text=text, set='Street', cam=cam, subject=subject, mood='sunny', actors=actors, **kw)


shots = [
    S(0.0, 1.8, 'Meet Max and Lily.', 'ws', 'Max',
      [A('Max', [-4.4, -0.3], walkTo=MAX, anim='walk', face='smile', yaw=90),
       A('Lily', [4.6, 0.2], walkTo=LILY, anim='walk', face='grin', yaw=-90)], move='creep'),
    S(1.8, 3.4, 'New hair. New moves.', 'two', 'Max',
      [A('Max', MAX, anim='talk', face='grin', talk=[0, 99], yaw=30),
       A('Lily', LILY, anim='wave', face='smile', yaw=-30)]),
    S(3.4, 5.0, "Let's go!", 'ms', 'Max',
      [A('Max', MAX, anim='cheer', face='laugh', talk=[0, 99], yaw=15)], move='creep'),
]

json.dump(dict(dur=5.0, voice='viral_male', keys=['go'], music=[[0, 'playful']], cast=CAST, shots=shots),
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'timed.json'), 'w', encoding='utf8'), indent=1)
print('timed.json:', len(shots), 'shots, 5.0 s')
