"""15 s pacing sample from Our Own Weather (~15 s): every family gets its own weather. House style (kit/STYLE.md), no branding."""
import json, os

C = lambda *a: list(a)
CAST = {
    'Me':    dict(skin=C(0.96, 0.8, 0.62), shirt=C(0.95, 0.55, 0.15), pants=C(0.2, 0.25, 0.45), hair='short', hair_color=C(0.3, 0.17, 0.08), height=0.82),
    'Mia':   dict(skin=C(0.96, 0.8, 0.62), shirt=C(1.0, 0.6, 0.75), pants=C(0.35, 0.3, 0.6), hair='pigtails', hair_color=C(0.3, 0.17, 0.08), cap_color=C(1.0, 0.85, 0.2), height=0.68),
    'Mom':   dict(skin=C(0.96, 0.8, 0.62), shirt=C(0.3, 0.65, 0.55), pants=C(0.25, 0.22, 0.3), hair='long', hair_color=C(0.35, 0.2, 0.1), height=0.97),
    'Dad':   dict(skin=C(0.96, 0.8, 0.62), shirt=C(0.25, 0.4, 0.75), pants=C(0.2, 0.2, 0.22), hair='short', hair_color=C(0.15, 0.1, 0.06), extras=['collar'], height=1.05),
    'Parker': dict(skin=C(0.6, 0.4, 0.28), shirt=C(0.95, 0.85, 0.2), pants=C(0.2, 0.3, 0.6), hair='cap', hair_color=C(0.1, 0.08, 0.06), cap_color=C(0.9, 0.25, 0.2)),
    'MrsLee': dict(skin=C(0.95, 0.82, 0.68), shirt=C(0.65, 0.4, 0.7), pants=C(0.3, 0.28, 0.35), hair='bun', hair_color=C(0.82, 0.82, 0.84), extras=['glasses', 'cardigan'], sleeves='long', height=0.92),
    'Grump': dict(skin=C(0.9, 0.72, 0.58), shirt=C(0.4, 0.42, 0.45), pants=C(0.2, 0.2, 0.22), hair='bald'),
}

THINGS = {
    'mailbox': [['tube', '#5a4a3a', 0.12, 2.6, [0, 0, 1.3]], ['block', '#c8453a', [0.9, 1.4, 0.8], [0, 0, 2.9], {'main': True}],
                ['block', '#e8c23a', [0.08, 0.5, 0.35], [0.5, 0.3, 3.2]]],
    'breakfast': [['block', '#8a5a3a', [3.6, 2.2, 0.25], [0, 0, 2.5]], ['block', '#6a4430', [0.3, 0.3, 2.4], [-1.5, -0.8, 1.2]],
                  ['block', '#6a4430', [0.3, 0.3, 2.4], [1.5, -0.8, 1.2]], ['block', '#6a4430', [0.3, 0.3, 2.4], [-1.5, 0.8, 1.2]],
                  ['block', '#6a4430', [0.3, 0.3, 2.4], [1.5, 0.8, 1.2]], ['tube', '#f2f2f0', 0.6, 0.08, [0, -0.2, 2.67]],
                  ['tube', '#5a3418', 0.45, 0.12, [0, -0.2, 2.77]], ['tube', '#4a2a12', 0.43, 0.12, [0, -0.2, 2.9]],
                  ['tube', '#5a3418', 0.41, 0.12, [0, -0.2, 3.03]], ['block', '#ffe27a', [0.25, 0.25, 0.1], [0, -0.2, 3.13]]],
    'sunbeam': [['block', '#fff1a0', [0.9, 0.9, 16], [0, 0, 10.5], {'glow': 5, 'tilt': [0, 14, 0]}]],
    'sun': [['ball', '#ffc21a', 3.6, [0, 0, 19], {'glow': 1.5}]],
    'umbrella': [['tube', '#3a3a3a', 0.08, 3.4, [0, 0, 1.7]], ['cone', '#d8343a', 1.9, 0.9, [0, 0, 3.75], {'main': True}]],
    'lawn': [['block', '#5cbf4a', [8.5, 4.4, 0.14], [0, 0, 0.07]]],
    'blanket': [['block', '#6a8ad8', [2.8, 2.4, 0.25], [0, 0, 3.5]], ['block', '#6a8ad8', [0.22, 2.4, 3.4], [1.4, 0, 1.75]],
                ['block', '#6a8ad8', [0.22, 2.4, 3.4], [-1.4, 0, 1.75]]],
    'rainbow': [[ 'block', c, [2.2, 0.5, 1.0], [round(r * __import__('math').cos(a / 8 * 3.1416), 2), 0, round(r * __import__('math').sin(a / 8 * 3.1416) + 7, 2)],
                 {'glow': 1.5, 'tilt': [0, -round(a / 8 * 180 - 90), 0]}]
                for r, c in ((9, '#e8403a'), (8.1, '#f4c23a'), (7.2, '#4ab04a'), (6.3, '#3a7ae8')) for a in range(9)],
}
PLACES = {
    'WeatherStreet': dict(kind='outdoor', ground='pavers', backdrop='houses', props=[
        ['house', -9, 13, 0, {'color': '#f2c46a', 'w': 9}], ['house', 6, 13, 0, {'color': '#8ac6e8', 'w': 9}],
        ['fence', -9, 7.6, 0, {'w': 8, 'color': '#f4f4f0'}], ['fence', 6, 7.6, 0, {'w': 8, 'color': '#f4f4f0'}],
        ['mailbox', 9.5, 3.2, 0, {'name': 'mailbox', 'in_clear': True}], ['tree', -13, 3, 0], ['tree', 13, -3, 0],
        ['bush', -12, -4, 0], ['bench', -11, 0, 90], ['lawn', -9, 10.2, 0], ['lawn', 6, 10.2, 0]]),
    'BrightStreet': None,   # filled below: the street on its happiest day (sun, rainbow, an umbrella left out)
    'HomeKitchen': dict(base='Kitchen', props=[['breakfast', 0, 2.6, 0, {'name': 'table', 'in_clear': True}]]),
    'SunKitchen': dict(base='Kitchen', props=[['breakfast', 0, 2.6, 0, {'name': 'table', 'in_clear': True}],
                                              ['sunbeam', 0, 2.4, 0, {'name': 'beam', 'in_clear': True}]]),
    'MiaRoom': dict(base='Bedroom'),
    'MiaHide': dict(base='Bedroom', props=[['blanket', 0.2, 0.4, 0, {'in_clear': True}]]),
    'Living': dict(base='LivingRoom'),
}

PLACES['BrightStreet'] = dict(PLACES['WeatherStreet'], props=PLACES['WeatherStreet']['props'] + [
    ['sun', -10, 22, 0], ['rainbow', -1, 18, 0], ['umbrella', 5.8, 0.6, 0, {'in_clear': True}]])


def A(who, at, **kw): return dict(who=who, at=at, **kw)


shots = []
def S(text, place, actors, cam, subject=None, mood='sunny', mx=1.0, move=None, **kw):
    shots.append(dict(text=text, set=place, cam=cam, subject=subject or actors[0]['who'], mood=mood, moodx=[mx, mx],
                      actors=actors, move=move or ('creep', 'drift', 'push')[len(shots) % 3], **kw))


ST, KI, SK, MR, LV, BS = 'WeatherStreet', 'HomeKitchen', 'SunKitchen', 'MiaRoom', 'Living', 'BrightStreet'
P1, P2, P3 = [-3.2, -0.4], [0.2, 0.4], [3.4, -0.2]
RAIN = ['raincloud@-1']
STORM = dict(mood='storm')

# 15 s sample: long shots (2 sentences each), varied transitions, a punch-in
S('In our town, every family gets its own weather. It floats right above your roof.', ST,
  [A('Me', [-6, -0.6], walkTo=P1, anim='walk', face='smile', yaw=90, fx=['drizzle@-1'])], 'ws', aimUp=True, move='push')
S('Happy homes get sunshine. Old Mrs. Lee gets a rainbow on Sundays.', BS,
  [A('MrsLee', P2, anim='wave', face='smile', yaw=15)], 'low', aimUp=True, reframe=['ws'])                       # place change: whip
S('Angry homes get storms. Nobody wants to live next door.', ST,
  [A('Grump', P2, anim='angry', face='angry', yaw=0, fx=['storm@0.1'])], 'low', aimUp=True, punchAt=[0.9], unseen=['door'])  # zoom + punch-in
S('The next morning, I made pancakes. Mia ate them anyway.', KI,
  [A('Me', P1, anim='idle', face='smile', yaw=30), A('Mia', P3, anim='eat', face='grin', yaw=-30)], 'ms', subject='Mia', cut='fade')
S("A sunbeam landed right on her plate.", SK, [A('Mia', P2, anim='cheer', face='laugh', yaw=0)], 'ins', focus='table')  # whip_v
t = 0.0
for s in shots:  # rough times (~4.4 words/s); the voice step stretches each shot to its spoken line
    d = max(1.2, 0.2 * len(s['text'].split()) + 0.35)
    s['t0'], s['t1'] = round(t, 2), round(t + d, 2); t += d

json.dump(dict(dur=round(t, 2), voice='viral_male', keys=['weather', 'storms', 'job', 'sky', 'shouting', 'lightning', 'burnt', 'sunbeam', 'ours'],
               music=[[0, 'playful'], [0.4, 'suspense'], [0.65, 'warm']],
               cast=CAST, things=THINGS, places=PLACES, shots=shots),
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'timed.json'), 'w', encoding='utf8'), indent=1)
print('timed.json:', len(shots), 'shots,', round(t, 1), 's')
