"""Our Own Weather (~85 s): every family gets its own weather. House style (kit/STYLE.md), no branding."""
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
    'sun': [['ball', '#ffd84a', 2.0, [0, 0, 15], {'glow': 5}]],
    'umbrella': [['tube', '#3a3a3a', 0.08, 3.4, [0, 0, 1.7]], ['cone', '#d8343a', 1.9, 0.9, [0, 0, 3.75], {'main': True}]],
    'lawn': [['block', '#5cbf4a', [8.5, 4.4, 0.14], [0, 0, 0.07]]],
    'blanket': [['block', '#6a8ad8', [2.8, 2.4, 0.25], [0, 0, 3.5]], ['block', '#6a8ad8', [0.22, 2.4, 3.4], [1.4, 0, 1.75]],
                ['block', '#6a8ad8', [0.22, 2.4, 3.4], [-1.4, 0, 1.75]]],
    'rainbow': [[ 'block', c, [1.6, 0.4, 0.9], [round(r * __import__('math').cos(a / 8 * 3.1416), 2), 0, round(r * __import__('math').sin(a / 8 * 3.1416) + 6, 2)],
                 {'glow': 1.5, 'tilt': [0, -round(a / 8 * 180 - 90), 0]}]
                for r, c in ((7, '#e8403a'), (6.1, '#f4c23a'), (5.2, '#4ab04a'), (4.3, '#3a7ae8')) for a in range(9)],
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
    ['sun', 4, 22, 0], ['rainbow', -1, 18, 0], ['umbrella', 5.8, 0.6, 0, {'in_clear': True}]])


def A(who, at, **kw): return dict(who=who, at=at, **kw)


shots = []
def S(text, place, actors, cam, subject=None, mood='sunny', mx=1.0, move=None, **kw):
    shots.append(dict(text=text, set=place, cam=cam, subject=subject or actors[0]['who'], mood=mood, moodx=[mx, mx],
                      actors=actors, move=move or ('creep', 'drift', 'push')[len(shots) % 3], **kw))


ST, KI, SK, MR, LV, BS = 'WeatherStreet', 'HomeKitchen', 'SunKitchen', 'MiaRoom', 'Living', 'BrightStreet'
P1, P2, P3 = [-3.2, -0.4], [0.2, 0.4], [3.4, -0.2]
RAIN = ['raincloud@-1']
STORM = dict(mood='storm')

# --- rule (0-10 s)
S('In our town, every family gets its own weather.', ST, [A('Me', [-6, -0.6], walkTo=P1, anim='walk', face='smile', yaw=90)], 'ews', move='reveal_push')
S('It floats right above your roof.', ST, [A('Me', P1, anim='point', face='smile', yaw=30, look=[0.3, 0.6])], 'worm', aimUp=True)
S('Happy homes get sunshine.', BS, [A('Parker', P3, anim='wave', face='grin', yaw=-30)], 'ws', aimUp=True)
S('Angry homes get storms.', ST, [A('Grump', P2, anim='angry', face='angry', yaw=0, fx=['storm@0.1'])], 'low', aimUp=True, cut='hard')
# --- world (10-35 s)
S('You can tell everything from the sidewalk.', ST, [A('Me', P1, anim='idle', face='neutral', yaw=40), A('Grump', P3, anim='cross_arms', face='angry', yaw=-30, fx=['storm@-1'])], 'two')
S('The Parkers always have blue skies.', ST, [A('Parker', P2, anim='cheer', face='laugh', yaw=10)], 'cu')
S('Old Mrs. Lee gets a rainbow on Sundays.', BS, [A('MrsLee', P2, anim='wave', face='smile', yaw=15)], 'ws', aimUp=True)
S('Nobody hides anything here.', ST, [A('Me', P1, anim='shrug', face='smug', yaw=30)], 'top')
S('Kids check the sky before they knock.', ST, [A('Me', P2, anim='think', face='think', yaw=10, look=[0, 0.7])], 'worm', aimUp=True)
S('Umbrellas are a family secret.', BS, [A('Grump', P3, anim='idle', face='worried', yaw=-20, fx=['raincloud@0.2'])], 'ms')
# --- family (35-55 s)
S('Our house had perfect weather for years.', KI, [A('Me', P1, anim='idle', face='smile', yaw=30), A('Mia', [0.4, -1.2], anim='cheer', face='laugh', yaw=0)], 'ws')
S('Dad made pancakes every Saturday.', KI, [A('Dad', P3, anim='talk', face='grin', yaw=-30, talk=[0, 99])], 'mcu')
S('Mom sang off-key in the kitchen.', KI, [A('Mom', P2, anim='cheer', face='laugh', yaw=0, talk=[0, 99])], 'cu')
S('Mia called it our sunshine house.', SK, [A('Mia', P2, anim='wave', face='grin', yaw=0, talk=[0, 99])], 'ms')
S('Our grass was the greenest on the block.', ST, [A('Me', P2, anim='cheer', face='grin', yaw=10)], 'high')
S('Even the mailman whistled past our house.', ST, [A('Parker', [-6, -1], walkTo=[-1, -1], anim='walk', face='smile', yaw=90)], 'ws')
# --- the rule breaks (55-75 s)
S('Then Dad lost his job.', LV, [A('Dad', P2, anim='sad', face='sad', yaw=0)], 'cu', cut='hard', sfx=['heartbeat@0.1'])
S("He didn't tell anyone.", LV, [A('Dad', P2, anim='facepalm', face='worried', yaw=20)], 'high')
S('But the sky did.', ST, [A('Me', P1, anim='shock', face='shock', yaw=30, look=[0.3, 0.7])], 'worm', aimUp=True, mx=0.4, **STORM)
S('One gray cloud rolled over our roof.', ST, [A('Dad', P2, anim='sad', face='sad', yaw=10, fx=['raincloud@0.2'])], 'low', aimUp=True, mx=0.5, **STORM)
S('The neighbors started whispering.', ST, [A('Parker', P1, anim='think', face='worried', yaw=40), A('MrsLee', P3, anim='shrug', face='worried', yaw=-40)], 'two', mx=0.5, **STORM)
S('Even the mailman walked around our house.', ST, [A('Parker', [6, -1], walkTo=[1.5, -1], anim='walk', face='worried', yaw=-90)], 'ws', mx=0.5, **STORM)
S('Mom stopped singing.', KI, [A('Mom', P2, anim='sad', face='sad', yaw=0, fx=RAIN)], 'mcu', mx=0.6, **STORM)
S('Dad stopped making pancakes.', KI, [A('Dad', P3, anim='cross_arms', face='sad', yaw=-30, fx=RAIN)], 'mcu', mx=0.6, **STORM)
S('The cloud got darker every night.', ST, [A('Dad', P2, anim='sad', face='worried', yaw=0, fx=['storm@-1'])], 'worm', aimUp=True, mx=0.8, **STORM)
# --- escalation (75-100 s)
S('Then the rain came inside.', LV, [A('Me', P1, anim='scared', face='scared', yaw=30), A('Mia', P3, anim='scared', face='scared', yaw=-30, fx=['raincloud@0.1'])], 'two', mx=0.9, **STORM)
S('Mia asked why our house was crying.', MR, [A('Mia', P2, anim='sad', face='sad', yaw=0, talk=[0, 99])], 'cu', mx=0.9, **STORM)
S('Nobody answered her.', MR, [A('Me', P1, anim='idle', face='worried', yaw=30)], 'high', mx=0.9, **STORM)
S('I stopped bringing friends home.', ST, [A('Me', P2, anim='sad', face='sad', yaw=0)], 'ms', mx=0.9, **STORM)
S('They could see our sky from school.', ST, [A('Me', P1, anim='idle', face='worried', yaw=30, look=[0.2, 0.7], fx=['storm@-1'])], 'worm', aimUp=True, unseen=['school'], mx=0.9, **STORM)
S('One night, thunder woke the whole street.', ST, [A('Grump', P3, anim='shock', face='shock', yaw=-20)], 'ews', mx=1.0, flash=True, impact=0.3, cut='hard', **STORM)
S('Mom and Dad were shouting.', LV, [A('Mom', P1, anim='angry', face='angry', yaw=40, talk=[0, 99]), A('Dad', P3, anim='angry', face='angry', yaw=-40, talk=[0, 99], fx=['bigstorm@-1'])], 'two', mx=1.0, **STORM)
S('Lightning hit our mailbox.', ST, [A('Me', [-5, -1], anim='scared', face='scared', yaw=60, fx=['bolt@0.3'])], 'ins', focus='mailbox', mx=1.0, flash=True, impact=0.3, **STORM)
S('Mia hid under my blanket.', 'MiaHide', [A('Mia', P2, anim='scared', face='scared', yaw=0)], 'top', mx=1.0, **STORM)
S('I held her hand until she fell asleep.', MR, [A('Me', P1, anim='sad', face='sad', yaw=40), A('Mia', P3, anim='idle', face='blink', yaw=-40)], 'two', mx=1.0, **STORM)
S('Our cloud was the darkest on the street.', ST, [A('Me', P2, anim='sad', face='sad', yaw=0, look=[0, 0.8], fx=['bigstorm@-1'])], 'low', aimUp=True, mx=1.0, **STORM)
S('I thought it would never leave.', MR, [A('Me', P2, anim='sad', face='sad', yaw=0)], 'cu', mx=1.0, **STORM)
# --- turn (100-115 s)
S('The next morning, I made pancakes.', KI, [A('Me', P2, anim='eat', face='think', yaw=0)], 'ms', mx=0.7, cut='hard', **STORM)
S('They were burnt.', KI, [A('Me', P2, anim='facepalm', face='worried', yaw=0, fx=['smoke@0.1'])], 'ins', focus='table', mx=0.7, **STORM)
S('Mia ate them anyway.', KI, [A('Mia', P2, anim='eat', face='grin', yaw=0)], 'cu', mx=0.7, **STORM)
S('Dad came downstairs and saw us.', KI, [A('Dad', [6, 0], walkTo=P3, anim='walk', face='sad', yaw=-90, fx=RAIN)], 'ws', mx=0.7, **STORM)
S('He sat down and ate one too.', KI, [A('Dad', P3, anim='eat', face='smile', yaw=-20), A('Me', P1, anim='idle', face='smile', yaw=30)], 'two', mx=0.6, **STORM)
S('Then Mom laughed for the first time in weeks.', KI, [A('Mom', P2, anim='cheer', face='laugh', yaw=0, talk=[0, 99])], 'mcu', mx=0.5, **STORM)
S('Outside, something changed.', ST, [A('Parker', P2, anim='point', face='shock', yaw=10, look=[0, 0.8])], 'worm', aimUp=True, mx=0.4, **STORM)
S('A small hole opened in our cloud.', ST, [A('Me', P2, anim='shock', face='shock', yaw=0, look=[0, 0.8], fx=['raincloud@-1'])], 'low', aimUp=True, mx=0.3, **STORM)
S('Just big enough for one sunbeam.', SK, [A('Me', P1, anim='shock', face='shock', yaw=30)], 'ins', focus='beam')
# --- ending (115-125 s)
S("It landed right on Mia's plate.", SK, [A('Mia', P2, anim='cheer', face='laugh', yaw=0)], 'cu')
S('She called it our sunshine pancake.', SK, [A('Mia', P2, anim='talk', face='grin', yaw=0, talk=[0, 99])], 'ms')
S('The storm still comes sometimes.', ST, [A('Dad', P2, anim='idle', face='neutral', yaw=10, fx=['drizzle@-1'])], 'ws', mx=0.3, **STORM)
S('But now we know how to stop it.', SK, [A('Dad', P3, anim='idle', face='smile', yaw=-30), A('Mom', P1, anim='idle', face='smile', yaw=30)], 'two')
S('Now Mia saves one pancake for Dad every Saturday.', SK, [A('Mia', P1, anim='point', face='smile', yaw=30), A('Dad', P3, anim='idle', face='smile', yaw=-30)], 'two')
S('Every family gets its own weather.', ST, [A('Me', P1, anim='idle', face='smile', yaw=20), A('Mia', P3, anim='wave', face='grin', yaw=-20)], 'ews', move='reveal_push')
S('We make ours.', ST, [A('Me', P2, anim='idle', face='smile', yaw=10)], 'ecu', cut='hard')

t = 0.0
for s in shots:  # rough times (~4.4 words/s); the voice step stretches each shot to its spoken line
    d = max(1.2, 0.2 * len(s['text'].split()) + 0.35)
    s['t0'], s['t1'] = round(t, 2), round(t + d, 2); t += d

json.dump(dict(dur=round(t, 2), voice='viral_male', keys=['weather', 'storms', 'job', 'sky', 'shouting', 'lightning', 'burnt', 'sunbeam', 'ours'],
               music=[[0, 'playful'], [0.17, 'warm'], [0.3, 'suspense'], [0.55, 'dark'], [0.75, 'sad'], [0.88, 'warm']],
               cast=CAST, things=THINGS, places=PLACES, shots=shots),
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'timed.json'), 'w', encoding='utf8'), indent=1)
print('timed.json:', len(shots), 'shots,', round(t, 1), 's')
