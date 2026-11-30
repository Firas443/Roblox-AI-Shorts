"""Compile an episode (timed.json) into a keyframed .blend.
blender -b --factory-startup -P compile.py -- EPDIR [--frames a,b,c --still OUT_DIR]
Writes EPDIR/scene.blend (render with render_par.py) and EPDIR/clash.txt (body/prop overlap gate).
"""
import bpy, sys, os, json, math, random, re, time as _time
_TT = [_time.time()]
def _tick(label):
    """Phase timer: compile.log shows where the minutes go."""
    now = _time.time(); print(f'[time] {label}: {now - _TT[-1]:.1f} s (total {now - _TT[0]:.0f} s)', flush=True); _TT.append(now)
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sets, chars, keys

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
EP = os.path.abspath(argv[0])
SPEC = json.load(open(os.path.join(EP, 'timed.json'), encoding='utf8'))
WORDS = json.load(open(os.path.join(EP, 'words.json'), encoding='utf8'))
FPS = 30; N = int(math.ceil(SPEC['dur'] * FPS))
# cast presets: CAST = {'Me': dict(preset='gamer_kid')} takes that roster look; any key given next to it overrides it
_ROSTER_P = os.path.join(os.path.dirname(HERE), 'cast', 'roster.json')
ROSTER = json.load(open(_ROSTER_P, encoding='utf8')) if os.path.exists(_ROSTER_P) else {}
for _nm, _sp in list(SPEC['cast'].items()):
    if _sp.get('preset'):
        if _sp['preset'] not in ROSTER: print(f'[cast] {_nm}: unknown preset {_sp["preset"]!r}'); continue
        _b = {k: v for k, v in ROSTER[_sp['preset']].items() if k != 'role'}
        _b.update({k: v for k, v in _sp.items() if k != 'preset'}); SPEC['cast'][_nm] = _b
import places as _places
_LIB = os.path.join(os.path.dirname(HERE), 'things', 'library.json')   # things built for earlier stories, reusable
_places.register_things({**(json.load(open(_LIB, encoding='utf8')) if os.path.exists(_LIB) else {}), **SPEC.get('things', {})})
PLACES = SPEC.get('places', {})   # the story's own places (specs, see places.py); built-in names need none
_used = []
for _s in SPEC['shots']:
    if _s['set'] not in _used: _used.append(_s['set'])
ORIG = {nm: Vector((i * 400, 0, 0)) for i, nm in enumerate(_used)}   # only the places this story uses
OFF = Vector((0, 0, -2000))  # parked actors
H = chars.HEAD_C[2] if hasattr(chars, 'HEAD_C') else 4.5  # real R6 head centre at scale 1

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, x): return a + (b - a) * x
def yawdir(yaw):  # yaw 0 = facing -Y, + = counter-clockwise
    r = math.radians(yaw); return Vector((math.sin(r), -math.cos(r), 0))

# ---------- scene ----------
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
sets.setup_render(sc)
sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = N - 1
for nm, o in ORIG.items(): sets.build_set(nm, origin=tuple(o), spec=PLACES.get(nm))

_tick('scene + places')
# ---------- crowd: background extras for shots with crowd=n (n <= 8), looks and acting from crowdMood ----------
OUTDOOR = {'Street', 'MusicRow', 'TownPool', 'Park', 'Backyard', 'Playground', 'SchoolFront', 'BusStop'}
def is_outdoor(setname):
    sp_ = PLACES.get(setname) or {}
    return setname in OUTDOOR or sp_.get('kind') == 'outdoor' or sp_.get('base') in OUTDOOR
CROWD_N = min(8, max([int(s_.get('crowd', 0)) for s_ in SPEC['shots']] + [0]))
_cr = random.Random('crowd')
SKINS = [(0.96, 0.8, 0.62), (0.9, 0.72, 0.56), (0.72, 0.5, 0.34), (0.55, 0.36, 0.24), (0.4, 0.26, 0.18), (0.98, 0.86, 0.7)]
SHIRTS = [(0.9, 0.3, 0.3), (0.25, 0.5, 0.85), (0.3, 0.7, 0.4), (0.95, 0.75, 0.2), (0.6, 0.35, 0.75), (0.95, 0.55, 0.2),
          (0.2, 0.65, 0.7), (0.85, 0.85, 0.85), (0.3, 0.3, 0.35), (0.95, 0.5, 0.65)]
_main = {v.get('preset') for v in SPEC['cast'].values()}
_pool = [k for k in ROSTER if k not in _main and k not in ('baby', 'ghost_kid', 'twin_a', 'twin_b')]
_cr.shuffle(_pool)
for i in range(CROWD_N):
    if i < len(_pool):   # extras come from the roster, so every crowd face is a different character
        _b = {k: v for k, v in ROSTER[_pool[i]].items() if k != 'role'}; SPEC['cast'][f'Crowd{i}'] = _b; continue
    SPEC['cast'][f'Crowd{i}'] = dict(skin=list(_cr.choice(SKINS)), shirt=list(SHIRTS[i % len(SHIRTS)]),
        pants=list(_cr.choice([(0.2, 0.25, 0.45), (0.25, 0.22, 0.2), (0.15, 0.15, 0.18), (0.4, 0.35, 0.3)])),
        hair=_cr.choice(['short', 'curly', 'spiky', 'cap', 'long', 'pigtails', 'bun', 'buzz', 'afro', 'ponytail', 'bob', 'braids', 'messy']),
        hair_color=list(_cr.choice([(0.1, 0.07, 0.05), (0.3, 0.17, 0.08), (0.6, 0.4, 0.15), (0.15, 0.1, 0.06)])),
        cap_color=list(_cr.choice(SHIRTS)), height=round(_cr.uniform(0.8, 1.05), 2))
CROWD_ACT = {'happy': (['grin', 'laugh', 'smile', 'excited'], ['cheer', 'wave', 'talk', 'point', 'jump_joy', 'clap', 'dance']),
             'surprised': (['surprised', 'shock'], ['cover_mouth', 'point', 'hands_on_head']),
             'scared': (['scared', 'shock'], ['scared', 'shock', 'look_back']),
             'sad': (['sad', 'worried', 'cry'], ['sad', 'idle', 'cry']),
             'angry': (['angry'], ['angry', 'point', 'cross_arms']),
             'neutral': (['neutral', 'smile', 'think'], ['idle', 'talk', 'think', 'cross_arms', 'look_back'])}
for si_, s_ in enumerate(SPEC['shots']):
    n_ = min(CROWD_N, int(s_.get('crowd', 0)))
    if not n_: continue
    r_ = random.Random(f'crowd{si_}'); taken = [a_['at'] for a_ in s_['actors']] + [a_['walkTo'] for a_ in s_['actors'] if a_.get('walkTo')]
    rows = (3.4, 5.2, 7.0) if is_outdoor(s_['set']) else (3.2, 4.6)
    xs = 11.0 if is_outdoor(s_['set']) else 8.0
    cand = [(round(x_ + (1.4 if k % 2 else 0) + r_.uniform(-0.4, 0.4), 2), y_) for k, y_ in enumerate(rows)
            for x_ in [-xs + 2.9 * j for j in range(int(2 * xs / 2.9) + 1)]]
    r_.shuffle(cand); faces_, anims_ = CROWD_ACT.get(s_.get('crowdMood', 'neutral'), CROWD_ACT['neutral']); j_ = 0
    for c_ in cand:
        if j_ >= n_: break
        if abs(c_[0]) > xs or any((c_[0] - t_[0]) ** 2 + (c_[1] - t_[1]) ** 2 < 2.9 ** 2 for t_ in taken): continue
        taken.append(c_)
        s_['actors'].append(dict(who=f'Crowd{j_}', at=list(c_), anim=r_.choice(anims_), face=r_.choice(faces_),
                                 yaw=round(r_.uniform(-35, 35) - c_[0] * 2), extra=True))
        j_ += 1

_tick('crowd')
# ---------- cast ----------
CAST = {}
for nm, spec in SPEC['cast'].items():
    spec = dict(spec); spec['skin'] = tuple(spec['skin']); spec['shirt'] = tuple(spec['shirt']); spec['pants'] = tuple(spec['pants'])
    spec['shoes'] = tuple(spec.get('shoes', (0.9, 0.9, 0.9))); spec['hair_color'] = tuple(spec.get('hair_color', (0.2, 0.1, 0.05)))
    CAST[nm] = chars.make_char(nm, spec)

# ---------- materials / fx objects ----------
def mat(name, col, emit=0.0, alpha=1.0, rough=0.5):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    return m

FXC = bpy.data.collections.new('FX'); sc.collection.children.link(FXC)
def link(o): FXC.objects.link(o); return o
def sphere(name, r, m, loc=(0, 0, 0), parent=None):
    me = bpy.data.meshes.new(name); import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = link(bpy.data.objects.new(name, me)); o.data.materials.append(m); o.location = loc
    if parent: o.parent = parent
    return o

def make_cloud(name, col):
    root = link(bpy.data.objects.new(name, None)); m = mat(name + '_m', col, rough=0.9)
    rnd = random.Random(name)
    for i, (x, y, z, r) in enumerate([(0, 0, 0, 1.0), (-1.1, 0, -0.15, 0.8), (1.1, 0, -0.1, 0.85), (-0.5, 0.35, 0.45, 0.75), (0.55, -0.2, 0.4, 0.7),
                                      (-1.8, 0.1, -0.35, 0.55), (1.85, 0.05, -0.3, 0.55), (0, -0.55, -0.2, 0.75), (0.1, 0.6, -0.1, 0.7)]):
        sphere(f'{name}_p{i}', r, m, (x, y, z), root)
    root.location = OFF
    return root

def make_rain(name, n):
    m = mat('rain_m', (0.6, 0.8, 1.0), emit=0.6, alpha=0.75)
    out = []
    for i in range(n):
        me = bpy.data.meshes.new(f'{name}{i}'); import bmesh; bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.035, radius2=0.035, depth=0.55); bm.to_mesh(me); bm.free()
        o = link(bpy.data.objects.new(f'{name}{i}', me)); o.data.materials.append(m); o.location = OFF; out.append(o)
    return out

def make_bolt(name):
    rnd = random.Random(7); pts = [Vector((0, 0, 0))]
    for i in range(9): pts.append(pts[-1] + Vector((rnd.uniform(-0.7, 0.7), rnd.uniform(-0.2, 0.2), -1.3)))
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.11; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, v in zip(sp.points, pts): p.co = (*v, 1)
    o = link(bpy.data.objects.new(name, cu)); o.data.materials.append(mat('bolt_m', (1.0, 0.95, 0.55), emit=40)); o.location = OFF
    return o, (pts[0] - pts[-1]).length

CLOUD_W = make_cloud('cloud_white', (0.92, 0.94, 1.0))
CLOUD_G = make_cloud('cloud_grey', (0.45, 0.48, 0.56))
CLOUD_D = make_cloud('cloud_dark', (0.12, 0.13, 0.17))
RAIN = make_rain('rain', 46)
BOLT, BOLT_LEN = make_bolt('bolt')
fl = bpy.data.lights.new('flash', 'POINT'); fl.energy = 0; fl.shadow_soft_size = 3; fl.color = (0.85, 0.9, 1.0)
FLASH = link(bpy.data.objects.new('flash', fl)); FLASH.location = OFF
SMOKE = [sphere(f'smoke{i}', 0.5, mat('smoke_m', (0.3, 0.3, 0.32), alpha=0.6, rough=1)) for i in range(6)]
for s in SMOKE: s.location = OFF
CRUMB = [sphere(f'crumb{i}', 0.028, mat('crumb_m', (0.62, 0.4, 0.18), rough=0.9)) for i in range(3)]
for c in CRUMB: c.location = OFF; c.visible_shadow = False

cam_data = bpy.data.cameras.new('cam'); cam_data.sensor_fit = 'VERTICAL'; cam_data.clip_start = 0.1; cam_data.clip_end = 900
CAM = bpy.data.objects.new('cam', cam_data); sc.collection.objects.link(CAM); sc.camera = CAM

# ---------- helpers ----------
VOW = {'a': 'A', 'e': 'E', 'i': 'E', 'o': 'O', 'u': 'O', 'y': 'E'}
# mouth: one shape per syllable group, each held >= 4 frames (acting.md 3.4)
MOUTH = []  # (t0, t1, shape)
for w, a, b in WORDS:
    ww = re.sub(r'[^a-z]', '', w.lower()) or 'm'
    syl = re.findall(r'[^aeiouy]*[aeiouy]+', ww) or [ww]
    n = max(1, min(len(syl), int((b - a) * FPS // 4)))
    groups = [syl[i * len(syl) // n:(i + 1) * len(syl) // n] for i in range(n)]
    for i, g in enumerate(groups):
        s_ = ''.join(g); v = re.search(r'[aeiouy]', s_)
        shp = 'M' if s_[:1] in ('m', 'b', 'p') and i == 0 and len(groups) > 1 else VOW.get(v.group(0) if v else 'a', 'A')
        MOUTH.append((a + (b - a) * i / n, a + (b - a) * (i + 1) / n, shp))
def viseme(t):
    for a, b, shp in MOUTH:
        if a <= t < b: return shp
    return None
def at_list(base, lst, tl):
    cur = base
    for tt, v in (lst or []):
        if tl >= tt: cur = v
    return cur
def at_list2(base, lst, tl):  # (current, previous, switch time) for pose blends
    cur, prev, ts = base, None, None
    for tt, v in (lst or []):
        if tl >= tt and v != cur: prev, cur, ts = cur, v, tt
    return cur, prev, ts
def fx_list(a):
    out = []
    for f in a.get('fx', []):
        nm, _, t = f.partition('@'); out.append((nm, float(t) if t else 0.0))
    return out

def shot_at(t):
    for s in SPEC['shots']:
        if s['t0'] <= t < s['t1']: return s
    return SPEC['shots'][-1]

WALK_SPEED = {'walk': 4.2, 'run': 8.5, 'sneak': 2.4, 'flee': 8.5}
LOCO = ('walk', 'run', 'sneak', 'flee')   # studs per second at height 1: a real pace however long the shot is
def walk_time(s, a):
    """Seconds the walkTo takes: a natural pace, never longer than the shot (then they stand for the rest)."""
    if not a.get('walkTo'): return 0.0
    L = (Vector((a['walkTo'][0], a['walkTo'][1], 0)) - Vector((a['at'][0], a['at'][1], 0))).length
    sp = WALK_SPEED.get(a.get('anim', 'walk'), 4.2) * SPEC['cast'][a['who']].get('height', 1.0)
    return max(0.3, min(L / sp, s['t1'] - s['t0']))

def actor_pos(s, a, tl):
    o = ORIG[s['set']]; p0 = Vector((a['at'][0], a['at'][1], 0))
    yaw = a.get('yaw', 0)
    if a.get('walkTo'):
        p1 = Vector((a['walkTo'][0], a['walkTo'][1], 0)); T = walk_time(s, a); x = min(1.0, tl / T)
        p = p0.lerp(p1, x); d = p1 - p0
        wy = math.degrees(math.atan2(d.x, -d.y)) if d.length > 0.05 else yaw
        if tl < T: return o + p, wy, d.length / T
        u = min(1.0, (tl - T) / 0.35); u = u * u * (3 - 2 * u)   # arrived: turn to the camera side
        dy = ((yaw - wy + 180) % 360) - 180
        return o + p, wy + dy * u, 0
    return o + p0, yaw, 0

# camera.md 4.2: kind -> frame width (studs), side angle off the facing axis, eye height vs head ('ground:z' / 'obj'),
# eye line position from the frame top, lens mm, f-stop, default move
CAMS = {
    'ecu': (1.5, 30, -0.3, 0.42, 50, 0.7, 'lock'), 'cu': (2.4, 30, -0.6, 0.38, 35, 0.9, 'lock'),
    'mcu': (3.2, 30, -1.2, 0.36, 30, 1.2, 'creep'), 'ms': (4.6, 35, -1.6, 0.33, 26, 1.8, 'creep'),
    'mls': (5.2, 40, -2.4, 0.30, 22, 2.8, 'lock'), 'ws': (9.0, 25, 1.0, 0.45, 18, 4.0, 'lock'),
    'ews': (13.0, 20, 'ground:0.6', 0.55, 16, 5.6, 'creep'), 'ots': (3.6, 150, -0.8, 0.36, 30, 1.2, 'lock'),
    'low': (4.2, 30, -3.0, 0.30, 24, 1.6, 'lock'), 'worm': (3.4, 10, 'ground:0.5', 0.30, 18, 1.4, 'lock'),
    'ground': (5.0, 30, 'ground:0.4', 0.50, 18, 1.4, 'lock'), 'high': (6.5, 20, 4.0, 0.40, 20, 3.5, 'lock'),
    'top': (8.0, 0, 9.0, 0.50, 18, 4.0, 'lock'), 'ins': (1.2, 20, 'obj', 0.50, 50, 0.6, 'lock'),
    'pov': (3.4, 180, 0.0, 0.40, 24, 1.6, 'drift'), 'two': (4.6, 35, -1.2, 0.34, 24, 2.0, 'creep')}
SET_FRONT = {'ws', 'ews', 'top', 'high'}  # framed from the set's open side (-Y), not the actor's facing
CLOUDY = ('raincloud', 'drizzle', 'storm', 'bigstorm')
def bell(x): return (1 - math.cos(math.pi * max(0, min(1, x)))) / 2

def solve_cam(s, tl, heads, kind=None, subj=None):
    """returns eye, target, lens, focus point, fstop"""
    dur = s['t1'] - s['t0']; kind = kind or s.get('cam', 'ms'); kind = kind if kind in CAMS else 'ms'
    fw, sdeg, edz, eyy, lens, fst, mv0 = CAMS[kind]; side = s.get('side', 1); o = ORIG[s['set']]
    if kind == 'ins' or not heads:
        anc = sets.ANCHORS.get(s['set'], {}).get(s.get('focus', ''), (0, 0, 2.6))
        foc = o + Vector(anc); F = Vector((0, -1, 0)); hp = foc
        k = max(1.0, _places.SIZES.get((s['set'], s.get('focus', '')), 0) * 1.4 / fw)   # whole story thing in frame
    elif kind == 'two':
        main_ = {k_: v_ for k_, v_ in heads.items() if not k_.startswith('Crowd')} or heads
        pts = [h[0] for h in main_.values()]; foc = sum(pts, Vector()) / len(pts)
        spread = max((p - foc).length for p in pts) if len(pts) > 1 else 1
        hp = foc; k = max(h[2] for h in main_.values()); F = Vector((0, -1, 0)); fw = max(fw * k, spread * 2.2 + 2.5) / k
        sub = s.get('subject');
        if sub in heads: foc = heads[sub][0]
    else:
        sub = subj if subj in heads else (s.get('subject') if s.get('subject') in heads else next(iter(heads))); hp, yaw, k = heads[sub]; foc = hp
        F = Vector((0, -1, 0)) if kind in SET_FRONT else yawdir(yaw)
    fw *= k; fh = fw * 16 / 9
    d = (fw / 2) / (12 / lens * 9 / 16)
    cloud = s.get('aimUp') or any(f.split('@')[0] in CLOUDY for a in s['actors'] for f in a.get('fx', []))
    r = math.radians(sdeg * side); dirv = Vector((F.x * math.cos(r) - F.y * math.sin(r), F.x * math.sin(r) + F.y * math.cos(r), 0))
    tgt = hp - Vector((0, 0, (0.5 - eyy) * fh))
    if cloud and kind != 'ins': tgt = tgt + Vector((0, 0, 1.6 * k)); d *= 1.3
    eye = tgt + dirv * d
    if isinstance(edz, str) and edz.startswith('ground'): eye.z = o.z + float(edz.split(':')[1])
    elif edz == 'obj': eye.z = foc.z + d * 0.55
    else: eye.z = hp.z + edz * k
    # keep scenery out of the lens: pull the eye in front of the first set surface between subject and camera
    def blocked(e):
        d = e - tgt; dn = d.normalized(); o = tgt.copy(); left = d.length
        for _ in range(8):
            ok, loc, nrm, idx, ob, mtx = sc.ray_cast(DG, o, dn, distance=left)
            if not ok: return None
            if (ob.parent is not None and ob.parent.name in CAST) or ob.users_collection[0].name == 'FX' or (
                    s.get('focus') and ob.name.split('.')[:2] == [s['set'], s['focus']]):   # the thing being filmed
                st = (loc - o).length + 0.05; o = o + dn * st; left -= st; continue
            return (loc - tgt).length
        return None
    if blocked(eye) is not None:
        for up in (0.8, 1.6, 2.4, 3.2):
            e2 = eye + Vector((0, 0, up)); e2 = tgt + (e2 - tgt).normalized() * (eye - tgt).length
            if blocked(e2) is None: eye = e2; break
        else:
            h = blocked(eye); eye = tgt + (eye - tgt).normalized() * max(1.2 if kind == 'ins' else 3.0, h - 0.7)
    # moves (camera.md 4.3): scale = image scale, done by dolly along the view axis
    mv = s.get('move', mv0); x = tl / max(dur, 0.1); sc_ = 1.0
    if mv == 'creep': sc_ = 1 + min(0.2, 0.04 * tl)
    elif mv == 'push': sc_ = 1 + 0.15 * min(1, tl / min(1.2, dur)) + min(0.15, 0.03 * max(0.0, tl - 1.2))
    elif mv == 'reveal_push': sc_ = 1 + 0.5 * bell(min(1.0, tl / min(dur, 2.4)))
    elif mv == 'crash_in':
        ti = s.get('impact', 0.0) + 1 / FPS; u = max(0, min(1, (tl - ti) / (4 / FPS))); sc_ = 1 + 0.15 * (1 - (1 - u) ** 2)
    elif mv == 'drift':
        tgt = tgt + Vector((math.sin(tl * 3.1) * 0.006 * fw, 0, math.sin(tl * 2.3 + 1) * 0.006 * fw))
    eye = tgt + (eye - tgt) / sc_
    if s.get('flash') or mv == 'crash_in':  # kick on impact frames (impact = given, else the first bolt)
        bolts = [float(f.split('@')[1]) for a in s['actors'] for f in a.get('fx', []) if f.startswith('bolt@')]
        ti = s.get('impact', min(bolts) if bolts else 0.0) + 1 / FPS; fi = int(round((tl - ti) * FPS))
        if 0 <= fi < 4:
            off = [0.016, -0.009, 0.004, 0][fi] * fw; Rv = Vector((dirv.y, -dirv.x, 0)); eye = eye + Rv * off; tgt = tgt + Rv * off
    return eye, tgt, lens, foc, s.get('fstop', fst)

def key_obj(o, f, loc=None, scale=None):
    if loc is not None: o.location = loc; keys.key(o, 'location', f)
    if scale is not None: o.scale = (scale, scale, scale); keys.key(o, 'scale', f)

# ---------- acting schedulers (acting.md 3) ----------
SHOTS = SPEC['shots']; CUTF = [int(round(s_['t0'] * FPS)) for s_ in SHOTS] + [N]
# beats: each new sentence inside a long shot (seconds into the shot). On a beat the camera glides one framing closer
# (CLOSER) and actors without their own animAt play a short gesture that fits their face, so long shots never sit still.
from bpy_extras.object_utils import world_to_camera_view
VISUAL = set('''sun sunshine sunbeam sunlight rainbow moon star sky cloud rain snow storm lightning thunder umbrella puddle
fog wind tornado pancake plate cake pizza cookie bread sandwich food breakfast dinner lunch cup mug bowl spoon fork knife
apple banana egg milk juice soda grass flower tree bush garden fence roof house home window door wall floor stair bed
blanket pillow lamp light candle tv phone computer book letter note paper photo picture box gift present bag backpack
car bus bike truck train plane boat road street sidewalk mailbox school shop store bakery park pool beach river lake
dog cat bird fish horse cow monster ghost dragon robot ball toy doll game money coin key clock watch hat cap shoe sock
shirt jacket crown sword shield gun fire smoke ice water bottle chair table sofa couch desk shelf fridge stove oven sink
kitchen bedroom bathroom garage classroom hallway office yard porch bench tree'''.split())
PLACEWORDS = {'classroom': {'school', 'class', 'lesson'}, 'gym': {'practice', 'court', 'game', 'team'},
              'kitchen': {'breakfast', 'dinner', 'lunch'}, 'bedroom': {'room', 'bed'}, 'hallway': {'hall'},
              'street': {'town', 'road', 'sidewalk'}, 'pool': {'water', 'swim'}, 'store': {'shop'}}
SYN = {'glass': {'mirror'}, 'sunshine': {'sun', 'sunbeam', 'beam'}, 'sunlight': {'sun', 'sunbeam', 'beam'}, 'sunbeam': {'beam'}, 'sun': {'sunbeam', 'beam'},
       'roof': {'house'}, 'home': {'house'}, 'lightning': {'bolt'}, 'thunder': {'bolt'}, 'storm': {'cloud'}, 'rain': {'cloud'},
       'couch': {'sofa'}, 'tv': {'tv'}, 'shelf': {'bookshelf', 'shelves'}, 'oven': {'stove'}, 'yard': {'grass', 'fence', 'lawn'}, 'grass': {'lawn'}, 'lawn': {'grass'},
       'pancake': {'breakfast'}, 'plate': {'breakfast', 'plates'}, 'food': {'breakfast'}, 'sidewalk': {'ground', 'street'},
       'candle': {'cake'}, 'present': {'gift'}, 'bag': {'backpack'}, 'flowers': {'flower'}}
TECH = {'key', 'fill', 'rim', 'fog', 'stormkey', 'prac', 'ground', 'trim', 'lower', 'ceilfix', 'ceiling', 'glass', 'notes',
        'pics', 'handles', 'splash', 'board', 'cab', 'winframe', 'walls', 'floor', 'cam', 'flash'}
PRONOUN = {'me', 'i', 'you', 'we', 'us', 'he', 'she', 'it', 'they', 'him', 'her', 'them'}

def norm(w):
    w = re.sub(r"[^a-z']", '', w.lower()); w = re.sub(r"'s$|'$", '', w).replace("'", '')
    if len(w) > 4 and w.endswith('ies'): return w[:-3] + 'y'
    if len(w) > 4 and re.search(r'(s|x|ch|sh)es$', w): return w[:-2]
    if len(w) > 3 and w.endswith('s') and not w.endswith('ss'): return w[:-1]
    return w
def camel(n): return [norm(x) for x in re.findall(r'[A-Z]?[a-z]+|[A-Z]+(?![a-z])', n)] + [norm(n)]
CLOSER = {'ews': 'ws', 'ws': 'ms', 'high': 'ms', 'top': 'high', 'mls': 'mcu', 'ms': 'mcu', 'two': 'mcu', 'low': 'mcu',
          'worm': 'low', 'ground': 'ms', 'ots': 'cu', 'mcu': 'cu', 'cu': 'ecu', 'ecu': 'cu', 'pov': 'mcu'}
GESTURE = {'smile': ['point', 'thumbs_up', 'arms_open', 'shrug', 'nod'], 'grin': ['cheer', 'thumbs_up', 'point', 'clap'],
           'laugh': ['clap', 'cheer', 'point'], 'smug': ['shrug', 'cross_arms', 'hands_hips'],
           'neutral': ['shrug', 'point', 'think', 'what'], 'think': ['think', 'scratch_head', 'head_tilt'],
           'sad': ['sad', 'wipe_tears', 'slump', 'facepalm'], 'worried': ['think', 'scratch_head', 'cover_mouth', 'facepalm'],
           'scared': ['scared', 'flinch', 'hands_on_head'], 'shock': ['shock', 'cover_mouth', 'hands_on_head'],
           'angry': ['angry', 'hands_hips', 'point', 'cross_arms', 'stomp'], 'blink': [],
           'cry': ['cry', 'wipe_tears'], 'shy': ['look_back', 'nod', 'head_tilt'],
           'surprised': ['cover_mouth', 'arms_open', 'shock'], 'excited': ['jump_joy', 'clap', 'fist_pump', 'cheer'],
           'love': ['pray', 'arms_open', 'head_tilt'], 'wink': ['thumbs_up', 'point'], 'confused': ['what', 'scratch_head', 'head_tilt'],
           'disgust': ['cross_arms', 'look_back'], 'sleepy': ['yawn', 'slump'], 'bored': ['cross_arms', 'slump', 'yawn'],
           'determined': ['fist_pump', 'hands_hips', 'point'], 'evil': ['hands_hips', 'cross_arms', 'point'],
           'nervous': ['scratch_head', 'look_back', 'cover_mouth'], 'proud': ['hands_hips', 'thumbs_up', 'arms_open'],
           'pout': ['cross_arms', 'stomp'], 'grimace': ['flinch', 'hands_on_head']}
BEATS, FRAMES_OF = [], []
for si_, s_ in enumerate(SHOTS):
    d_ = s_['t1'] - s_['t0']; ws_ = [w for w in WORDS if s_['t0'] <= w[1] < s_['t1']]
    ABBR = {'mr.', 'mrs.', 'ms.', 'dr.', 'st.', 'mt.', 'jr.', 'sr.'}
    bi_ = [j + 1 for j, (p_, w) in enumerate(zip(ws_, ws_[1:])) if re.search(r'[.!?]["\']?$', p_[0]) and p_[0].lower() not in ABBR]
    bt = [ws_[j][1] - s_['t0'] for j in bi_]
    sent = []   # the words of each sentence after a beat
    for n_, j in enumerate(bi_):
        e_ = bi_[n_ + 1] if n_ + 1 < len(bi_) else len(ws_); sent.append([norm(w[0]) for w in ws_[j:e_]])
    keep = [k for k, b in enumerate(bt) if 0.9 <= b <= d_ - 0.8]
    bt = [bt[k] for k in keep]; sent = [sent[k] for k in keep]
    if s_.get('cam') == 'ins' or s_.get('reframe') is False: bt = []
    rf = s_.get('reframe'); k_ = [(s_.get('cam', 'ms'), s_.get('subject'))]
    here = [a_['who'] for a_ in s_['actors']]
    for j in range(len(bt)):
        if isinstance(rf, list) and j < len(rf):
            kk, _, ww = str(rf[j]).partition(':'); k_.append((kk, ww or k_[-1][1])); continue
        named = [w for w in here if set(camel(w)) & set(sent[j]) and w != k_[-1][1]]
        thing = any(w in VISUAL and w not in PRONOUN for w in sent[j])
        if named and not thing: k_.append(('mcu' if k_[-1][0] not in ('cu', 'ecu') else k_[-1][0], named[0]))
        elif thing: k_.append(k_[-1])   # the sentence is about a thing: stay wide enough to show it
        else: k_.append((CLOSER.get(k_[-1][0], k_[-1][0]), k_[-1][1]))
    BEATS.append(bt); FRAMES_OF.append(k_)
    for a_ in s_['actors']:
        base = a_.get('anim', 'idle')
        if a_.get('animAt') or base in ('walk', 'run', 'sneak', 'flee', 'eat', 'sit', 'kneel', 'hold', 'carry', 'hug', 'hold_hand',
                                        'cry', 'fall', 'sit_floor', 'hug_knees', 'crouch', 'phone', 'read', 'pray', 'shiver',
                                        'dance', 'push', 'pull', 'peek', 'bow', 'salute') \
                or a_.get('hold') or a_.get('holdAt') or s_.get('gestures') is False: continue
        pool = [g for g in GESTURE.get(a_.get('face', 'neutral'), []) if g != base]
        if not pool: continue
        lst = []
        for j, b in enumerate(([0.0] if base == 'idle' and d_ > 2.4 else []) + bt):
            g = pool[(j + si_) % len(pool)]; lst += [[b + (0.35 if b == 0 else 0.0), g], [b + 1.4, base]]
        if lst: a_['animAt'] = lst
BLINK = {nm: set() for nm in CAST}
for si, s_ in enumerate(SHOTS):  # event blinks: every face swap happens behind a 3-frame blink
    for a in s_['actors']:
        for tt, _ in a.get('faceAt', []):
            f0 = int(round((s_['t0'] + tt) * FPS)) - 1
            BLINK[a['who']].update(range(f0, f0 + 3))
for nm in CAST:  # ambient blinks every 2.5-5 s, none within 6 frames of a cut
    r = random.Random('blink' + nm); tb = r.uniform(0.6, 2.5)
    while tb < SPEC['dur']:
        f0 = int(tb * FPS)
        if all(abs(f0 - c) > 6 and abs(f0 + 2 - c) > 6 for c in CUTF): BLINK[nm].update(range(f0, f0 + 3))
        tb += r.uniform(2.5, 5.0)
DART_FACES = {'scared', 'worried', 'think', 'shock', 'nervous', 'confused'}
def dart(nm, si, fl):  # eye darts every 4-13 frames for nervous faces, snapped
    r = random.Random(f'dart{nm}{si}'); acc = r.randint(4, 13); dx = dy = 0.0
    while acc <= fl: dx, dy = r.uniform(-0.35, 0.35), r.uniform(-0.12, 0.15); acc += r.randint(4, 13)
    return dx, dy
BLEND_W = [0.3, 0.62, 0.86, 1.06, 1.0]  # 4 f ease-out in with a 1 f overshoot
def safe_pose(arm, f, anim, phase, amt=1.0):
    try: chars.pose(arm, f, anim, phase, amt)
    except Exception: chars.pose(arm, f, 'idle', phase, amt); MISSING.add(anim)
MISSING = set()
ONE_SHOT = {'nod', 'headshake', 'flinch', 'slump', 'jump_joy', 'shock', 'surrender', 'head_tilt', 'what', 'facepalm', 'clap', 'throw', 'fall', 'yawn', 'stomp', 'fist_pump', 'kick', 'bow'}
cam_data.dof.use_dof = True
try: sc.render.motion_blur_position = 'START'  # never sample the previous shot across a cut
except Exception: pass

_tick('cast, fx, helpers')
# ---------- per-frame keying ----------
DG = bpy.context.evaluated_depsgraph_get()
CLASH = []; FRAMING = {}
keys.ALWAYS = set(CUTF[:-1]) | {c - 1 for c in CUTF[1:]}   # shot edges are always keyed (cuts stay sharp)
_KT = {'actors in shot': 0.0, 'actors off shot': 0.0, 'fx': 0.0, 'mood': 0.0, 'camera': 0.0}; _kt = _time.time
for f in range(N):
    t = f / FPS; s = shot_at(t); tl = t - s['t0']; dur = s['t1'] - s['t0']; si = SHOTS.index(s); lf = f - CUTF[si]
    inshot = {a['who']: a for a in s['actors']}
    heads = {}
    for nm, arm in CAST.items():
        a = inshot.get(nm); _k0 = _kt()
        if not a:
            chars.place(arm, f, tuple(OFF), 0); _KT['actors off shot'] += _kt() - _k0; continue
        p, yaw, v = actor_pos(s, a, tl)
        k = SPEC['cast'][nm].get('height', 1.0)
        chars.place(arm, f, tuple(p), yaw)
        def eff(x):
            an = at_list(a.get('anim', 'idle'), a.get('animAt'), x)
            if an in LOCO and a.get('walkTo') and x >= walk_time(s, a): an = a.get('arrive', 'idle')
            if an == 'idle' and a.get('talk') and a['talk'][0] <= x <= a['talk'][1]: an = 'talk'
            return an
        anim = eff(tl); talking = a.get('talk') and a['talk'][0] <= tl <= a['talk'][1]
        if anim in LOCO: phase = (v * tl) / ((4.0 if anim in ('run', 'flee') else 2.6) * k) * (0.6 if anim in ('run', 'flee') else 1.0)  # cycles from distance walked, in cycle-seconds: no foot slide
        else: phase = t + (sum(map(ord, nm)) % 7) * 0.31
        if anim in ONE_SHOT:  # gestures play once from when they start, not looped on absolute time
            st = 0.0
            for tt, an in (a.get('animAt') or []):
                if tt <= tl and an == anim: st = tt
            phase = tl - st
        prev = None
        for j in range(1, len(BLEND_W) + 1):  # pose blend after a switch inside the shot (never across a cut)
            if lf - j < 0: break
            if eff(tl - j / FPS) != anim: prev = eff(tl - j / FPS); w = BLEND_W[j - 1]; break
        if prev and hasattr(chars, 'pose_mix'):
            try: chars.pose_mix(arm, f, prev, phase, anim, phase, w)
            except Exception: safe_pose(arm, f, anim, phase); MISSING.add('mix:' + prev + '>' + anim)
        else: safe_pose(arm, f, anim, phase)
        expr = at_list(a.get('face', 'neutral'), a.get('faceAt'), tl)
        vis = viseme(t) if talking else None
        lk = tuple(a.get('look', (0, 0)))
        if expr in DART_FACES: dx, dy = dart(nm, si, lf); lk = (max(-1, min(1, lk[0] + dx)), max(-1, min(1, lk[1] + dy)))
        chars.face(arm, f, expr, viseme=vis, blink=1.0 if f in BLINK[nm] else 0.0, look=lk)
        if hasattr(chars, 'face_fx'):
            chars.face_fx(arm, f, tl, tears=bool(a.get('tears', expr == 'cry')), blush=bool(a.get('blush', expr in ('shy', 'love'))),
                          sweat=bool(a.get('sweat', expr in ('nervous', 'grimace'))))
        heads[nm] = (p + Vector((0, 0, H * k)), yaw, k); _KT['actors in shot'] += _kt() - _k0
    # fx (one of each kind active)
    _k0 = _kt()
    cloud_on = {}; rain_on = None; bolt_on = None; smoke_on = None; crumbs_on = None
    for a in s['actors']:
        if a['who'] not in heads: continue
        hp, yaw, k = heads[a['who']]
        for nm, t0 in fx_list(a):
            if tl < t0: continue
            age = tl - t0
            if nm in ('raincloud', 'drizzle', 'storm', 'bigstorm'):
                big = {'drizzle': 0.55, 'raincloud': 0.8, 'storm': 1.15, 'bigstorm': 2.6}[nm]
                pop = min(1.0, age / 0.22); pop = pop * (1 + 0.18 * math.sin(pop * math.pi))
                obj = {'drizzle': CLOUD_W, 'raincloud': CLOUD_G, 'storm': CLOUD_D, 'bigstorm': CLOUD_D}[nm]
                zc = hp.z + (2.6 if nm != 'bigstorm' else 4.2) * max(k, 0.8)
                c = Vector((hp.x + 0.15 * math.sin(t * 1.7), hp.y + 0.1 * math.cos(t * 1.3), zc))
                cloud_on[obj] = (c, big * max(pop, 0.01))
                if age > 0.25: rain_on = (c, big, {'drizzle': 0.35, 'raincloud': 0.7, 'storm': 1.0, 'bigstorm': 1.0}[nm], hp.z - 4.9 * k)
            elif nm == 'bolt' and age < 0.32:
                bolt_on = (hp, age)
            elif nm == 'smoke':
                smoke_on = (hp, age)
            elif nm == 'crumbs':
                crumbs_on = (hp, yaw, k)
    for obj in (CLOUD_W, CLOUD_G, CLOUD_D):
        if obj in cloud_on: key_obj(obj, f, cloud_on[obj][0], cloud_on[obj][1])
        else: key_obj(obj, f, OFF, 0.01)
    rnd = random.Random(3)
    for i, r in enumerate(RAIN):
        sx, sy, sp = rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0, 1)
        if rain_on and i < int(len(RAIN) * rain_on[2]):
            c, big, dens, floor = rain_on; fall = c.z - 0.6 - floor
            z = c.z - 0.6 - ((t * 11 + sp * fall) % max(fall, 0.5))
            key_obj(r, f, Vector((c.x + sx * 1.5 * big, c.y + sy * 0.9 * big, z)))
        else: key_obj(r, f, OFF)
    if bolt_on:
        hp, age = bolt_on; on = age < 0.08 or 0.14 < age < 0.22
        key_obj(BOLT, f, hp + Vector((0.1, 0, BOLT_LEN + 0.2)) if on else OFF)
        FLASH.location = hp + Vector((1.5, -3, 3)); fl.energy = 2500 if on else 0
    else:
        key_obj(BOLT, f, OFF); FLASH.location = OFF; fl.energy = 0
    keys.key(FLASH, 'location', f); keys.key(fl, 'energy', f)
    for i, sm in enumerate(SMOKE):
        if smoke_on:
            hp, age = smoke_on; a2 = (age + i * 0.12) % 1.2
            key_obj(sm, f, hp + Vector((math.sin(i * 2.1) * 0.6, math.cos(i * 1.7) * 0.4, 0.9 + a2 * 2.2)), 0.4 + a2 * 0.7)
        else: key_obj(sm, f, OFF, 0.4)
    for i, cb in enumerate(CRUMB):
        if crumbs_on:
            hp, yaw, k = crumbs_on; F = yawdir(yaw); R = Vector((F.y, -F.x, 0))
            ox, oz = [(-0.17, -0.24), (0.15, -0.3), (0.03, -0.36)][i]
            key_obj(cb, f, hp + F * 0.64 * k + R * ox * k + Vector((0, 0, oz * k)))
        else: key_obj(cb, f, OFF)
    _KT['fx'] += _kt() - _k0; _k0 = _kt()
    # mood
    mx = s.get('moodx', [1.0, 1.0]); sets.set_mood(s.get('mood', 'sunny'), lerp(mx[0], mx[1], ease(tl / max(dur, 0.1))))
    try:
        w = sc.world; keys.key(w, 'color', f)
        if w.use_nodes:
            for nd in w.node_tree.nodes:
                for inp in nd.inputs:
                    if hasattr(inp, 'default_value') and not inp.is_linked:
                        try: keys.key(inp, 'default_value', f)
                        except Exception: pass
        for lo in bpy.data.objects:  # every mood-driven light (sun, key, rim, practicals), not the bolt flash
            if lo.type == 'LIGHT' and lo is not FLASH:
                keys.key(lo.data, 'energy', f); keys.key(lo.data, 'color', f); keys.key(lo, 'rotation_euler', f)
    except Exception as e: pass
    _KT['mood'] += _kt() - _k0; _k0 = _kt()
    # camera
    kinds = FRAMES_OF[si]; bi = sum(1 for b in BEATS[si] if tl >= b)
    eye, tgt, lens, foc, fst = solve_cam(s, tl, heads, *kinds[bi])
    if bi:   # a new sentence: glide in to the closer framing over 0.5 s
        u = min(1.0, (tl - BEATS[si][bi - 1]) / 0.5); u = u * u * (3 - 2 * u)
        if u < 1:
            e0, t0_, l0, f0_, s0_ = solve_cam(s, tl, heads, *kinds[bi - 1])
            eye = e0.lerp(eye, u); tgt = t0_.lerp(tgt, u); lens = l0 + (lens - l0) * u; foc = f0_.lerp(foc, u)
    CAM.location = eye; CAM.rotation_euler = (tgt - eye).to_track_quat('-Z', 'Y').to_euler()
    CAM.keyframe_insert('location', frame=f); CAM.keyframe_insert('rotation_euler', frame=f)
    cam_data.lens = lens; cam_data.keyframe_insert('lens', frame=f)
    cam_data.dof.focus_distance = (foc - eye).length; cam_data.dof.aperture_fstop = fst
    cam_data.dof.keyframe_insert('focus_distance', frame=f); cam_data.dof.keyframe_insert('aperture_fstop', frame=f)
    if f % 3 == 0:   # framing log for the reviewer: how tall the subject stands in the picture (1.0 = full height)
        sub = kinds[bi][1] if kinds[bi][1] in heads else (s.get('subject') if s.get('subject') in heads else (next(iter(heads)) if heads else None))
        if sub:
            hp_, _, kk = heads[sub]; fwd = (tgt - eye).normalized(); rt = fwd.cross(Vector((0, 0, 1))).normalized(); up = rt.cross(fwd)
            th = 12.0 / lens   # tan(half vertical fov), sensor 24 mm vertical
            def sy(q): d = q - eye; z = d.dot(fwd); return (d.dot(up) / z) / th if z > 0.1 else 0.0
            def sx(q): d = q - eye; z = d.dot(fwd); return (d.dot(rt) / z) / (th * 9 / 16) if z > 0.1 else 9.0
            top, foot = hp_ + Vector((0, 0, 0.9 * kk)), hp_ - Vector((0, 0, H * kk))
            FRAMING.setdefault(si, []).append(dict(size=round((sy(top) - sy(foot)) / 2, 3), face_x=round(sx(hp_), 2),
                                                    face_y=round(sy(hp_), 2), kind=kinds[bi][0]))

    _KT['camera'] += _kt() - _k0
keys.flush()
print('[time] keying parts:', {k: round(v, 1) for k, v in _KT.items()}, 'cast', len(CAST), 'lights', sum(1 for o in bpy.data.objects if o.type == 'LIGHT'))
# every frame is keyed: LINEAR inside shots (smooth motion blur), CONSTANT on each shot's last frame so cuts never blend
LASTF = set(c - 1 for c in CUTF[1:])
def all_fcurves(ad):
    act = ad.action
    if hasattr(act, 'fcurves') and len(act.fcurves): return list(act.fcurves)
    out = []  # Blender 5 layered actions
    for ly in getattr(act, 'layers', []):
        for st in ly.strips:
            for cb in st.channelbags: out += list(cb.fcurves)
    return out
ids = list(bpy.data.objects) + list(bpy.data.lights) + list(bpy.data.cameras) + list(bpy.data.worlds) + list(bpy.data.materials) + list(bpy.data.node_groups)
ids += [w.node_tree for w in bpy.data.worlds if w.node_tree]
for o in ids:
    ad = getattr(o, 'animation_data', None)
    if ad and ad.action:
        try:
            for fc in all_fcurves(ad):
                for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT' if int(round(kp.co.x)) in LASTF else 'LINEAR'
        except Exception as e: print('interp', o.name, e)
print('MISSING anims', sorted(MISSING))

_tick('per-frame keying')
# ---------- held and moving things ----------
# actor hold='ball' (or holdAt=[[t, 'ball'], [t2, None]]): the thing rides in the right hand (both hands for carry/hug).
# shot moveThings=[[thing, t0, t1, [x, y, z] or '@Actor', arc, spin]]: it flies from where it is to there (set-local xyz,
# or into that actor's hand), arcing `arc` studs up and spinning `spin` degrees. Things must be props of the shot's place.
def _held(a, tl): return at_list(a.get('hold'), a.get('holdAt'), tl)
def _hand(nm, both=False):
    arm = CAST[nm]; mw = arm.matrix_world
    r = mw @ arm.pose.bones['hand.R'].tail
    return (r + mw @ arm.pose.bones['hand.L'].tail) / 2 if both else r
MOVERS = {}
for s in SHOTS:
    nms = [x for a in s['actors'] for x in [a.get('hold')] + [v for _, v in (a.get('holdAt') or [])] if x]
    nms += [m[0] for m in s.get('moveThings', [])] + list((s.get('animThings') or {}).keys())
    for nm in nms:
        o = bpy.data.objects.get(f"{s['set']}.{nm}")
        if o: MOVERS[o.name] = o
        else: print(f'[things] {s["set"]}: no prop named {nm!r} to hold or move (add it to the place props)')
if MOVERS:
    home = {k: (o.location.copy(), o.rotation_euler.copy()) for k, o in MOVERS.items()}
    cen = {k: sum((Vector(c) for c in o.bound_box), Vector()) / 8 for k, o in MOVERS.items()}
    cur = {k: home[k][0].copy() for k in MOVERS}; starts = {}
    for f in range(N):
        t = f / FPS; s = shot_at(t); si = SHOTS.index(s); tl = t - s['t0']
        holders = {_held(a, tl): a for a in s['actors'] if _held(a, tl)}
        flying = [m for m in s.get('moveThings', []) if m[1] <= tl]
        if holders or any(isinstance(m[3], str) for m in flying): sc.frame_set(f)
        for k, o in MOVERS.items():
            loc, rot = home[k][0].copy(), home[k][1].copy()
            nm = k.split('.', 1)[1] if k.startswith(s['set'] + '.') else None
            if nm and nm in holders:
                a = holders[nm]; arm = CAST[a['who']]; yaw = arm.rotation_euler.z
                both = at_list(a.get('anim', 'idle'), a.get('animAt'), tl) in ('carry', 'hug')
                hp_ = _hand(a['who'], both); c_ = Matrix.Rotation(yaw, 3, 'Z') @ cen[k]
                loc = hp_ - c_ - Vector((0, 0, 0.05)); rot = Euler((0, 0, yaw))
            elif nm:
                for j, m in enumerate(s.get('moveThings', [])):
                    if m[0] != nm or tl < m[1]: continue
                    key = (si, j)
                    if key not in starts: starts[key] = cur[k].copy()
                    if isinstance(m[3], str) and m[3].startswith('@') and m[3][1:] in CAST:
                        tgt_ = _hand(m[3][1:]) - cen[k]
                    else: tgt_ = ORIG[s['set']] + Vector(m[3]) - Vector((0, 0, cen[k].z))
                    x = min(1.0, (tl - m[1]) / max(0.05, m[2] - m[1])); e = x * x * (3 - 2 * x)
                    arc = float(m[4]) if len(m) > 4 else 0.0; spin = float(m[5]) if len(m) > 5 else 0.0
                    loc = starts[key].lerp(tgt_, e) + Vector((0, 0, arc * 4 * x * (1 - x)))
                    rot = Euler((0, 0, home[k][1].z + math.radians(spin) * e))
            if nm and nm in (s.get('animThings') or {}):   # a creature thing acting: hop, bob, wag, spin, shake, float
                act = s['animThings'][nm]; w_ = 2 * math.pi * tl
                if act == 'hop': loc = loc + Vector((0, 0, 0.45 * abs(math.sin(w_ * 1.6))))
                elif act == 'bob': loc = loc + Vector((0, 0, 0.12 * math.sin(w_ * 1.2)))
                elif act == 'float': loc = loc + Vector((0, 0, 0.6 + 0.25 * math.sin(w_ * 0.6)))
                elif act == 'wag': rot = Euler((0, 0, rot.z + math.radians(12) * math.sin(w_ * 3.0)))
                elif act == 'spin': rot = Euler((0, 0, rot.z + w_ * 0.5))
                elif act == 'shake': loc = loc + Vector((0.06 * math.sin(w_ * 9), 0, 0))
                elif act == 'stomp': loc = loc + Vector((0, 0, 0.25 * max(0.0, math.sin(w_ * 0.9))))
            o.location = loc; o.rotation_euler = rot; cur[k] = loc.copy()
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
    for o in MOVERS.values():
        for fc in all_fcurves(o.animation_data):
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT' if int(round(kp.co.x)) in LASTF else 'LINEAR'
    print('things held / moved:', sorted(MOVERS))

_tick('held/moving things')
# ---------- match gate: what a line names is on screen while it is said (match.txt) ----------
# A word is checked when it names something the scene has (a cast member, a set prop, a story thing, an fx) or is a
# common picturable noun (VISUAL). It passes when that thing is in frame at some point from the word to the shot's end.

TAGS = {}   # tag -> objects that show it
def tag(t, o):
    if t and len(t) >= 2: TAGS.setdefault(t, []).append(o)
for nm, arm in CAST.items():
    parts = [o for o in chars.body_parts(arm) if o.type == 'MESH' and max(o.dimensions) > 0.3]
    for t in camel(nm) + [norm(x) for x in str(SPEC['cast'][nm].get('role', '')).split()]:
        if t not in PRONOUN and len(t) >= 3:
            for o in parts: tag(t, o)
FXTAG = {'cloud_': ['cloud', 'raincloud', 'drizzle'], 'rain': ['rain'], 'bolt': ['bolt'], 'smoke': ['smoke'], 'crumb': ['crumb']}
for o in bpy.data.objects:
    if o.type not in ('MESH', 'CURVE'): continue
    hit_fx = [ts for p, ts in FXTAG.items() if o.name.startswith(p)]
    if hit_fx:
        for t in hit_fx[0]: tag(t, o)
        continue
    bits = o.name.split('.')
    if len(bits) < 2 or bits[0] not in ORIG: continue
    tok = re.sub(r'\d+$', '', bits[1].lower())
    if tok in TECH: continue
    pt = str(o.get('ptype', '') or (o.parent.get('ptype', '') if o.parent else '')).lower()
    extra = str(o.get('ptags', '') or (o.parent.get('ptags', '') if o.parent else '')).lower()
    for t in {norm(tok), norm(pt)} | {norm(x) for x in (tok + '_' + pt).split('_')} | {norm(x) for x in extra.split(',') if x}: tag(t, o)

def tags_for(w):
    out = set()
    for t in TAGS:
        if t == w or (len(w) >= 4 and len(t) >= 4 and (t.endswith(w) or w.endswith(t))): out.add(t)
    for s_ in SYN.get(w, ()):
        if s_ in TAGS: out.add(s_)
    return out

GX, GY = 12, 21          # ray grid through the picture (9:16)
MIN_COVER = 0.012         # a named thing must cover >= 1.2 % of the picture, unhidden, to count as shown
_grid = {}
def grid_hits(f):
    """For frame f: per grid cell, the names of what the camera ray hits (see-through FX first, then the first solid)."""
    if f in _grid: return _grid[f]
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    mw = CAM.matrix_world; eye = mw.translation
    fr_ = [mw @ v for v in CAM.data.view_frame(scene=sc)]   # top-right, bottom-right, bottom-left, top-left
    tr, br, bl, tl_ = fr_
    cells = []
    for j in range(GY):
        v = (j + 0.5) / GY
        for i in range(GX):
            u = (i + 0.5) / GX
            top = tl_.lerp(tr, u); bot = bl.lerp(br, u); p = top.lerp(bot, v)
            d = (p - eye).normalized(); o = eye.copy(); names = []
            for _ in range(8):
                ok, loc, nrm, idx, ob, mtx = sc.ray_cast(dg, o, d, distance=300)
                if not ok: break
                if ob.name.endswith('.fog') or '.fog.' in ob.name or not getattr(ob, 'visible_camera', True) or ob.hide_render:
                    o = loc + d * 0.05; continue   # fog volumes and camera-invisible helpers
                names.append(ob.name)
                if ob.users_collection and ob.users_collection[0].name == 'FX' and ob.name.startswith(('rain', 'smoke', 'crumb')):
                    o = loc + d * 0.05; continue   # rain and smoke don't hide things
                break
            cells.append(names)
    _grid[f] = cells; return cells

def on_screen(objs, f):
    names = {o.name for o in objs}
    cells = grid_hits(f)
    hit_n = sum(1 for c in cells if any(n in names for n in c))
    return hit_n / len(cells) >= MIN_COVER

MATCH = []; _vis = {}
for si, s in enumerate(SHOTS):
    t0, t1 = s['t0'], s['t1']; f_end = CUTF[si + 1] - 1
    setwords = set(camel(s['set'])) | set(camel(str((PLACES.get(s['set']) or {}).get('base', ''))))
    for k_, v_ in PLACEWORDS.items():
        if k_ in setwords: setwords |= v_
    indoor = any(o.name.startswith(s['set'] + '.walls') for o in bpy.data.objects)
    moodw = {'storm': {'storm', 'thunder', 'rain', 'dark'}, 'night': {'night', 'dark', 'moon'}}.get(s.get('mood', ''), set())
    if s.get('flash'): moodw |= {'lightning', 'thunder', 'flash'}
    sw = [w for w in WORDS if t0 - 0.01 <= w[1] < t1]
    ok_words = {norm(x) for x in s.get('unseen', [])}
    seen = set()
    for w in re.sub(r'\([^)]*\)|\[[^\]]*\]', '', s['text']).split():
        n = norm(w)
        if not n or n in seen or n in PRONOUN or n in ok_words: continue
        seen.add(n)
        if n in setwords or n in moodw or (indoor and n in ('house', 'home', 'room', 'inside')): continue
        if not indoor and n in ('sky', 'street', 'sidewalk', 'road', 'block', 'town', 'outside', 'neighborhood'): continue
        ts = tags_for(n)
        if not ts and n not in VISUAL: continue   # not a picturable thing
        if not ts:
            MATCH.append(f'{si}\t{t0:.1f}s\t{n}\tnot in the scene (add a thing, prop or fx)\t{s["text"]}'); continue
        wt = next((x[1] for x in sw if norm(x[0]) == n), t0)
        objs = [o for t in ts for o in TAGS[t]]
        f0_ = max(CUTF[si], int(round(wt * FPS))); span_ = max(0, f_end - f0_)
        fr = sorted({f0_ + int(span_ * q) for q in (0.0, 0.25, 0.5, 0.75, 1.0)}) or [f_end]   # 5 samples from the word to the cut
        seen_n = 0
        for f in fr:   # on screen for at least half of the time from the word to the cut
            k = (f, tuple(sorted(ts)))
            if k not in _vis: _vis[k] = on_screen(objs, f)
            seen_n += _vis[k]
        if seen_n < max(1, len(fr) / 2): MATCH.append(f'{si}\t{t0:.1f}s\t{n}\toff screen while said (change cam/subject/focus)\t{s["text"]}')
open(os.path.join(EP, 'match.txt'), 'w', encoding='utf8').write('\n'.join(MATCH))
info = []
for si, s in enumerate(SHOTS):
    fl = FRAMING.get(si, []); sz = sorted(x['size'] for x in fl)
    info.append(dict(shot=si, t0=s['t0'], t1=s['t1'], text=s['text'], set=s['set'], cams=[f'{k}:{w}' for k, w in FRAMES_OF[si]], beats=[round(b, 2) for b in BEATS[si]],
                     subject=s.get('subject'), size_med=sz[len(sz) // 2] if sz else None,
                     face_in=round(sum(1 for x in fl if abs(x['face_x']) < 0.95 and abs(x['face_y']) < 0.95) / len(fl), 2) if fl else None,
                     misses=[m.split('\t')[2] for m in MATCH if m.split('\t')[0] == str(si)]))
json.dump(info, open(os.path.join(EP, 'shotinfo.json'), 'w', encoding='utf8'), indent=1)
print('MATCH misses', len(MATCH))
for m in MATCH: print('  miss', m.replace('\t', ' | '))

_tick('match gate')
# ---------- clash gate: actor vs actor, actor vs set solids (world AABB of body parts, 10 % tolerance) ----------
def aabb(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs))); hi = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
    m = (hi - lo) * 0.1; return lo + m, hi - m
def hit(a, b): return all(a[0][i] < b[1][i] and b[0][i] < a[1][i] for i in range(3))
step = 6   # every 0.2 s: real overlaps (walks, hugs) last longer; each frame_set re-evaluates every rig, so this is the cost
CLASH_FR = [f for f in range(0, N, step) if len(shot_at(f / FPS)['actors']) >= 2]   # one actor can't clash with another
for f in CLASH_FR:
    sc.frame_set(f); s = shot_at(f / FPS); names = [a['who'] for a in s['actors']]
    boxes = {nm: [(o, aabb(o)) for o in chars.body_parts(CAST[nm]) if o.type == 'MESH' and max(o.dimensions) > 0.3] for nm in names}
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            pairs = [(x, y) for x in boxes[names[i]] for y in boxes[names[j]] if hit(x[1], y[1])]
            if pairs:
                dg = bpy.context.evaluated_depsgraph_get()
                for x, y in pairs:
                    if BVHTree.FromObject(x[0], dg).overlap(BVHTree.FromObject(y[0], dg)):
                        CLASH.append(f'{f}:{x[0].name}/{y[0].name}'); break
open(os.path.join(EP, 'clash.txt'), 'w').write('\n'.join(CLASH))
print('CLASH frames', len(CLASH))
_tick('clash gate')

sc.render.filepath = os.path.join(EP, 'frames', '#####')
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
if not SPEC.get('brand', False):  # no Beta Version prints, posters, banners, stamps or plates in the picture
    gone = [o for o in bpy.data.objects if o.get('brand')]
    for o in gone: bpy.data.objects.remove(o, do_unlink=True)
    print('brand objects removed:', len(gone))
sc.render.use_overwrite = False; sc.render.use_placeholder = True  # a re-run render resumes instead of starting over
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(EP, 'scene.blend'))
print('saved', os.path.join(EP, 'scene.blend'), 'frames', N)
_tick('save')
