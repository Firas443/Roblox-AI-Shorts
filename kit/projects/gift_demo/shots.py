"""Feature demo (~20 s): held + passed objects, crowd, tears, blush, hug, dropped backpack, new places, ambience."""
import json, os

C = lambda *a: list(a)
CAST = {
    'Me': dict(skin=C(0.96, 0.8, 0.62), shirt=C(0.2, 0.62, 0.78), pants=C(0.22, 0.22, 0.3), hair='spiky', hair_color=C(0.28, 0.16, 0.08), height=0.82),
    'Mia': dict(skin=C(0.72, 0.5, 0.34), shirt=C(1.0, 0.6, 0.75), pants=C(0.35, 0.3, 0.6), hair='pigtails', hair_color=C(0.1, 0.07, 0.05),
                cap_color=C(1.0, 0.85, 0.2), height=0.76),
}
PLACES = {
    'SchoolGift': dict(base='SchoolFront', props=[['gift', -4.6, -1.8, 0, {'in_clear': True}]]),
    'BusBag': dict(base='BusStop', props=[['backpack', -3.4, -1.6, 0, {'in_clear': True}]]),
}
def A(who, at, **kw): return dict(who=who, at=at, **kw)
shots = []
def S(text, place, actors, cam, **kw):
    shots.append(dict(text=text, set=place, cam=cam, subject=kw.pop('subject', actors[0]['who']), mood='sunny', moodx=[1, 1],
                      actors=actors, move=kw.pop('move', 'creep'), **kw))

S('Every kid at my school got a gift today. Everyone except Mia.', 'SchoolGift',
  [A('Me', [-2.6, -0.4], anim='hold', face='grin', yaw=20, hold='gift'), A('Mia', [3.6, 0.6], anim='sad', face='sad', yaw=-20)],
  'ws', subject='Me', crowd=6, crowdMood='happy', move='push', reframe=['mcu:Mia'])
S('She sat alone and cried.', 'SchoolGift', [A('Mia', [0.2, 0.3], anim='cry', face='cry', yaw=0)], 'mcu', cut='cut')
S('So I gave her mine. She turned bright red.', 'SchoolGift',
  [A('Me', [-1.6, 0.2], anim='give', face='smile', yaw=50, hold='gift', holdAt=[[1.0, None]]),
   A('Mia', [1.6, 0.2], anim='idle', face='shock', yaw=-50, animAt=[[1.4, 'carry']], faceAt=[[1.5, 'shy']], holdAt=[[1.5, 'gift']])],
  'two', moveThings=[['gift', 1.0, 1.5, '@Mia', 0.5]], reframe=['mcu:Mia'], gestures=False)
S('At the bus stop, she hugged me so hard I dropped my backpack.', 'BusBag',
  [A('Me', [-1.4, 0.2], anim='carry', face='shock', yaw=60, hold='backpack', holdAt=[[1.6, None]], animAt=[[1.6, 'hug']]),
   A('Mia', [1.4, 0.2], anim='hug', face='laugh', yaw=-60)],
  'two', moveThings=[['backpack', 1.6, 2.1, [-0.6, -1.0, 0], 0.4, 70]], gestures=False)
S('Best day ever.', 'BusBag', [A('Me', [0.2, 0.3], anim='jump_joy', face='laugh', yaw=0)], 'low', cut='zoom', punchAt=[0.5])

t = 0.0
for s in shots:
    d = max(1.6, 0.26 * len(s['text'].split()) + 0.5); s['t0'], s['t1'] = round(t, 2), round(t + d, 2); t += d
shots[-1]['t1'] += 1.0; t += 1.0
json.dump(dict(dur=round(t, 2), voice='viral_male', keys=['gift', 'cried', 'red', 'backpack', 'ever'],
               music=[[0, 'playful'], [0.2, 'sad'], [0.45, 'warm'], [0.8, 'triumph']], cast=CAST, places=PLACES, shots=shots),
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'timed.json'), 'w', encoding='utf8'), indent=1)
print('timed.json:', len(shots), 'shots,', round(t, 1), 's')
