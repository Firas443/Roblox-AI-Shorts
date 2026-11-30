"""Voice for a project with Kokoro TTS (free, Apache 2.0, runs on CPU or GPU).

  python kit/blox/voice.py PROJECTDIR

Reads PROJECTDIR/timed.json (written by shots.py), speaks each shot's `text` (words in brackets are skipped),
then fits the shots to the voice: a shot that is shorter than its line (+ a small pause) is lengthened and every
later shot moves along. Writes:
  vo.wav       the voice track, 24 kHz mono
  words.json   [[word, start_s, end_s], ...] from Kokoro's word timestamps (captions + lip-sync follow it)
  timed.json   re-timed shots (shot-local times such as faceAt, animAt and talk stay as they are)
  voice/       one cached wav + json per line, so unchanged lines are not spoken again

Voice: timed.json "voice" (default "viral_male"); "emotion" (default 1.4) scales the per-line ups and downs, a shot's "voice" overrides it. Speed: timed.json "voice_speed" (1.0).
"viral" / "viral_male": Edge neural voices tuned like viral Roblox story narrators (Emma / Brian, needs internet;
falls back to Kokoro af_heart offline). Any Edge id also works, e.g. "en-US-GuyNeural". Kokoro voices:
American voices start with a (af_heart, af_bella, af_nicole, am_michael, am_fenrir, am_puck),
British with b (bf_emma, bf_isabella, bm_george, bm_fable). Full list: huggingface.co/hexgrad/Kokoro-82M (VOICES.md).
"""
import hashlib, json, os, re, sys
import numpy as np

SR = 24000
PAD_IN, PAD_OUT = 0.05, 0.12  # silence before each line inside its shot, and the pause after it (snappy)


def spoken(text):
    return re.sub(r'\([^)]*\)|\[[^\]]*\]', '', text).strip()


# Edge neural voices (free, need internet), tuned like the viral Roblox story narrators: (voice, rate, pitch)
EDGE_PRESETS = {'viral': ('en-US-EmmaNeural', '+12%', '+30Hz'), 'viral_male': ('en-US-BrianNeural', '+18%', '+25Hz'),
                'expressive_male': ('en-US-AndrewMultilingualNeural', '+15%', '+20Hz')}
HYPE = {'angry', 'shock', 'scared', 'laugh', 'grin'}   # line faces that make the read punchier
LOW = {'sad', 'worried'}                                # ... slower and lower


def line_prosody(text, i, n, faces=(), emotion=1.4):
    """(rate %, pitch Hz) for one line: the hook and '!' push faster/higher, '?' lifts, '...' slows down,
    short lines punch, neutral lines alternate so the read never drones; the shot's faces add mood."""
    r = p = 0.0; s = text.rstrip("\"')] "); nw = len(text.split())
    if i == 0: r += 6; p += 8
    if s.endswith('!'): r += 10; p += 16
    elif s.endswith('?'): r += 4; p += 12
    elif s.endswith('...') or s.endswith('…'): r -= 12; p -= 6
    elif nw <= 4: r += 4; p += 6
    else: p += (5, -3, 2, -5)[i % 4]
    if re.search(r'[A-Z]{2,}', text): r -= 2; p += 8
    if set(faces) & HYPE: r += 6; p += 8
    elif set(faces) & LOW: r -= 8; p -= 8
    if i == n - 1 and not s.endswith('!'): r -= 4; p -= 3
    # cap so excited lines stay natural (no chipmunk), sad lines stay clear
    return max(-15, min(15, round(r * emotion))), max(-14, min(22, round(p * emotion)))
# bright, close "TikTok narrator" sound; post.py sets the final level
EDGE_POLISH = ('highpass=f=90,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3200:t=q:w=1.2:g=3.5,treble=g=4:f=7000,'
               'acompressor=threshold=-20dB:ratio=4:attack=4:release=60:makeup=3')
FALLBACK = 'af_heart'  # Kokoro voice used when the Edge voice can't be reached (offline)


def is_edge(voice): return voice in EDGE_PRESETS or 'Neural' in voice


def edge_audio(text, voice, speed, prosody=(0, 0)):
    """Speak one line with an Edge voice -> (float32 audio at SR, [[word, start, end], ...])."""
    import asyncio, subprocess, edge_tts
    v, rate, pitch = EDGE_PRESETS.get(voice, (voice, '+0%', '+0Hz'))
    rate = f'{int(rate.rstrip("%")) + round((speed - 1) * 100) + prosody[0]:+d}%'
    pitch = f'{int(pitch.lower().rstrip("hz")) + prosody[1]:+d}Hz'

    async def go():
        try: comm = edge_tts.Communicate(text, v, rate=rate, pitch=pitch, boundary='WordBoundary')
        except TypeError: comm = edge_tts.Communicate(text, v, rate=rate, pitch=pitch)
        mp3, words = bytearray(), []
        async for ch in comm.stream():
            if ch['type'] == 'audio': mp3 += ch['data']
            elif ch['type'] == 'WordBoundary':
                s = ch['offset'] / 1e7; words.append([ch['text'], round(s, 3), round(s + ch['duration'] / 1e7, 3)])
        return bytes(mp3), words
    import time
    for k in range(4):
        try:
            mp3, words = asyncio.run(go())
            if mp3: break
            raise RuntimeError('no audio from Edge')
        except Exception as e:
            if k == 3: raise
            print(f'  Edge retry {k + 1} ({type(e).__name__})', flush=True); time.sleep(2 + 3 * k)
    ff = os.environ.get('FFMPEG') or 'ffmpeg'
    r = subprocess.run([ff, '-v', 'error', '-i', 'pipe:0', '-af', EDGE_POLISH, '-ac', '1', '-ar', str(SR), '-f', 'f32le', 'pipe:1'],
                       input=mp3, capture_output=True, check=True)
    a = np.frombuffer(r.stdout, np.float32).copy()
    # trim Edge's built-in lead-in / tail silence (keeps the read tight); shift word times to match
    loud = np.flatnonzero(np.abs(a) > 0.02)
    if len(loud):
        i0 = max(0, loud[0] - int(0.03 * SR)); i1 = min(len(a), loud[-1] + int(0.06 * SR))
        a = a[i0:i1]; dt = i0 / SR
        words = [[w, round(max(0.0, s0 - dt), 3), round(max(0.0, s1 - dt), 3)] for w, s0, s1 in words]
    return a, words


def line_audio(pipes, text, voice, speed, cache, prosody=(0, 0)):
    key = hashlib.sha1(f'{voice}|{speed}|{prosody}|{text}'.encode('utf8')).hexdigest()[:16]
    wp, jp = os.path.join(cache, key + '.npy'), os.path.join(cache, key + '.json')
    if os.path.exists(wp) and os.path.exists(jp):
        return np.load(wp), json.load(open(jp, encoding='utf8'))
    if is_edge(voice):
        try:
            audio, words = edge_audio(text, voice, speed, prosody)
            src = text.split()
            if len(src) == len(words):
                for i, w in enumerate(src): words[i][0] = w
            np.save(wp, audio); json.dump(words, open(jp, 'w', encoding='utf8'))
            return audio, words
        except Exception as e:
            print(f'  Edge voice failed ({type(e).__name__}: {e}); using Kokoro {FALLBACK} for this line', flush=True)
            voice = FALLBACK
            key = hashlib.sha1(f'{voice}|{speed}|{text}'.encode('utf8')).hexdigest()[:16]
            wp, jp = os.path.join(cache, key + '.npy'), os.path.join(cache, key + '.json')
            if os.path.exists(wp) and os.path.exists(jp):
                return np.load(wp), json.load(open(jp, encoding='utf8'))
    lang = voice[0] if voice[0] in 'ab' else 'a'
    if lang not in pipes:
        from kokoro import KPipeline
        pipes[lang] = KPipeline(lang_code=lang)
    chunks, words, t = [], [], 0.0
    for r in pipes[lang](text, voice=voice, speed=speed):
        a = r.audio
        if a is None: continue
        a = a.detach().cpu().numpy() if hasattr(a, 'detach') else np.asarray(a)
        a = a.astype(np.float32).reshape(-1)
        toks = getattr(r, 'tokens', None) or []
        got = False
        for tk in toks:
            w = (tk.text or '').strip()
            if not w or not re.search(r'\w', w): continue
            if tk.start_ts is None or tk.end_ts is None: continue
            words.append([w, round(t + tk.start_ts, 3), round(t + tk.end_ts, 3)]); got = True
        if not got:  # no timestamps from this chunk: spread its words across the chunk
            ws = [w for w in (getattr(r, 'graphemes', '') or '').split() if re.search(r'\w', w)]
            d = len(a) / SR
            for i, w in enumerate(ws): words.append([w, round(t + d * i / len(ws), 3), round(t + d * (i + 1) / len(ws), 3)])
        chunks.append(a); t += len(a) / SR
    audio = np.concatenate(chunks) if chunks else np.zeros(1, np.float32)
    # attach trailing punctuation from the text to the caption words ("Sam" -> "Sam.")
    src = text.split()
    if len(src) == len(words):
        for i, w in enumerate(src): words[i][0] = w
    np.save(wp, audio); json.dump(words, open(jp, 'w', encoding='utf8'))
    return audio, words


def main(d):
    tp = os.path.join(d, 'timed.json'); sp = json.load(open(tp, encoding='utf8'))
    base_voice = sp.get('voice', 'viral_male'); speed = float(sp.get('voice_speed', 1.0))
    cache = os.path.join(d, 'voice'); os.makedirs(cache, exist_ok=True)
    pipes, lines = {}, []
    emotion = float(sp.get('emotion', 1.4))  # 0 = flat read, 1.4 = default, 2 = very dramatic
    spoken_ix = [i for i, s in enumerate(sp['shots']) if spoken(s['text'])]
    for i, s in enumerate(sp['shots']):
        txt = spoken(s['text'])
        if not txt: lines.append(None); continue
        faces = [x for a in s.get('actors', []) for x in [a.get('face')] + [f for _, f in a.get('faceAt', [])] if x]
        pr = line_prosody(txt, spoken_ix.index(i), len(spoken_ix), faces, emotion) if emotion else (0, 0)
        v = s.get('voice', base_voice)
        a, w = line_audio(pipes, txt, v, speed, cache, pr if is_edge(v) else (0, 0))
        lines.append((a, w)); print(f'  {i:3d} {len(a) / SR:5.2f} s  {pr[0]:+3d}% {pr[1]:+3d}Hz  {txt[:50]}', flush=True)
    # re-time: each shot at least as long as its line + pauses; later shots move along
    t, moved = 0.0, 0
    for s, ln in zip(sp['shots'], lines):
        dur = s['t1'] - s['t0']
        need = (PAD_IN + len(ln[0]) / SR + PAD_OUT) if ln else 0.0
        nd = max(dur, need)
        if abs(nd - dur) > 1e-3 or abs(s['t0'] - t) > 1e-3: moved += 1
        s['t0'], s['t1'] = round(t, 3), round(t + nd, 3); t += nd
    sp['dur'] = round(max(sp['dur'], t) if moved == 0 else t, 3)
    total = np.zeros(int(np.ceil(sp['dur'] * SR)) + SR, np.float32); words = []
    for s, ln in zip(sp['shots'], lines):
        if not ln: continue
        a, w = ln; o = s['t0'] + PAD_IN; k = int(o * SR)
        total[k:k + len(a)] += a[:len(total) - k]
        words += [[x, round(o + a0, 3), round(o + a1, 3)] for x, a0, a1 in w]
    total = total[:int(np.ceil(sp['dur'] * SR))]
    pk = float(np.abs(total).max() or 1.0); total = total / pk * 0.89  # about -1 dBFS; post levels and mixes it
    from scipy.io import wavfile
    wavfile.write(os.path.join(d, 'vo.wav'), SR, (total * 32767).astype(np.int16))
    json.dump(words, open(os.path.join(d, 'words.json'), 'w', encoding='utf8'))
    json.dump(sp, open(tp, 'w', encoding='utf8'), indent=1)
    open(os.path.join(d, '.voice_kokoro'), 'w').write(base_voice)
    print(f'voice: {len(words)} words, {sp["dur"]:.2f} s, {moved} shots re-timed to fit the voice')


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(os.path.abspath(sys.argv[1]))
