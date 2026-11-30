"""Reviewer: checks a finished short for mistakes, pacing, closeness, motion and the hook, and lays out every shot
for a human (or Claude) to judge coherence and interest.
python review.py PROJECTDIR            -> PROJECTDIR/review.md + review_sheet.jpg
python review.py PROJECTDIR --deep     also transcribes the final audio (faster-whisper) to check the voice says the script
Reads timed.json, words.json, shotinfo.json + match.txt + clash.txt (compile), frames/ (render), out/<name>.mp4 (post).
"""
import os, sys, json, re, subprocess, statistics
import numpy as np
# Low-res preview (run.py <proj> preview) reads its own frames and writes <name>_preview files; the final render uses the defaults.
FRAMES = os.environ.get('BLOX_FRAMES', 'frames'); TAG = os.environ.get('BLOX_TAG', '')
from PIL import Image, ImageDraw, ImageFont

FPS = 30
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)


def lines(p):
    return [x for x in open(p, encoding='utf8').read().split('\n') if x.strip()] if os.path.exists(p) else []


def ff():
    return os.environ.get('FFMPEG') or 'ffmpeg'


def grab(mp4, t, w=240):
    r = subprocess.run([ff(), '-v', 'error', '-ss', f'{t:.3f}', '-i', mp4, '-frames:v', '1', '-vf', f'scale={w}:-2',
                        '-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True)
    import io
    return Image.open(io.BytesIO(r.stdout)).convert('RGB') if r.stdout else Image.new('RGB', (w, int(w * 16 / 9)))


def motion(d, f0, f1):
    """Mean picture change per frame (0-255 gray, small size) inside one shot, from the rendered frames."""
    prev, diffs = None, []
    for f in range(f0, f1, 3):
        p = os.path.join(d, FRAMES, f'{f:05d}.jpg')
        if not os.path.exists(p): continue
        im = Image.open(p); im.draft('L', (135, 240)); a = np.asarray(im.convert('L').resize((90, 160)), np.float32)
        if prev is not None: diffs.append(float(np.abs(a - prev).mean()) / 3)
        prev = a
    return (sum(diffs) / len(diffs)) if diffs else None, prev


def table_row(r):
    s = r['s']; sz = '' if r['sz'] is None else f"{r['sz']:.2f}"; mo = '' if r['mo'] is None else f"{r['mo']:.1f}"
    return (f"| {r['i']} | {s['t0']:.1f} | {s['t1'] - s['t0']:.1f} | {r['tr']} | {' > '.join(map(str, r['cams']))} | "
            f"{sz} | {mo} | {s['text']} | {'; '.join(r['flags'])} |")


def loudness(mp4):
    r = subprocess.run([ff(), '-hide_banner', '-i', mp4, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True)
    m = re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)
    return float(m[-1]) if m else None


def main(d, deep=False):
    sp = json.load(open(os.path.join(d, 'timed.json'), encoding='utf8')); shots = sp['shots']
    words = json.load(open(os.path.join(d, 'words.json'), encoding='utf8')) if os.path.exists(os.path.join(d, 'words.json')) else []
    info = json.load(open(os.path.join(d, 'shotinfo.json'), encoding='utf8')) if os.path.exists(os.path.join(d, 'shotinfo.json')) else []
    name = os.path.basename(os.path.normpath(d)); mp4 = os.path.join(d, 'out', name + TAG + '.mp4')
    match, clash = lines(os.path.join(d, 'match.txt')), lines(os.path.join(d, 'clash.txt'))
    import post
    trans = {c: k for c, k, _ in post.transitions(sp)}
    dur = sp['dur']; nfr = int(round(dur * FPS))
    R = []   # report lines
    fails, warns = [], []

    # ---------- per shot ----------
    rows = []
    for i, s in enumerate(shots):
        f0, f1 = int(round(s['t0'] * FPS)), int(round(s['t1'] * FPS))
        mo, last = motion(d, f0, f1)
        inf = info[i] if i < len(info) else {}
        tr = 'start' if i == 0 else trans.get(f0, 'cut' if s.get('cut') in (None, 'cut', 'hard') else s['cut'])
        flags = []
        if inf.get('misses'): flags.append('NOT SHOWN: ' + ', '.join(inf['misses']))
        sz = inf.get('size_med')
        if sz is not None and sz < 0.30 and s.get('cam') != 'ins': flags.append(f'far ({sz:.2f} of frame tall)')
        if mo is not None and mo < 0.6 and s['t1'] - s['t0'] > 1.5: flags.append(f'frozen (motion {mo:.2f})')
        if s['t1'] - s['t0'] > 6.0: flags.append(f'long shot {s["t1"] - s["t0"]:.1f} s')
        if inf.get('face_in') is not None and inf['face_in'] < 0.6 and s.get('cam') not in ('ins', 'top'): flags.append('subject face off frame')
        rows.append(dict(i=i, s=s, mo=mo, sz=sz, tr=tr, flags=flags, cams=inf.get('cams', [s.get('cam')])))

    # ---------- hard checks ----------
    if match: fails.append(f'{len(match)} line(s) name something that is not clearly on screen (match.txt)')
    if clash: fails.append(f'{len(clash)} frames where characters overlap (clash.txt)')
    nf = len([f for f in os.listdir(os.path.join(d, FRAMES)) if f.endswith('.jpg') and os.path.getsize(os.path.join(d, FRAMES, f)) > 0]) if os.path.isdir(os.path.join(d, FRAMES)) else 0
    if nf < nfr - 1: fails.append(f'only {nf}/{nfr} frames rendered')
    if not os.path.exists(mp4): fails.append('no final video (run post)')
    lufs = loudness(mp4) if os.path.exists(mp4) else None
    if lufs is not None and abs(lufs + 14) > 1.5: warns.append(f'loudness {lufs:.1f} LUFS (target -14)')
    gaps = [(a[2], b[1]) for a, b in zip(words, words[1:]) if b[1] - a[2] > 1.2]
    if gaps: warns.append(f'{len(gaps)} silent gap(s) over 1.2 s in the voice (first at {gaps[0][0]:.1f} s)')
    dark = []
    for r in rows:
        f = int(round((r['s']['t0'] + r['s']['t1']) / 2 * FPS)); p = os.path.join(d, FRAMES, f'{f:05d}.jpg')
        if os.path.exists(p):
            im = Image.open(p); im.draft('L', (135, 240)); m = np.asarray(im.convert('L'), np.float32).mean()
            if m < 28: dark.append(r['i'])
    if dark: warns.append(f'very dark shot(s): {dark}')
    if deep and os.path.exists(mp4):
        try:
            from faster_whisper import WhisperModel
            import librosa, difflib
            a, _ = librosa.load(mp4, sr=16000)
            seg, _ = WhisperModel('small', device='cpu', compute_type='int8').transcribe(a, word_timestamps=True, language='en')
            hw = [(re.sub(r"[^\w']", '', x.word).lower(), x.start) for s_ in seg for x in s_.words]
            kw = [(re.sub(r"[^\w']", '', w[0]).lower(), w[1]) for w in words]
            sm = difflib.SequenceMatcher(a=[x[0] for x in kw], b=[x[0] for x in hw], autojunk=False)
            ok = sum(b.size for b in sm.get_matching_blocks()); off = [kw[b.a + k][1] - hw[b.b + k][1] for b in sm.get_matching_blocks() for k in range(b.size)]
            heard = ok / max(1, len(kw))
            R.append(f'- Voice check (Whisper): {heard:.0%} of script words heard; caption offset median {statistics.median(off) if off else 0:+.2f} s')
            if heard < 0.9: fails.append(f'voice says only {heard:.0%} of the script words (mispronounced or wrong line)')
            if off and abs(statistics.median(off)) > 0.15: fails.append(f'captions out of sync by {statistics.median(off):+.2f} s')
        except Exception as e:
            R.append(f'- Voice check skipped ({type(e).__name__}: {e})')

    # ---------- pacing, closeness, motion, hook ----------
    durs = [s['t1'] - s['t0'] for s in shots]
    eff = [k for k in trans.values()]
    per_min = len(eff) / (dur / 60)
    far_t = sum(r['s']['t1'] - r['s']['t0'] for r in rows if r['sz'] is not None and r['sz'] < 0.30 and r['s'].get('cam') != 'ins')
    close_t = sum(r['s']['t1'] - r['s']['t0'] for r in rows if r['sz'] is not None and r['sz'] >= 0.55)
    mos = [r['mo'] for r in rows if r['mo'] is not None]
    frozen = [r['i'] for r in rows if any(f.startswith('frozen') for f in r['flags'])]
    wps = len(words) / dur if dur else 0
    first_end = next((w[2] for w in words if re.search(r'[.!?]$', w[0])), None)
    sent = re.split(r'(?<=[.!?])\s+', ' '.join(re.sub(r'\([^)]*\)|\[[^\]]*\]', '', s['text']) for s in shots))
    longest = max(sent, key=lambda x: len(x.split())) if sent else ''

    if statistics.median(durs) < 2.6: warns.append(f'median shot {statistics.median(durs):.1f} s: too choppy (aim 3-5 s, 2-3 lines per shot)')
    if per_min > 14: warns.append(f'{per_min:.0f} effect transitions per minute (aim <= 12)')
    if len(set(eff)) < min(3, len(eff)): warns.append(f'transitions all look alike: {sorted(set(eff))}')
    if far_t / dur > 0.25: warns.append(f'{far_t / dur:.0%} of the video is far shots (subject under 30 % of frame height; aim <= 25 %)')
    if frozen: warns.append(f'frozen-looking shots: {frozen}')
    s0 = shots[0]; plain = {'idle', 'talk', 'wave', 'walk', 'smile', 'cross_arms'}
    striking = (any(a.get('fx') for a in s0['actors']) or s0.get('cam') in ('ins', 'worm', 'ecu') or s0.get('flash')
                or s0.get('crowd') or any(a.get('hold') for a in s0['actors'])
                or any(a.get('anim', 'idle') not in plain or a.get('face', 'neutral') not in ('neutral', 'smile', 'grin') for a in s0['actors']))
    if not striking: warns.append('cold open is ordinary (people standing/waving): open on the most striking image of the story '
                                  '(the strange rule happening, a shock face, the creature, the object), then explain')
    if durs[0] > 4.5: warns.append(f'first shot {durs[0]:.1f} s: the hook should land within ~3 s')
    if first_end and first_end > 3.5: warns.append(f'first sentence ends at {first_end:.1f} s (hook within ~3 s)')
    if len(longest.split()) > 12: warns.append(f'long sentence ({len(longest.split())} words): "{longest[:60]}"')

    score = 100 - 25 * len(fails) - 6 * len(warns)
    R = [f'# Review: {name}', '',
         f'**Auto score {max(0, score)}/100** ({len(fails)} must-fix, {len(warns)} warnings). '
         'Must-fix items block posting; then do the coherence + interest pass below with review_sheet.jpg.', '',
         '## Must fix'] + ([f'- {x}' for x in fails] or ['- none']) + ['', '## Warnings'] + ([f'- {x}' for x in warns] or ['- none']) + [
        '', '## Numbers',
        f'- Length {dur:.1f} s, {len(shots)} shots, median shot {statistics.median(durs):.1f} s (aim 3-5 s), {wps:.1f} words/s',
        f'- Transitions: {len(eff)} effects ({per_min:.0f}/min): ' + ', '.join(f'{k} x{eff.count(k)}' for k in sorted(set(eff))) + f'; {len(shots) - 1 - len(eff)} plain cuts',
        f'- Closeness: close (subject >= 55 % of frame) {close_t / dur:.0%} of the time, far (< 30 %) {far_t / dur:.0%}',
        f'- Motion: median {statistics.median(mos) if mos else 0:.2f} (frozen < 0.6)',
        f'- Loudness {lufs if lufs is not None else "?"} LUFS',
        f'- Hook: first line "{shots[0]["text"]}" ({durs[0]:.1f} s)', ''] + R + [
        '', '## Shots',
        '| # | time | len | in | camera | size | motion | line | flags |', '|---|---|---|---|---|---|---|---|---|'] + [
        table_row(r) for r in rows] + [
        '', '## Coherence + interest pass (judge from review_sheet.jpg, score each 1-10, fix anything under 7)',
        '1. **Story makes sense:** each shot shows what its line says, pronouns point at something on screen ("it" = the thing just shown), places and time order are clear, the ending pays off the opening rule.',
        '2. **Characters are consistent:** same look, the right person reacts, faces match the emotion of the line.',
        '3. **Hook:** the first 2-3 s show the strange rule or a striking image, not an empty street.',
        '4. **Interest:** a new image or move at least every ~2-3 s, faces close enough to read, the camera never feels stuck far away, the visual payoff of each beat is on screen.',
        '5. **Mistakes:** nothing floating or clipping, nobody cut off at the frame edge, captions readable, no wrong set, no leftover props from another story.',
        '6. **Ending:** the last shot lands the twist/callback and holds long enough to read.']
    open(os.path.join(d, f'review{TAG}.md'), 'w', encoding='utf8').write('\n'.join(R))

    # ---------- contact sheet ----------
    if os.path.exists(mp4):
        TW, TH = 180, 320; PW = 360; rows_im = []
        try: fnt = ImageFont.truetype('arial.ttf', 15); fb = ImageFont.truetype('arialbd.ttf', 16)
        except Exception: fnt = fb = ImageFont.load_default()
        for r in rows:
            s = r['s']; row = Image.new('RGB', (PW + 3 * TW, TH), (18, 20, 26)); dr = ImageDraw.Draw(row)
            for k, x in enumerate((0.15, 0.5, 0.85)):
                row.paste(grab(mp4, s['t0'] + (s['t1'] - s['t0']) * x, TW).resize((TW, TH)), (PW + k * TW, 0))
            bad = any(f.startswith('NOT SHOWN') for f in r['flags'])
            dr.text((10, 8), f'#{r["i"]}  {s["t0"]:.1f}-{s["t1"]:.1f} s  in: {r["tr"]}', font=fb, fill=(255, 220, 0))
            dr.text((10, 32), ' > '.join(map(str, r['cams'])) + f'   size {r["sz"] if r["sz"] is not None else "?"}', font=fnt, fill=(180, 190, 210))
            y, line = 60, ''
            for w in s['text'].split():
                if fnt.getlength(line + ' ' + w) > PW - 20: dr.text((10, y), line, font=fnt, fill=(255, 255, 255)); y += 20; line = w
                else: line = (line + ' ' + w).strip()
            dr.text((10, y), line, font=fnt, fill=(255, 255, 255)); y += 30
            for f_ in r['flags']:
                dr.text((10, y), '! ' + f_, font=fnt, fill=(255, 90, 80) if bad or 'far' in f_ or 'frozen' in f_ else (255, 170, 60)); y += 20
            rows_im.append(row)
        sheet = Image.new('RGB', (PW + 3 * TW, TH * len(rows_im)), (0, 0, 0))
        for k, im in enumerate(rows_im): sheet.paste(im, (0, k * TH))
        sheet.save(os.path.join(d, f'review_sheet{TAG}.jpg'), quality=85)
    print(f'review: score {max(0, score)}/100, {len(fails)} must-fix, {len(warns)} warnings')
    for x in fails: print('  MUST FIX', x)
    for x in warns: print('  warn', x)


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(os.path.abspath(sys.argv[1]), deep='--deep' in sys.argv)
