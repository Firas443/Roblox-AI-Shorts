"""Everyone Has a Power (~95 s): everyone in town gets a superpower at ten; mine switches powers off. House style, no branding."""
import json, os

C = lambda *a: list(a)
CAST = {
    'Me': dict(preset='skater_kid', shirt=C(0.2, 0.7, 0.62)),
    'Pia': dict(preset='little_sis'),
    'Rex': dict(preset='bully_kid', shirt=C(0.35, 0.3, 0.6)),
    'Mom': dict(preset='mom_b'),
    'Mailman': dict(preset='mailman'),
    'Coach': dict(preset='coach'),
    'Ava': dict(preset='artist_girl'),
    'Teacher': dict(preset='teacher'),
}
BOOKS = [['book', -1.0, 2.0, 20, {'in_clear': True, 's': 2.2}], ['book', 0.2, 1.4, -15, {'in_clear': True, 'name': 'book2', 'color': '#3c7ae8', 's': 2.2}],
         ['book', 1.4, 2.2, 10, {'in_clear': True, 'name': 'book3', 'color': '#3cae5a', 's': 2.2}]]
PLACES = {
    'MailStreet': dict(base='Street', props=[['mailbox', 3.4, 1.4, 0, {'in_clear': True}], ['letter', -2.4, -0.2, 0, {'in_clear': True, 's': 2.5}]]),
    'GymHoop': dict(base='Gym', props=[['ball', 1.6, 0.6, 0, {'in_clear': True, 's': 1.6}]]),
    'SunStreet': dict(base='Street', props=[['sun', 0.2, 0.2, 0, {'s': 0.2, 'in_clear': True}]]),
    'PiaRoom': dict(base='Bedroom', props=BOOKS),
    'Party': dict(base='LivingRoom', props=[['cake', 0.4, 2.4, 0, {'in_clear': True, 'tags': ['candles']}]]),
    'MyRoom': dict(base='Bedroom', props=[]),
    'Fair': dict(base='SchoolFront', props=[]),
}


def A(who, at, **kw): return dict(who=who, at=at, **kw)


shots = []
def S(text, place, actors, cam, subject=None, mood='sunny', mx=1.0, **kw):
    shots.append(dict(text=text, set=place, cam=cam, subject=subject or actors[0]['who'], mood=mood, moodx=[mx, mx],
                      actors=actors, move=kw.pop('move', ('creep', 'drift', 'push')[len(shots) % 3]), **kw))


P1, P2, P3 = [-3.0, -0.3], [0.2, 0.3], [3.2, -0.2]
NIGHT = dict(mood='night', mx=0.5)
STORM = dict(mood='storm', mx=0.6)
FLOAT = {'book': 'float', 'book2': 'float', 'book3': 'float'}
def lift(t0=0.0, t1=0.9, z=2.4):
    return [['book', t0, t1, [-1.0, 2.0, z], 0.3, 40], ['book2', t0 + 0.1, t1 + 0.1, [0.2, 1.4, z + 0.8], 0.3, -50],
            ['book3', t0 + 0.2, t1 + 0.2, [1.4, 2.2, z + 0.4], 0.3, 60]]
def drop(t0, t1):
    return [['book', t0, t1, [-1.0, 2.0, 0], 0, 30], ['book2', t0, t1, [0.2, 1.4, 0], 0, -30], ['book3', t0, t1, [1.4, 2.2, 0], 0, 20]]

# --- the rule (0-12 s): cold open on the storm kid
S('Everyone in my town has a superpower. You get it on your tenth birthday.', 'Street',
  [A('Rex', P2, anim='hands_on_head', face='grimace', yaw=0, fx=['bigstorm@-1', 'bolt@1.2'])], 'low', aimUp=True,
  crowd=6, crowdMood='scared', flash=1.2, impact=1.2, move='push')
S('Rex got storms. Lightning follows him everywhere.', 'Street',
  [A('Rex', P2, anim='angry', face='angry', yaw=0, fx=['storm@-1', 'bolt@0.6'])], 'cu', aimUp=True, flash=0.6, cut='cut')
# --- the world (12-35 s)
S('Our mailman never walks to the door. The letters fly into the mailbox.', 'MailStreet',
  [A('Mailman', [-2.4, -0.2], anim='point', face='smile', yaw=40, hold='letter', holdAt=[[1.7, None]])], 'two',
  moveThings=[['letter', 1.7, 2.8, [3.4, 1.4, 3.3], 1.5, 360]], focus='mailbox', reframe=['ins'], gestures=False, unseen=['door'])
S('Coach Dale never chases a ball. It flies back to his hand.', 'GymHoop',
  [A('Coach', [-1.2, -0.6], anim='idle', face='smug', yaw=20, animAt=[[1.2, 'reach_up'], [2.3, 'hold']], holdAt=[[2.2, 'ball']])], 'ms',
  moveThings=[['ball', 1.2, 2.2, '@Coach', 2.0, 0]], gestures=False, reframe=False)
S('Ava holds a tiny sun. She brightens our whole street at night.', 'SunStreet',
  [A('Ava', P2, anim='hold', face='proud', yaw=0, hold='sun')], 'ws', reframe=['ms'], **NIGHT)
S('My little sister Pia got hers early. At six, her books started floating.', 'PiaRoom',
  [A('Pia', [0.4, -0.8], anim='point_up', face='excited', yaw=0)], 'ws', moveThings=lift(2.2, 2.9), reframe=False, move='push')
S('Mom cried happy tears. Pia just giggled.', 'PiaRoom',
  [A('Mom', P1, anim='cover_mouth', face='cry', yaw=30), A('Pia', [2.6, -0.6], anim='jump_joy', face='laugh', yaw=-30)], 'two',
  moveThings=lift(0, 0.01), animThings=FLOAT, cut='cut')
# --- me (35-55 s)
S('Then I turned ten. The whole street came to see.', 'Party',
  [A('Me', [-2.6, -0.2], anim='wave', face='grin', yaw=25), A('Mom', [3.4, -0.2], anim='clap', face='smile', yaw=-30)], 'ws',
  crowd=6, crowdMood='happy', cut='fade', unseen=['street'])
S('I blew out the candles. I waited. Nothing happened.', 'Party',
  [A('Me', [-1.3, 1.2], anim='idle', face='nervous', yaw=35, faceAt=[[2.2, 'sad']])], 'ms', subject='Me', crowd=5, crowdMood='sad',
  reframe=False, move='push', punchAt=[2.6], cut='cut')
S('Nothing happened the next day. Or the next week.', 'MyRoom',
  [A('Me', P2, anim='hug_knees', face='sad', yaw=0)], 'high', cut='fade')
S('At school, kids whispered behind my back. The boy with no power.', 'Classroom',
  [A('Me', P2, anim='sad', face='worried', yaw=0)], 'mcu', crowd=6, crowdMood='neutral', gestures=False)
S('Rex laughed the loudest. Thunder cracked when he did.', 'Classroom',
  [A('Rex', P2, anim='point', face='laugh', yaw=0, fx=['bolt@1.4'])], 'low', flash=1.4, aimUp=True, cut='cut')
S("Pia was the only one who didn't care. She floated books just to make me smile.", 'PiaRoom',
  [A('Me', [-2.4, -0.8], anim='idle', face='sad', yaw=30, faceAt=[[2.6, 'smile']]), A('Pia', [2.6, -0.8], anim='point_up', face='grin', yaw=-30)], 'two',
  moveThings=lift(0.4, 1.4), animThings=FLOAT, move='push', **NIGHT)
# --- the discovery (55-72 s)
S('One night, I held her hand. Her books fell down.', 'PiaRoom',
  [A('Me', [-1.4, -0.6], anim='hold_hand', face='smile', yaw=50, faceAt=[[1.8, 'shock']]),
   A('Pia', [1.4, -0.6], anim='hold_hand', face='smile', yaw=-50, faceAt=[[1.8, 'surprised']])], 'two',
  moveThings=lift(0, 0.01) + drop(1.6, 2.0), punchAt=[1.8], reframe=False, move='push', gestures=False, **NIGHT)
S('She tried again. Nothing. Then I let go.', 'PiaRoom',
  [A('Pia', P3, anim='point_up', face='confused', yaw=-30), A('Me', P1, anim='idle', face='worried', yaw=30)], 'two', subject='Pia',
  cut='cut', gestures=False, **NIGHT)
S('Her books flew right back up. My power was real.', 'PiaRoom',
  [A('Pia', P3, anim='cheer', face='excited', yaw=-30), A('Me', P1, anim='shock', face='shock', yaw=30)], 'ws', subject='Me',
  moveThings=lift(0.1, 0.7), reframe=False, move='push', **NIGHT)
S("I didn't have a power. I had an off switch.", 'MyRoom',
  [A('Me', P2, anim='sad', face='sad', yaw=0)], 'ecu', move='push', **NIGHT)
S('After that, I kept my hands to myself. I never touched anyone.', 'Classroom',
  [A('Me', P2, anim='cross_arms', face='sad', yaw=0)], 'top', crowd=5, crowdMood='neutral', cut='fade')
# --- the storm (72-95 s)
S("Then came the school fair. Rex's storm was bigger than ever.", 'Fair',
  [A('Rex', P2, anim='hands_on_head', face='grimace', yaw=0, fx=['bigstorm@-1'])], 'ws', aimUp=True, crowd=7, crowdMood='scared',
  reframe=['low'], **STORM)
S('Lightning cracked over the school. Everyone screamed and ran.', 'Fair',
  [A('Teacher', [-3.2, -0.4], anim='flee', walkTo=[-7, -2], face='scared', yaw=-60),
   A('Rex', [3.0, 1.2], anim='hands_on_head', face='grimace', yaw=-20, fx=['bigstorm@-1', 'bolt@0.5'])], 'ws', subject='Rex',
  crowd=7, crowdMood='scared', flash=0.5, impact=0.5, aimUp=True, cut='flash', reframe=False, **STORM)
S('The teachers tried their powers. Nothing could reach him.', 'Fair',
  [A('Teacher', P1, anim='point', face='determined', yaw=40, faceAt=[[2.2, 'worried']]),
   A('Rex', P3, anim='hands_on_head', face='grimace', yaw=-30, fx=['bigstorm@-1'])], 'two', subject='Rex', **STORM)
S("Then I saw Rex's face. He wasn't angry. He was crying.", 'Fair',
  [A('Rex', P2, anim='cry', face='cry', yaw=0, fx=['storm@-1'])], 'cu', move='creep', cut='cut', unseen=['face'], reframe=False, **STORM)
S("He couldn't stop it. He never could.", 'Fair',
  [A('Rex', P2, anim='wipe_tears', face='cry', yaw=0, fx=['storm@-1'])], 'high', **STORM)
S('Everyone ran from the storm. I walked into it.', 'Fair',
  [A('Me', [-6.0, -1.2], walkTo=[-1.6, -0.2], anim='walk', face='determined', yaw=60),
   A('Rex', [1.6, 0.4], anim='cry', face='cry', yaw=-40, fx=['bigstorm@-1'])], 'ws', subject='Me', crowd=6, crowdMood='scared',
  reframe=False, move='push', **STORM)
S('I took his hand.', 'Fair',
  [A('Me', [-1.4, -0.2], anim='hold_hand', face='determined', yaw=55), A('Rex', [1.4, -0.2], anim='hold_hand', face='cry', yaw=-55,
   fx=['bigstorm@-1'])], 'two', aimUp=True, punchAt=[0.6], gestures=False, cut='cut', **STORM)
# --- the quiet twist (95-110 s)
S('And the sky went quiet. No rain. No thunder.', 'Fair',
  [A('Me', [-1.4, -0.2], anim='hold_hand', face='smile', yaw=55), A('Rex', [1.4, -0.2], anim='hold_hand', face='surprised', yaw=-55)],
  'two', aimUp=True, crowd=6, crowdMood='happy', cut='flash', gestures=False, unseen=['rain', 'thunder'])
S('Rex looked at me and cried harder. He whispered thank you.', 'Fair',
  [A('Rex', P2, anim='wipe_tears', face='cry', yaw=-10, faceAt=[[2.4, 'smile']], talk=[2.2, 99])], 'cu', reframe=False)
S('For years, his storm never stopped. Not even when he slept.', 'Fair',
  [A('Rex', P1, anim='sad', face='sad', yaw=30, faceAt=[[2.4, 'smile']]), A('Me', P3, anim='idle', face='smile', yaw=-30)], 'two',
  unseen=['storm'])
S('Now Rex walks home with me. The sky stays blue above us.', 'Street',
  [A('Rex', [-6.0, -0.6], walkTo=[-1.8, -0.6], anim='walk', face='grin', yaw=20),
   A('Me', [-3.4, -0.4], walkTo=[1.6, -0.4], anim='walk', face='smile', yaw=-20)], 'ws', subject='Me', aimUp=True, cut='whip',
  reframe=['two'], unseen=['home'])
S("Pia still floats my books. I just don't touch them.", 'PiaRoom',
  [A('Pia', P3, anim='point_up', face='laugh', yaw=-30), A('Me', P1, anim='cross_arms', face='grin', yaw=30)], 'two', subject='Pia',
  moveThings=lift(0, 0.01), animThings=FLOAT)
S('Everyone in my town has a superpower.', 'Street',
  [A('Me', [-1.4, -0.2], anim='hold_hand', face='smile', yaw=40), A('Rex', [1.4, -0.2], anim='hold_hand', face='smile', yaw=-40)],
  'two', crowd=5, crowdMood='happy', gestures=False, cut='zoom_out', move='push')
S('Mine is holding on until the storm stops.', 'Street',
  [A('Me', P2, anim='idle', face='smile', yaw=0)], 'cu', move='push', punchAt=[1.4], unseen=['storm'])

t = 0.0
for s in shots:  # rough times; the voice step stretches each shot to its spoken line
    d = max(1.4, 0.24 * len(s['text'].split()) + 0.4)
    s['t0'], s['t1'] = round(t, 2), round(t + d, 2); t += d
shots[-1]['t1'] = round(shots[-1]['t1'] + 1.6, 2); t += 1.6   # hold the last line

json.dump(dict(dur=round(t, 2), voice='viral_male',
               keys=['superpower', 'storms', 'lightning', 'fly', 'sun', 'floating', 'nothing', 'off', 'crying', 'hand', 'quiet', 'storm'],
               music=[[0, 'suspense'], [0.12, 'playful'], [0.33, 'sad'], [0.5, 'suspense'], [0.66, 'dark'], [0.78, 'warm'], [0.92, 'triumph']],
               cast=CAST, places=PLACES, shots=shots),
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'timed.json'), 'w', encoding='utf8'), indent=1)
print('timed.json:', len(shots), 'shots,', round(t, 1), 's')
