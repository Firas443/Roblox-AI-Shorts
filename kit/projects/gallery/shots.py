"""Gallery: every new pose (ms) and every new face (cu), one per second, for checking."""
import json, os
NEW_ANIMS = ['clap', 'thumbs_up', 'salute', 'arms_open', 'hands_hips', 'bow', 'peek', 'crouch', 'reach_up', 'push', 'pull',
             'pray', 'yawn', 'scratch_head', 'phone', 'read', 'wipe_tears', 'flinch', 'slump', 'surrender', 'head_tilt',
             'what', 'dance', 'sit_floor', 'hug_knees', 'stomp', 'shiver', 'point_up', 'hands_on_head', 'cover_mouth',
             'fist_pump', 'kick', 'wave_both', 'sneak', 'flee', 'hold', 'carry', 'give', 'hug', 'cry', 'kneel', 'look_back']
NEW_FACES = ['surprised', 'excited', 'love', 'wink', 'confused', 'disgust', 'sleepy', 'bored', 'determined', 'evil',
             'nervous', 'proud', 'pout', 'grimace', 'cry', 'shy']
CAST = {'Me': dict(skin=[0.96, 0.8, 0.62], shirt=[0.2, 0.62, 0.78], pants=[0.22, 0.22, 0.3], hair='spiky', hair_color=[0.28, 0.16, 0.08])}
shots, t = [], 0.0
for a in NEW_ANIMS:
    shots.append(dict(text=f'[{a}]', set='Park', cam='mls', subject='Me', mood='sunny', moodx=[1, 1], move='lock', gestures=False, reframe=False,
                      actors=[dict(who='Me', at=[0.2, 0.3], anim=a, face='neutral', yaw=25)], t0=t, t1=t + 1.0)); t += 1.0
for f in NEW_FACES:
    shots.append(dict(text=f'[{f}]', set='Park', cam='cu', subject='Me', mood='sunny', moodx=[1, 1], move='lock', gestures=False, reframe=False,
                      actors=[dict(who='Me', at=[0.2, 0.3], anim='idle', face=f, yaw=0)], t0=t, t1=t + 1.0)); t += 1.0
json.dump(dict(dur=t, cast=CAST, shots=shots, whip=False, ambience=False), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'timed.json'), 'w'), indent=1)
print('gallery', len(shots), 'shots')
