"""Keep My Lamp Lit: in our town, your lamp burns as long as someone remembers you.
House style (kit/STYLE.md): rule first, short first-person lines, camera always moving, quiet sad twist, title callback."""
import json, os

CAST = {
    'Me': dict(skin=[0.96, 0.8, 0.62], shirt=[0.2, 0.45, 0.85], pants=[0.18, 0.2, 0.3], shoes=[0.15, 0.15, 0.18],
               hair='short', hair_color=[0.32, 0.18, 0.08], height=0.82),
    'Grandpa': dict(skin=[0.95, 0.78, 0.62], shirt=[0.55, 0.38, 0.28], pants=[0.3, 0.27, 0.24], shoes=[0.2, 0.15, 0.12],
                    hair='grey_old', hair_color=[0.88, 0.88, 0.86], extras=['glasses', 'cardigan'],
                    inner_color=[0.92, 0.9, 0.84], sleeves='long', height=1.0),
}

# a street lamp of your own: post, cap and a glowing box (glow sets how bright your memory burns)
def lantern(col, glow):
    return [['tube', '#2c2c33', 0.13, 4.2, [0, 0, 2.1], {'metal': True}],
            ['block', '#24242a', [1.0, 1.0, 0.16], [0, 0, 4.25]],
            ['block', col, [0.78, 0.78, 0.95], [0, 0, 4.82], {'glow': glow}],
            ['cone', '#24242a', 0.72, 0.55, [0, 0, 5.57]],
            ['block', '#24242a', [0.7, 0.7, 0.3], [0, 0, 0.15]]]

THINGS = {'lamp_on': lantern('#ffd36a', 5), 'lamp_dim': lantern('#b8904a', 1), 'lamp_off': lantern('#4a4b52', 0)}

PLACES = {
    'LampStreet': dict(kind='outdoor', ground='pavers', backdrop='houses', props=[
        ['lamp_on', -12, 6.5, 0], ['lamp_on', -8, 7, 0], ['lamp_off', -4.5, 7, 0, {'name': 'dark_lamp'}],
        ['lamp_on', 0, 7, 0], ['lamp_on', 8, 7, 0], ['lamp_on', 12, 6.5, 0],
        ['lamp_on', 4, 4.6, 0, {'name': 'gpa_lamp', 's': 1.15}],
        ['lamp_dim', -9.5, 2.5, 0, {'name': 'my_lamp'}],
        ['bench', 10.5, 1, -90], ['bush', -12.5, -2, 0], ['bush', 12.5, 4, 0]]),
    'GrandpaRoom': dict(wall='#7a5a40', lower='#4a3426', floor='wood', light='warm', windows=[-6], props=[
        ['sofa', 1, 6.6, 0, {'color': '#7a2f2f'}], ['armchair', -11, 0, 90, {'color': '#5a4a8a'}],
        ['floor_lamp', -11.5, 3.5, 0], ['bookshelf', 10, 6.9, 0], ['coffee_table', 1, 4.2, 0],
        ['picture', -3, 7.9, 0, {'z': 6.2}], ['picture', 5, 7.9, 0, {'z': 6.6, 'color': '#3a6a8a'}],
        ['clock', 9.8, 7.9, 0, {'z': 8.2}], ['rug', 0, 0, 0, {'color': '#8a5a3a', 'w': 11, 'd': 7}],
        ['plant', 12, 2, 0]]),
}

ME_S, GP_S = [-2.6, 0.2], [2.6, -0.4]     # street
ME_R, GP_R = [-2.0, -0.6], [2.4, 0.3]     # Grandpa's room


def A(who, at, **kw): return dict(who=who, at=at, **kw)
def S(text, cam, subject, actors, set_, **kw):
    mx = 0.68 if set_ == 'LampStreet' else 0.55  # dusk blue, not pitch black: faces stay readable
    return dict(text=text, set=set_, cam=cam, subject=subject, mood=kw.pop('mood', 'night'), moodx=[mx, mx], actors=actors,
                move=kw.pop('move', 'creep'), **kw)

ST, RM = 'LampStreet', 'GrandpaRoom'
lines = [
    S('In our town, everyone gets a lamp.', 'ews', 'Me',
      [A('Me', [-6.5, -0.6], walkTo=ME_S, anim='walk', face='neutral', yaw=90)], ST, move='reveal_push'),
    S('It burns as long as someone remembers you.', 'ins', 'Me', [A('Me', ME_S, anim='idle', face='neutral', yaw=40)],
      ST, focus='gpa_lamp', move='push'),
    S('Forget a person, and their lamp goes dark.', 'ins', 'Me', [A('Me', ME_S, anim='idle', face='worried', yaw=40)],
      ST, focus='dark_lamp', move='drift'),
    S("Grandpa's lamp is the brightest on our street.", 'worm', 'Me',
      [A('Me', ME_S, anim='idle', face='smile', yaw=35, look=[0.4, 0.5])], ST, aimUp=True),
    S('He tells the same three stories every night.', 'two', 'Grandpa',
      [A('Grandpa', GP_R, anim='talk', face='smile', talk=[0, 99], yaw=-35),
       A('Me', ME_R, anim='idle', face='smile', yaw=35)], RM),
    S('I know them all by heart.', 'ecu', 'Me', [A('Me', ME_R, anim='idle', face='grin', yaw=20)], RM),
    S('Tonight, he forgot my name.', 'cu', 'Grandpa',
      [A('Grandpa', GP_R, anim='think', face='think', yaw=-25), A('Me', ME_R, anim='idle', face='worried', yaw=35)],
      RM, cut='hard', sfx=['heartbeat@0.2']),
    S('He smiled anyway, and called me Sam.', 'mcu', 'Grandpa',
      [A('Grandpa', GP_R, anim='talk', face='smile', talk=[0, 99], yaw=-25),
       A('Me', ME_R, anim='idle', face='worried', yaw=35)], RM, side=-1),
    S('Sam was my dad.', 'cu', 'Me', [A('Me', ME_R, anim='idle', face='sad', yaw=15, look=[0, -0.4])], RM, cut='hard'),
    S('I ran outside to check his lamp.', 'ws', 'Me',
      [A('Me', [-6, -1.5], walkTo=[0.5, 0.5], anim='run', face='scared', yaw=60)], ST, move='drift'),
    S('It was still bright.', 'ins', 'Me', [A('Me', [0.5, 0.5], anim='idle', face='worried', yaw=40)],
      ST, focus='gpa_lamp', move='push'),
    S('Mine was flickering.', 'ins', 'Me', [A('Me', [0.5, 0.5], anim='idle', face='shock', yaw=-60)],
      ST, focus='my_lamp', move='crash_in', cut='hard'),
    S('So I sat with him and told his stories back.', 'high', 'Me',
      [A('Me', ME_R, anim='talk', face='sad', talk=[0, 99], yaw=35),
       A('Grandpa', GP_R, anim='idle', face='smile', yaw=-35)], RM),
    S('Keep my lamp lit, Grandpa.', 'ecu', 'Me', [A('Me', ME_R, anim='idle', face='sad', talk=[0, 99], yaw=20)], RM),
]
t = 0.0
for s in lines:  # rough times; the voice step stretches each shot to its spoken line
    d = max(1.2, 0.2 * len(s['text'].split()) + 0.35)  # ~4.4 words/s; the voice step stretches if needed
    s['t0'], s['t1'] = round(t, 2), round(t + d, 2); t += d

json.dump(dict(dur=round(t, 2), voice='viral_male', keys=['dark', 'brightest', 'forgot', 'Sam', 'dad', 'flickering', 'lit'],
               music=[[0, 'suspense'], [0.28, 'warm'], [0.45, 'suspense'], [0.62, 'sad']],
               cast=CAST, things=THINGS, places=PLACES, shots=lines),
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'timed.json'), 'w', encoding='utf8'), indent=1)
print('timed.json:', len(lines), 'shots,', round(t, 1), 's')
