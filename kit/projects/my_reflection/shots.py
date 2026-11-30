"""My Reflection (~90 s): on your tenth birthday your reflection steps out of the mirror. House style, no branding."""
import json, os, math

C = lambda *a: list(a)
KID = dict(skin=C(0.96, 0.8, 0.62), shirt=C(0.2, 0.62, 0.78), pants=C(0.22, 0.22, 0.3), hair='spiky',
           hair_color=C(0.28, 0.16, 0.08), height=0.82)
LEO = dict(skin=C(0.55, 0.36, 0.24), shirt=C(0.88, 0.3, 0.25), pants=C(0.2, 0.3, 0.55), hair='curly',
           hair_color=C(0.08, 0.06, 0.05), height=0.84)
CAST = {
    'Me': dict(KID), 'Twin': dict(KID),          # the reflection looks exactly like me
    'Leo': dict(LEO), 'LeoCopy': dict(LEO),
    'Mom': dict(skin=C(0.96, 0.8, 0.62), shirt=C(0.85, 0.5, 0.6), pants=C(0.25, 0.22, 0.3), hair='long',
                hair_color=C(0.3, 0.17, 0.08), height=0.97),
    'Teacher': dict(skin=C(0.92, 0.76, 0.62), shirt=C(0.45, 0.55, 0.4), pants=C(0.25, 0.25, 0.28), hair='bun',
                    hair_color=C(0.25, 0.18, 0.12), extras=['glasses', 'cardigan'], sleeves='long'),
}

def ring(n, r, z, col, h=0.35):
    return [['tube', col, 0.05, h, [round(r * math.cos(2 * math.pi * i / n), 2), round(r * math.sin(2 * math.pi * i / n), 2), z], {'glow': 2}]
            for i in range(n)]

THINGS = {
    'cake': [['block', '#8a5a3a', [1.8, 1.4, 0.15], [0, 0, 2.3]], ['block', '#6a4430', [0.2, 0.2, 2.2], [-0.7, -0.5, 1.1]],
             ['block', '#6a4430', [0.2, 0.2, 2.2], [0.7, -0.5, 1.1]], ['block', '#6a4430', [0.2, 0.2, 2.2], [-0.7, 0.5, 1.1]],
             ['block', '#6a4430', [0.2, 0.2, 2.2], [0.7, 0.5, 1.1]], ['tube', '#f4a6c0', 0.62, 0.55, [0, 0, 2.65]],
             ['tube', '#fff4e8', 0.64, 0.1, [0, 0, 2.95]]] + ring(10, 0.45, 3.15, '#ffd24a'),
    'mirror': [['block', '#6a4a30', [3.0, 0.3, 5.6], [0, 0, 2.9]], ['block', '#c9d6dc', [2.5, 0.12, 5.0], [0, -0.18, 2.9], {'metal': True}],
               ['block', '#6a4a30', [0.4, 1.2, 0.3], [-1.1, 0.4, 0.15]], ['block', '#6a4a30', [0.4, 1.2, 0.3], [1.1, 0.4, 0.15]]],
    'glow': [['block', '#bfe8ff', [2.5, 0.1, 5.0], [0, 0, 2.9], {'glow': 4}]],
    'star': [['tube', '#6a6a6a', 0.07, 3.0, [0, 0, 1.5]], ['block', '#ffd02a', [1.1, 0.18, 1.1], [0, 0, 3.6], {'glow': 1.5, 'tilt': [0, 45, 0]}],
             ['block', '#ffd02a', [1.1, 0.18, 1.1], [0, 0, 3.6], {'glow': 1.5}]],
    'ball': [['ball', '#e8792a', 0.75, [0, 0, 0.75]]],
}
ROOM = dict(base='Bedroom', props=[['mirror', 0, 6.4, 0, {'name': 'mirror', 'in_clear': True}]])
def room(*extra): return dict(ROOM, props=ROOM['props'] + list(extra))
PLACES = {
    'MyRoom': room(),
    'MyRoomCake': room(['cake', 0.2, 2.2, 0, {'in_clear': True, 'tags': ['candles']}]),
    'MyRoomGlow': room(['glow', 0, 6.18, 0, {'name': 'glow', 'in_clear': True}]),
    'ClassStar': dict(base='Classroom', props=[['star', 5.6, 0.8, 0, {'in_clear': True}]]),
    'GymBall': dict(base='Gym', props=[['ball', 0.2, -1.6, 0, {'in_clear': True}]]),
}


def A(who, at, **kw): return dict(who=who, at=at, **kw)


shots = []
def S(text, place, actors, cam, subject=None, mood='sunny', mx=1.0, **kw):
    shots.append(dict(text=text, set=place, cam=cam, subject=subject or actors[0]['who'], mood=mood, moodx=[mx, mx],
                      actors=actors, move=kw.pop('move', ('creep', 'drift', 'push')[len(shots) % 3]), **kw))


P1, P2, P3 = [-3.0, -0.3], [0.2, 0.3], [3.2, -0.2]
NIGHT = dict(mood='night', mx=0.5)

# --- the rule (0-12 s)
S('In my town, your reflection comes alive on your tenth birthday.', 'Street',
  [A('Leo', P1, anim='wave', face='grin', yaw=20), A('LeoCopy', P3, anim='wave', face='grin', yaw=-20)], 'two', move='push')
S('It steps right out of the mirror. Most reflections are just copies.', 'MyRoomGlow',
  [A('LeoCopy', [0.2, 4.6], walkTo=[0.2, 0.6], anim='walk', face='smile', yaw=0)], 'ws', reframe=['ms'])
S("Leo's copy does all his chores. They go everywhere side by side.", 'Street',
  [A('Leo', [-6, -0.5], walkTo=[-1.6, -0.5], anim='walk', face='smile', yaw=15),
   A('LeoCopy', [-3.4, -0.5], walkTo=[1.6, -0.5], anim='walk', face='smile', yaw=-15)], 'two')
# --- my birthday (12-30 s)
S('On my tenth birthday, I stood by the mirror. Mom brought a cake with ten candles.', 'MyRoomCake',
  [A('Me', [-2.4, 0.4], anim='idle', face='smile', yaw=25), A('Mom', [3.0, 0.2], anim='cheer', face='laugh', yaw=-30)], 'ws', cut='fade',
  focus='cake', reframe=['ins'])
S('I blew them out. The mirror started to glow.', 'MyRoomGlow',
  [A('Me', [0.2, 0.6], anim='shock', face='shock', yaw=180)], 'ws', reframe=False, cut='cut', punchAt=[1.3])
S('Then he stepped out. He looked exactly like me.', 'MyRoomGlow',
  [A('Me', P1, anim='scared', face='shock', yaw=30), A('Twin', [0.4, 4.6], walkTo=P3, anim='walk', face='smile', yaw=-30)],
  'two', cut='cut')
S("But he didn't act like me. He smiled like he knew a secret.", 'MyRoom',
  [A('Twin', P2, anim='idle', face='smug', yaw=0)], 'mcu', cut='cut')
# --- he is better at everything (30-55 s)
S('At breakfast, he told Mom a joke. She laughed so hard she cried.', 'Kitchen',
  [A('Twin', P1, anim='talk', face='grin', yaw=30, talk=[0, 1.8]), A('Mom', P3, anim='cheer', face='laugh', yaw=-30)], 'two',
  reframe=['mcu:Mom'])
S('I tell her jokes every day. She never laughs like that.', 'Kitchen',
  [A('Me', P2, anim='sad', face='sad', yaw=0)], 'mcu')
S('At school, he answered every question. The teacher gave him a gold star.', 'ClassStar',
  [A('Twin', [2.8, -0.2], anim='point', face='grin', yaw=-10), A('Teacher', [-2.4, 0.2], anim='cheer', face='smile', yaw=30)], 'two')
S('I sat in the back. Nobody asked where I was.', 'Classroom',
  [A('Me', P2, anim='sad', face='worried', yaw=0)], 'high')
S('At practice, he made every shot. Leo picked him first.', 'Gym',
  [A('Twin', P1, anim='cheer', face='laugh', yaw=30), A('Leo', P3, anim='point', face='grin', yaw=-30)], 'low')
S('Nobody picked me at all. I just stood there and watched.', 'Gym',
  [A('Me', P2, anim='cross_arms', face='sad', yaw=0)], 'mcu')
S('Walking home, everyone waved at him. They walked right past me.', 'Street',
  [A('Twin', P1, anim='wave', face='grin', yaw=30), A('Leo', P3, anim='wave', face='smile', yaw=-30)], 'two', unseen=['home'])
# --- the empty mirror (55-75 s)
S('That night, I looked in the mirror. Nobody looked back.', 'MyRoom',
  [A('Me', [0.2, 1.4], anim='idle', face='worried', yaw=180)], 'ws', reframe=False, punchAt=[1.6], cut='fade', **NIGHT)
S('Just an empty room behind the glass. Like I had already disappeared.', 'MyRoom',
  [A('Me', [-4.2, 0.4], anim='sad', face='sad', yaw=20)], 'ins', focus='mirror', unseen=['room'], cut='cut', **NIGHT)
S('I found him in the hallway. I told him to go back.', 'Hallway',
  [A('Me', P1, anim='angry', face='angry', yaw=30, talk=[1.4, 9]), A('Twin', P3, anim='idle', face='worried', yaw=-30)], 'two', **NIGHT)
S("He didn't argue. He just nodded.", 'Hallway',
  [A('Twin', P2, anim='sad', face='sad', yaw=0)], 'mcu', **NIGHT)
# --- the truth (75-95 s)
S('He walked to the mirror. For the first time, he looked scared.', 'MyRoom',
  [A('Twin', [0.4, -1.0], walkTo=[0.4, 3.4], anim='walk', face='scared', yaw=180)], 'ws', reframe=False, **NIGHT)
S('He said it was cold in there. Cold, and lonely, and so quiet.', 'MyRoom',
  [A('Twin', P2, anim='scared', face='scared', yaw=0, talk=[0, 99])], 'mcu', **NIGHT)
S('He watched me for ten years. Laughing with Mom. Playing with Leo.', 'MyRoom',
  [A('Twin', P2, anim='sad', face='sad', yaw=0)], 'mcu', unseen=['mom', 'leo'], **NIGHT)
S('He just wanted one day of being seen.', 'MyRoom',
  [A('Twin', P2, anim='sad', face='sad', yaw=0)], 'cu', move='push', **NIGHT)
S('I looked at the empty mirror. I knew exactly how that felt.', 'MyRoom',
  [A('Me', [0.2, 0.4], walkTo=[0.2, 2.4], anim='walk', face='sad', yaw=180)], 'ws', reframe=False, punchAt=[1.4], move='push', **NIGHT)
S('So I held out my hand. He took it.', 'MyRoom',
  [A('Me', [-1.5, 0.2], anim='point', face='smile', yaw=40), A('Twin', [1.6, 0.2], anim='point', face='smile', yaw=-40)], 'two', move='push', **NIGHT)
# --- now (95-110 s)
S('Now we play on the same team. He always passes me the ball.', 'GymBall',
  [A('Me', P1, anim='cheer', face='laugh', yaw=30), A('Twin', P3, anim='point', face='grin', yaw=-30)], 'two', cut='whip')
S('Mom laughs at both of our jokes. Even the bad ones.', 'Kitchen',
  [A('Mom', P2, anim='cheer', face='laugh', yaw=0), A('Me', P1, anim='idle', face='grin', yaw=30),
   A('Twin', P3, anim='idle', face='grin', yaw=-30)], 'two')
S('Everyone in my town gets a reflection. Most of them get a copy.', 'Street',
  [A('Leo', [-5.2, 0.6], anim='wave', face='smile', yaw=20), A('LeoCopy', [-2.0, 0.6], anim='wave', face='smile', yaw=10),
   A('Me', [1.6, -0.4], anim='idle', face='smile', yaw=-10), A('Twin', [4.6, -0.4], anim='idle', face='smile', yaw=-20)], 'ws',
  subject='Me', move='push', gestures=False)
S('I got a brother.', 'MyRoom',
  [A('Me', [-1.4, -0.2], anim='idle', face='smile', yaw=15), A('Twin', [1.6, -0.2], anim='cheer', face='grin', yaw=-25)], 'two', cut='hard',
  move='push', punchAt=[0.7])

t = 0.0
for s in shots:  # rough times; the voice step stretches each shot to its spoken line
    d = max(1.4, 0.24 * len(s['text'].split()) + 0.4)
    s['t0'], s['t1'] = round(t, 2), round(t + d, 2); t += d
shots[-1]['t1'] = round(shots[-1]['t1'] + 1.6, 2); t += 1.6   # hold the last line: let the payoff land

json.dump(dict(dur=round(t, 2), voice='viral_male', keys=['reflection', 'mirror', 'glow', 'exactly', 'secret', 'nobody', 'scared', 'seen', 'brother'],
               music=[[0, 'suspense'], [0.2, 'playful'], [0.45, 'sad'], [0.6, 'dark'], [0.72, 'sad'], [0.85, 'warm']],
               cast=CAST, things=THINGS, places=PLACES, shots=shots),
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'timed.json'), 'w', encoding='utf8'), indent=1)
print('timed.json:', len(shots), 'shots,', round(t, 1), 's')
