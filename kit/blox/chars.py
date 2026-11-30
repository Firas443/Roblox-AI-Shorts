"""Roblox-look blocky characters for Blender 5.x (rigid parts parented to bones).

API (see bottom of file docstring for details):
  make_char(name, spec) -> armature
  place(arm, frame, loc, yaw_deg)
  pose(arm, frame, anim, phase=0.0, amount=1.0)
  face(arm, frame, expr, viseme=None, blink=0.0, look=(0,0), mix_from=None, mix=1.0)
  body_parts(arm) -> [mesh objects]
Units: adult (height 1.0) is ~5.5 tall, feet on Z=0 at the armature origin, facing -Y.
Walk: 1.0 s cycle, stride 2.6*height per cycle. Run: 0.6 s cycle, stride 4.0*height per cycle.
"""
import bpy, bmesh, math
import keys   # key only where values change (same animation, far fewer keys)
from mathutils import Matrix, Vector, Euler, Quaternion

ANIMS = ['idle', 'talk', 'walk', 'run', 'point', 'shrug', 'shock', 'scared', 'cheer', 'eat',
         'cross_arms', 'think', 'sad', 'angry', 'wave', 'sit', 'facepalm',
         'hold', 'carry', 'give', 'throw', 'hug', 'hold_hand', 'high_five', 'cry', 'kneel', 'look_back', 'nod',
         'headshake', 'jump_joy', 'fall',
         'clap', 'thumbs_up', 'salute', 'arms_open', 'hands_hips', 'bow', 'peek', 'crouch', 'reach_up', 'push', 'pull', 'pray', 'yawn', 'scratch_head', 'phone', 'read', 'wipe_tears', 'flinch', 'slump', 'surrender', 'head_tilt', 'what', 'dance', 'sit_floor', 'hug_knees', 'stomp', 'shiver', 'point_up', 'hands_on_head', 'cover_mouth', 'fist_pump', 'kick', 'wave_both', 'sneak', 'flee']
EXPRS = ['neutral', 'smile', 'grin', 'laugh', 'shock', 'scared', 'sad', 'worried', 'angry', 'cry', 'shy',
         'surprised', 'excited', 'love', 'wink', 'confused', 'disgust', 'sleepy', 'bored', 'determined', 'evil', 'nervous', 'proud', 'pout', 'grimace',
         'smug', 'think', 'blink']
VISEMES = ['A', 'O', 'E', 'M']
HAIR_STYLES = ['short', 'curly', 'spiky', 'cap', 'long', 'pigtails', 'bald', 'bun', 'grey_old',
               'buzz', 'afro', 'mohawk', 'ponytail', 'bob', 'braids', 'messy']
HATS = ['beanie', 'tophat', 'crown', 'headphones', 'bow', 'headband', 'chef', 'party']

# ---------------------------------------------------------------- rig layout (adult, rest)
HEAD_C = Vector((0, 0, 4.66))
HEAD_R = 0.62
HEAD_H = 1.22
HEAD_BEV = 0.2
FACE_SX, FACE_SY = 1.45, 1.15
BONES = [  # name, head, tail, parent
    ('root', (0, 0, 0), (0, 0, 0.5), None),
    ('torso', (0, 0, 2.0), (0, 0, 4.0), 'root'),
    ('head', (0, 0, 4.0), tuple(HEAD_C), 'torso'),
    ('upper_arm.L', (1.5, 0, 3.75), (1.5, 0, 3.0), 'torso'),
    ('lower_arm.L', (1.5, 0, 3.0), (1.5, 0, 2.3), 'upper_arm.L'),
    ('hand.L', (1.5, 0, 2.3), (1.5, 0, 2.0), 'lower_arm.L'),
    ('upper_arm.R', (-1.5, 0, 3.75), (-1.5, 0, 3.0), 'torso'),
    ('lower_arm.R', (-1.5, 0, 3.0), (-1.5, 0, 2.3), 'upper_arm.R'),
    ('hand.R', (-1.5, 0, 2.3), (-1.5, 0, 2.0), 'lower_arm.R'),
    ('upper_leg.L', (0.5, 0, 1.75), (0.5, 0, 1.0), 'root'),
    ('lower_leg.L', (0.5, 0, 1.0), (0.5, 0, 0.25), 'upper_leg.L'),
    ('foot.L', (0.5, 0, 0.25), (0.5, -0.5, 0.25), 'lower_leg.L'),
    ('upper_leg.R', (-0.5, 0, 1.75), (-0.5, 0, 1.0), 'root'),
    ('lower_leg.R', (-0.5, 0, 1.0), (-0.5, 0, 0.25), 'upper_leg.R'),
    ('foot.R', (-0.5, 0, 0.25), (-0.5, -0.5, 0.25), 'lower_leg.R'),
]
BONE_NAMES = [b[0] for b in BONES]
SHOULDER_Z, L_UP, L_LO = 3.75, 0.75, 0.7
HIP_Z = 1.75


# ---------------------------------------------------------------- materials
def _mat(name, rgb, rough=0.42, sheen=0.0, emit=False):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    for k, v in (('Specular IOR Level', 0.35), ('Coat Weight', 0.12), ('Coat Roughness', 0.3),
                 ('Sheen Weight', sheen), ('Subsurface Weight', 0.0)):
        if k in b.inputs:
            b.inputs[k].default_value = v
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb, 1)
        b.inputs['Emission Strength'].default_value = 1.0
    return m


def _lin(c):
    return ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92


def _cmat(rgb, tag, **kw):
    """rgb given as display (sRGB) colour, like a colour picker"""
    return _mat('rbx_%s_%.3f_%.3f_%.3f' % (tag, *rgb), tuple(_lin(c) for c in rgb), **kw)


def _shade(me, ang=35):
    for p in me.polygons:
        p.use_smooth = True
    try:
        me.set_sharp_from_angle(angle=math.radians(ang))
    except Exception:
        pass


# ---------------------------------------------------------------- mesh builders
def _rbox(name, center, size, mat, bevel=0.1, seg=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])) + Vector(center)
    bev = min(bevel, min(size) * 0.45)
    bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=bev, segments=seg,
                    affect='EDGES', profile=0.5)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    _shade(me)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _limb_box(name, center, size, mat, round_top=True, round_bot=True, bev=0.08, bev_end=None):
    """Limb segment: vertical edges always rounded; top/bottom edges rounded only where asked, so two segments
    stacked with flat (unrounded) ends meet flush and read as one continuous Roblox-style block."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    c = Vector(center)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])) + c
    zt, zb = c.z + size[2] / 2, c.z - size[2] / 2
    edges = []
    for e in bm.edges:
        z0, z1 = e.verts[0].co.z, e.verts[1].co.z
        if abs(z0 - z1) > 1e-6 or (round_top and abs(z0 - zt) < 1e-6) or (round_bot and abs(z0 - zb) < 1e-6):
            edges.append(e)
    bmesh.ops.bevel(bm, geom=edges, offset=min(bev, min(size) * 0.45), segments=3, affect='EDGES', profile=0.5)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    _shade(me, 40)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _joint(name, center, width, r, mat):
    """Hinge filler (cylinder along X on the bend axis): hidden inside a straight limb, fills the wedge gap
    when the elbow / knee bends so a bent limb stays one solid shape."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r, radius2=r, depth=width)
    bm.transform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(math.radians(90), 4, 'Y'))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _join_meshes(name, parts):
    """parts: list of (bmesh-builder-callable(bm)) -> single object; each builder adds geometry."""
    bm = bmesh.new()
    for f in parts:
        f(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    return me


def _add_rbox(bm, center, size, bevel=0.1, seg=2, rot=None):
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    for v in tmp.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bmesh.ops.bevel(tmp, geom=list(tmp.edges) + list(tmp.verts), offset=min(bevel, min(size) * 0.45),
                    segments=seg, affect='EDGES', profile=0.5)
    M = Matrix.Translation(Vector(center)) @ (rot.to_matrix().to_4x4() if rot else Matrix())
    _merge(bm, tmp, M)


def _add_ico(bm, center, r, scale=(1, 1, 1), sub=1):
    tmp = bmesh.new()
    bmesh.ops.create_icosphere(tmp, subdivisions=sub, radius=r)
    M = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((*scale, 1))
    _merge(bm, tmp, M)


def _add_cone(bm, base, tip_dir, r, length, seg=6):
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, segments=seg, radius1=r, radius2=0.0, depth=length)
    d = Vector(tip_dir).normalized()
    q = Vector((0, 0, 1)).rotation_difference(d)
    M = Matrix.Translation(Vector(base) + d * length * 0.5) @ q.to_matrix().to_4x4()
    _merge(bm, tmp, M)


def _add_cyl(bm, center, r, depth, seg=24, bevel=0.0, scale=(1, 1, 1)):
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=depth)
    if bevel:
        cap_edges = [e for e in tmp.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
        bmesh.ops.bevel(tmp, geom=cap_edges, offset=bevel, segments=3, affect='EDGES', profile=0.5)
    M = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((*scale, 1))
    _merge(bm, tmp, M)


def _merge(bm, tmp, M):
    tmp.transform(M)
    me = bpy.data.meshes.new('_tmp')
    tmp.to_mesh(me); tmp.free()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)


def _obj(name, me, mat, smooth=True, ang=35):
    if smooth:
        _shade(me, ang)
    if mat is not None:
        me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _head_mesh(name, mat):
    bm = bmesh.new()
    # classic Roblox head: cylinder with strongly rounded top/bottom, slight barrel bulge
    bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=HEAD_R, radius2=HEAD_R, depth=HEAD_H)
    cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
    bmesh.ops.bevel(bm, geom=cap_edges, offset=HEAD_BEV, segments=6, affect='EDGES', profile=0.5)
    for v in bm.verts:
        v.co += HEAD_C
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- face geometry (strips wrapped on the head cylinder)
NCOL = 14
EPS_FACE, EPS_GLINT = 0.012, 0.022
EYE_X, EYE_Y, MOUTH_Y = 0.2, 0.04, -0.27


def _us():
    return [-math.cos(math.pi * i / (NCOL - 1)) for i in range(NCOL)]


def _sq(u):
    return math.sqrt(max(0.0, 1 - u * u))


def _eye(side, kind='oval', w=0.06, h=0.085, dx=0.0, dy=0.0, lid=None, lslant=0.0, glint=1.0):
    """returns (eye strip, glint strip). u=+1 is the outer corner."""
    cx, cy = side * EYE_X + side * dx * 0 + dx, EYE_Y + dy
    top, bot = [], []
    for u in _us():
        x = cx + side * u * w
        s = _sq(u)
        if kind == 'oval':
            t, b = h * s, -h * s
            if lid is not None:
                t = max(b, min(t, lid * h + lslant * u * h))
        elif kind == 'heart':   # two lobes on top, a point at the bottom
            lobe = math.sqrt(max(0.0, 1 - (2 * abs(u) - 1) ** 2))
            t = h * (0.95 * lobe + 0.2 * (1 - abs(u))); b = -h * 1.15 * (1 - abs(u)) ** 1.25
        elif kind == 'happy':
            c = h * 0.9 * (1 - u * u) - h * 0.2
            th = 0.026 * (0.55 + 0.45 * s)
            t, b = c + th, c - th
        else:  # line
            th = 0.017 * (0.6 + 0.4 * s)
            t, b = th, -th
        top.append((x, cy + t)); bot.append((x, cy + b))
    # glint (viewer upper-right, same for both eyes)
    gtop, gbot = [], []
    open_ = kind == 'oval'
    g = (0.022 * glint) if open_ else 0.0
    if open_ and lid is not None and lid < 0.6:
        g = 0.0
    gx, gy = cx + w * 0.32, cy + (h * 0.38 if open_ else 0)
    for u in _us():
        s = _sq(u)
        gtop.append((gx + u * g, gy + g * s)); gbot.append((gx + u * g, gy - g * s))
    return (top, bot), (gtop, gbot)


def _brow(side, by=0.27, tilt=0.0, curve=0.012, bw=0.075):
    top, bot = [], []
    cx = side * (EYE_X + 0.005)
    for u in _us():
        x = cx + side * u * bw
        c = by + tilt * (u + 1) / 2 - tilt / 2 + curve * (1 - u * u)
        th = 0.031 * (0.65 + 0.35 * _sq(u))
        top.append((x, c + th)); bot.append((x, c - th))
    return top, bot


def _mouth(kind, w=0.13, cx=0.0, cy=MOUTH_Y, a=0.0, d=0.0, t=0.018):
    top, bot = [], []
    for u in _us():
        x = cx + u * w
        s = _sq(u)
        if kind == 'line':      # a = slant
            c = a * u; th = t * (0.6 + 0.4 * s); T, B = c + th, c - th
        elif kind == 'arc':     # a = corner lift (+ smile / - frown)
            c = a * u * u - a * 0.35; th = t * (0.5 + 0.5 * s); T, B = c + th, c - th
        elif kind == 'D':       # d = depth, a = corner lift
            T = a * u * u + 0.012 * s; B = a * u * u - d * s
        elif kind == 'O':       # d = half height
            T, B = d * s, -d * s
        elif kind == 'open':    # a = top half, d = bottom half
            T, B = a * s, -d * s
        elif kind == 'wave':
            c = a * math.sin(2.5 * math.pi * u); th = t * (0.6 + 0.4 * s); T, B = c + th, c - th
        elif kind == 'teeth':   # wide clenched rectangle, a = height
            T, B = a * (0.4 + 0.6 * s), -a * (0.4 + 0.6 * s)
        elif kind == 'zigzag':  # nervous wobble
            c = a * (2 * abs(((u + 1) * 2.5) % 2 - 1) - 1); th = t * (0.6 + 0.4 * s); T, B = c + th, c - th
        elif kind == 'cat':     # :3
            c = a * abs(math.sin(math.pi * u)) - a * 0.5; th = t * (0.6 + 0.4 * s); T, B = c + th, c - th
        elif kind == 'lop':     # one-sided smirk
            c = a * ((u + 1) / 2) ** 2 - a * 0.3; th = t * (0.55 + 0.45 * s); T, B = c + th, c - th
        top.append((x, cy + T)); bot.append((x, cy + B))
    return top, bot


def _expr_shapes(e):
    """returns dict region -> list of strips. regions: eyes (eyeL, eyeR, glintL, glintR), brows, mouth"""
    E = lambda **k: (_eye(1, **k), _eye(-1, **k))
    if e == 'neutral':
        eyes = E(); br = dict(); m = _mouth('line', w=0.11)
    elif e == 'smile':
        eyes = E(h=0.08); br = dict(by=0.28, curve=0.02); m = _mouth('arc', w=0.15, a=0.055, t=0.02)
    elif e == 'grin':
        eyes = E(kind='happy', w=0.072, h=0.05); br = dict(by=0.3, curve=0.025)
        m = _mouth('D', w=0.17, cy=-0.215, a=0.025, d=0.13)
    elif e == 'laugh':
        eyes = E(kind='happy', w=0.078, h=0.058); br = dict(by=0.32, curve=0.03)
        m = _mouth('D', w=0.2, cy=-0.195, a=0.03, d=0.175)
    elif e == 'shock':
        eyes = E(w=0.078, h=0.112); br = dict(by=0.36, curve=0.03); m = _mouth('O', w=0.065, cy=-0.29, d=0.085)
    elif e == 'scared':
        eyes = E(w=0.072, h=0.1); br = dict(by=0.34, tilt=-0.06, curve=0.01)
        m = _mouth('open', w=0.15, cy=-0.29, a=0.025, d=0.05)
    elif e == 'sad':
        eyes = E(h=0.072, lid=0.75, lslant=-0.35); br = dict(by=0.29, tilt=-0.075, curve=0.0)
        m = _mouth('arc', w=0.12, cy=-0.29, a=-0.045, t=0.02)
    elif e == 'worried':
        eyes = E(w=0.064, h=0.09); br = dict(by=0.31, tilt=-0.06, curve=0.005)
        m = _mouth('wave', w=0.12, cy=-0.28, a=0.012, t=0.017)
    elif e == 'angry':
        eyes = E(w=0.064, h=0.075, lid=0.55, lslant=0.45); br = dict(by=0.225, tilt=0.09, curve=-0.005)
        m = _mouth('arc', w=0.12, cy=-0.29, a=-0.04, t=0.027)
    elif e == 'smug':
        eyes = E(w=0.064, h=0.075, lid=0.3, lslant=0.0)
        br = {'L': dict(by=0.31, tilt=0.02, curve=0.02), 'R': dict(by=0.255, tilt=0.0, curve=0.0)}
        m = _mouth('lop', w=0.12, cx=0.02, a=0.06, t=0.02)
    elif e == 'think':
        eyes = E(dx=0.025, dy=0.025)
        br = {'L': dict(by=0.33, tilt=0.0, curve=0.02), 'R': dict(by=0.255, tilt=0.03, curve=0.0)}
        m = _mouth('line', w=0.075, cx=0.05, a=0.018)
    elif e == 'cry':   # squeezed eyes, sobbing open mouth (tears come from the face fx)
        eyes = E(w=0.07, h=0.05, lid=0.85, lslant=-0.45); br = dict(by=0.3, tilt=-0.1, curve=-0.005)
        m = _mouth('open', w=0.15, cy=-0.29, a=-0.035, d=0.06)
    elif e == 'shy':   # small smile, eyes down (blush comes from the face fx)
        eyes = E(h=0.07, dy=-0.02, lid=0.35); br = dict(by=0.3, tilt=-0.03, curve=0.015)
        m = _mouth('arc', w=0.1, a=0.035, t=0.018)
    elif e == 'surprised':   # happy surprise
        eyes = E(w=0.074, h=0.108, glint=1.3); br = dict(by=0.37, curve=0.035); m = _mouth('D', w=0.11, cy=-0.24, a=0.02, d=0.11)
    elif e == 'excited':
        eyes = E(w=0.074, h=0.1, glint=1.9); br = dict(by=0.35, curve=0.035); m = _mouth('D', w=0.19, cy=-0.2, a=0.035, d=0.16)
    elif e == 'love':
        eyes = E(kind='heart', w=0.075, h=0.075); br = dict(by=0.33, curve=0.03); m = _mouth('arc', w=0.14, a=0.06, t=0.02)
    elif e == 'wink':
        eyes = (_eye(1, kind='happy', w=0.07, h=0.05), _eye(-1, h=0.088, glint=1.2))
        br = {'L': dict(by=0.27, tilt=-0.02, curve=0.02), 'R': dict(by=0.32, curve=0.025)}; m = _mouth('lop', w=0.13, cx=0.02, a=0.065, t=0.02)
    elif e == 'confused':
        eyes = (_eye(1, w=0.06, h=0.075), _eye(-1, w=0.066, h=0.095))
        br = {'L': dict(by=0.25, tilt=0.03, curve=0.0), 'R': dict(by=0.36, tilt=-0.02, curve=0.03)}; m = _mouth('wave', w=0.1, cx=0.03, a=0.012, t=0.017)
    elif e == 'disgust':
        eyes = E(w=0.062, h=0.07, lid=0.45, lslant=0.2); br = {'L': dict(by=0.24, tilt=0.07, curve=-0.01), 'R': dict(by=0.27, tilt=0.05)}
        m = _mouth('lop', w=0.12, cx=-0.02, a=-0.05, t=0.022)
    elif e == 'sleepy':
        eyes = E(w=0.064, h=0.08, lid=0.15, lslant=-0.1); br = dict(by=0.27, tilt=-0.02, curve=0.005); m = _mouth('O', w=0.035, cy=-0.28, d=0.03)
    elif e == 'bored':
        eyes = E(w=0.064, h=0.08, lid=0.35, lslant=0.0); br = dict(by=0.255, tilt=0.0, curve=0.0); m = _mouth('line', w=0.09, cx=0.03, a=-0.01)
    elif e == 'determined':
        eyes = E(w=0.064, h=0.08, lid=0.55, lslant=0.3); br = dict(by=0.24, tilt=0.06, curve=-0.003); m = _mouth('line', w=0.1, t=0.022)
    elif e == 'evil':
        eyes = E(w=0.066, h=0.075, lid=0.45, lslant=0.5); br = dict(by=0.23, tilt=0.1, curve=-0.01)
        m = _mouth('D', w=0.17, cy=-0.215, a=0.06, d=0.09)
    elif e == 'nervous':
        eyes = E(w=0.06, h=0.088, glint=0.8); br = dict(by=0.32, tilt=-0.07, curve=0.005); m = _mouth('zigzag', w=0.12, cy=-0.28, a=0.012, t=0.016)
    elif e == 'proud':
        eyes = E(kind='happy', w=0.07, h=0.045); br = dict(by=0.32, curve=0.03); m = _mouth('lop', w=0.13, a=0.06, t=0.02)
    elif e == 'pout':
        eyes = E(w=0.064, h=0.086); br = dict(by=0.29, tilt=-0.05, curve=0.0); m = _mouth('O', w=0.04, cy=-0.27, d=0.025)
    elif e == 'grimace':
        eyes = E(w=0.062, h=0.07, lid=0.5, lslant=-0.2); br = dict(by=0.3, tilt=-0.08, curve=0.0); m = _mouth('teeth', w=0.17, cy=-0.27, a=0.06)
    elif e == 'blink':
        eyes = E(kind='line', w=0.062); br = dict(); m = _mouth('line', w=0.11)
    else:
        raise ValueError(e)
    if 'L' in br:
        bl, brr = _brow(1, **br['L']), _brow(-1, **br['R'])
    else:
        bl, brr = _brow(1, **br), _brow(-1, **br)
    (eL, gL), (eR, gR) = eyes
    return {'eyes': [eL, eR], 'glint': [gL, gR], 'brows': [bl, brr], 'mouth': [m]}


def _vis_mouth(v):
    return {'A': _mouth('D', w=0.13, cy=-0.225, a=0.008, d=0.13),
            'O': _mouth('O', w=0.06, cy=-0.28, d=0.075),
            'E': _mouth('open', w=0.16, cy=-0.27, a=0.025, d=0.045),
            'M': _mouth('line', w=0.1, t=0.024)}[v]


REGION_ORDER = ['eyes', 'brows', 'mouth', 'glint']


def _wrap(p, eps):
    x, z = p[0] * FACE_SX, p[1] * FACE_SY
    zs = HEAD_H / 2 - HEAD_BEV
    r = HEAD_R
    if abs(z) > zs:  # follow the rounded top/bottom (circular bevel profile)
        dz = min(abs(z) - zs, HEAD_BEV * 0.97)
        r = HEAD_R - HEAD_BEV + math.sqrt(HEAD_BEV ** 2 - dz * dz)
        eps = eps / max(0.25, (r - HEAD_R + HEAD_BEV) / HEAD_BEV)
    r += eps
    th = x / r
    return Vector((r * math.sin(th), -r * math.cos(th), z)) + HEAD_C


def _flatten(shapes):
    """ordered list of (point2d, eps) for the mesh verts"""
    out = []
    for reg in REGION_ORDER:
        eps = EPS_GLINT if reg == 'glint' else EPS_FACE
        for top, bot in shapes[reg]:
            for i in range(NCOL):
                out.append((top[i], eps)); out.append((bot[i], eps))
    return out


def _face_object(name, mats):
    base = _expr_shapes('neutral')
    flat = _flatten(base)
    verts = [_wrap(p, e) for p, e in flat]
    faces, fmat = [], []
    k = 0
    for ri, reg in enumerate(REGION_ORDER):
        mi = {'eyes': 0, 'brows': 0, 'mouth': 1, 'glint': 2}[reg]
        for _ in base[reg]:
            for i in range(NCOL - 1):
                a = k + 2 * i
                faces.append((a, a + 2, a + 3, a + 1)); fmat.append(mi)
            k += 2 * NCOL
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    for p, mi in zip(me.polygons, fmat):
        p.material_index = mi
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.shape_key_add(name='Basis', from_mix=False)
    # region index ranges
    ranges, k = {}, 0
    for reg in REGION_ORDER:
        n = len(base[reg]) * 2 * NCOL
        ranges[reg] = (k, k + n); k += n

    def add_key(kname, shapes, regions):
        sk = ob.shape_key_add(name=kname, from_mix=False)
        fl = _flatten(shapes)
        for reg in regions:
            a, b = ranges[reg]
            for i in range(a, b):
                sk.data[i].co = _wrap(fl[i][0], fl[i][1])
        return sk

    for e in EXPRS:
        if e == 'neutral':
            continue
        sh = _expr_shapes(e)
        add_key('eyes_' + e, sh, ['eyes', 'glint'])
        add_key('brows_' + e, sh, ['brows'])
        add_key('mouth_' + e, sh, ['mouth'])
    for v in VISEMES:
        sh = dict(base); sh['mouth'] = [_vis_mouth(v)]
        add_key('vis_' + v, sh, ['mouth'])
    for axis, d in (('look_x', (0.032, 0)), ('look_y', (0, 0.026))):
        sh = {}
        for reg in REGION_ORDER:
            if reg in ('eyes', 'glint'):
                sh[reg] = [([(p[0] + d[0], p[1] + d[1]) for p in t], [(p[0] + d[0], p[1] + d[1]) for p in b])
                           for t, b in base[reg]]
            else:
                sh[reg] = base[reg]
        sk = add_key(axis, sh, ['eyes', 'glint'])
        sk.slider_min = -1.0
    return ob


def _glasses(name, mat):
    bm = bmesh.new()
    eps = 0.05
    rects = []
    for side in (1, -1):
        cx, cy, hw, hh, t = side * EYE_X, EYE_Y, 0.12, 0.1, 0.024
        rects += [((cx - hw, cy + hh - t), (cx + hw, cy + hh)), ((cx - hw, cy - hh), (cx + hw, cy - hh + t)),
                  ((cx - hw, cy - hh), (cx - hw + t, cy + hh)), ((cx + hw - t, cy - hh), (cx + hw, cy + hh))]
    rects.append(((-0.08, EYE_Y + 0.03), (0.08, EYE_Y + 0.055)))
    for (x0, y0), (x1, y1) in rects:
        n = max(2, int((x1 - x0) / 0.02) + 1)
        vs = []
        for i in range(n):
            x = x0 + (x1 - x0) * i / (n - 1)
            for y in (y0, y1):
                for e in (eps, eps + 0.03):
                    vs.append(bm.verts.new(_wrap((x, y), e)))
        for i in range(n - 1):
            a = [vs[4 * i + j] for j in range(4)]; b = [vs[4 * (i + 1) + j] for j in range(4)]
            # 0:(y0,in) 1:(y0,out) 2:(y1,in) 3:(y1,out)
            for q in ((0, 1, 3, 2), (2, 3, 3, 2), (0, 2, 2, 0), (1, 3, 3, 1)):
                pass
            bm.faces.new((a[1], b[1], b[3], a[3]))   # front
            bm.faces.new((a[0], a[2], b[2], b[0]))   # back
            bm.faces.new((a[0], b[0], b[1], a[1]))   # bottom
            bm.faces.new((a[2], a[3], b[3], b[2]))   # top
    # temples
    for side in (1, -1):
        x = side * (EYE_X + 0.12)
        p = _wrap((x, EYE_Y + 0.07), eps + 0.015)
        tmp_c = Vector((side * (HEAD_R + 0.03), (p.y - HEAD_C.y + 0.15) / 2 - 0.05, 0)) + HEAD_C
        _add_rbox(bm, (side * (HEAD_R * 0.93 + 0.03), -0.2, HEAD_C.z + EYE_Y + 0.06), (0.03, 0.5, 0.03), bevel=0.01, seg=1)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    return _obj(name, me, mat, smooth=False)


# ---------------------------------------------------------------- hair v2: scalp shell + smooth pointed locks
# Head-local coords (origin = HEAD_C). Directions: az 0 = front (-Y, the face), +90 = character's left (+X),
# 180 = back; el 90 = top of the head. Locks get a Subdivision modifier, so their coarse tapered prisms render as
# the chunky, smooth, pointed clumps of Roblox hair accessories.
_HZ, _HRC = HEAD_H / 2 - HEAD_BEV, HEAD_R - HEAD_BEV  # where the rounded top starts (height, radius)


def _in_head(p, grow=0.0):
    rho = math.hypot(p.x, p.y); z = abs(p.z)
    if z > HEAD_H / 2 + grow or rho > HEAD_R + grow: return False
    if z > _HZ and rho > _HRC: return (rho - _HRC) ** 2 + (z - _HZ) ** 2 <= (HEAD_BEV + grow) ** 2
    return True


def _hp(el, az, off=0.0):
    """point on the head surface in direction (el, az), pushed `off` outward along the surface normal"""
    e, a = math.radians(el), math.radians(az)
    v = Vector((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)))
    lo, hi = 0.0, 2.0
    for _ in range(30):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if _in_head(v * m) else (lo, m)
    p = v * lo
    rho = math.hypot(p.x, p.y)
    dx, dy = (p.x / rho, p.y / rho) if rho > 1e-6 else (0.0, 0.0)
    qx, qz = max(rho - _HRC, 0.0), max(abs(p.z) - _HZ, 0.0)
    n = Vector((dx * qx, dy * qx, math.copysign(qz, p.z)))
    if n.length < 1e-6:
        n = Vector((dx, dy, 0)) if abs(p.z) < _HZ else Vector((0, 0, math.copysign(1, p.z)))
    return p + n.normalized() * off


def _hairline(az, front=0.47, side=-0.08, back=-0.4):
    """lowest z of the scalp shell at azimuth az: high over the face, down past the ears, low at the nape"""
    a = abs(((az + 180) % 360) - 180)
    if a <= 42: return front
    if a <= 90: return front + (side - front) * (0.5 - 0.5 * math.cos(math.pi * (a - 42) / 48))
    return side + (back - side) * (0.5 - 0.5 * math.cos(math.pi * (a - 90) / 90))


def _add_shell(bm, off=0.05, lift=0.06, line=None):
    """scalp: the head shape grown by `off`, cut along the hairline (verts below it are pulled up to it)"""
    line = line or _hairline
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, segments=48, radius1=HEAD_R + off, radius2=HEAD_R + off,
                          depth=HEAD_H + 2 * off)
    cap = [e for e in tmp.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
    bmesh.ops.bevel(tmp, geom=cap, offset=HEAD_BEV + off, segments=7, affect='EDGES', profile=0.5)
    for v in tmp.verts:
        az = math.degrees(math.atan2(v.co.x, -v.co.y))
        v.co.z = max(v.co.z, line(az))
        if v.co.z > 0.25: v.co.z += lift * (v.co.z - 0.25) / 0.45  # a little volume on top
    _merge(bm, tmp, Matrix())


def _add_lock(bm, pts, w, t, tip=0.14, center=(0, 0, -0.15)):
    """one tapered clump along pts: width w (across), thickness t (out from the head), ends in a soft point"""
    pts = [Vector(p) for p in pts]; n = len(pts); C = Vector(center)
    rings = []
    for i, p in enumerate(pts):
        s = i / (n - 1)
        T = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        N = p - C; N = (N - N.dot(T) * T).normalized()
        B = T.cross(N)
        k = 1 - (1 - tip) * s ** 1.4
        rings.append([bm.verts.new(p + B * sx * w * k / 2 + N * sy * t * max(k, 0.25) / 2)
                      for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for a, b in zip(rings, rings[1:]):
        for j in range(4):
            bm.faces.new((a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])


def _sweep(el0, az0, el1, az1, off0, off1, n=4, bulge=0.06):
    """path over the head from (el0, az0) to (el1, az1), offset rising from off0 to off1, bowed outward"""
    return [_hp(el0 + (el1 - el0) * i / (n - 1), az0 + (az1 - az0) * i / (n - 1),
                off0 + (off1 - off0) * i / (n - 1) + bulge * math.sin(math.pi * i / (n - 1))) for i in range(n)]


def _hair_mesh(name, bm, mat, subsurf=2, ang=60):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.transform(Matrix.Translation(HEAD_C))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = _obj(name, me, mat, smooth=True, ang=ang)
    if subsurf:
        md = ob.modifiers.new('smooth', 'SUBSURF'); md.levels = subsurf; md.render_levels = subsurf
    return ob


def _hair(name, style, mat, mat2=None):
    """Roblox-accessory style hair: a scalp shell plus smooth pointed locks (bangs, sides, back) per style."""
    if style == 'bald':
        return []
    obs, shell, locks = [], bmesh.new(), bmesh.new()
    L = lambda pts, w, t, tip=0.14: _add_lock(locks, pts, w, t, tip)

    def sides_back(low_side=6, low_back=-18, w=0.34, t=0.2, back_az=(130, 155, 180, 205, 230)):
        for s in (1, -1):  # over the ears, tips pointing down
            for az in (72, 96, 118):
                L(_sweep(48, s * az, low_side, s * (az + 6), 0.05, 0.07, bulge=0.05), w, t)
        for az in back_az:  # nape
            L(_sweep(55, az, low_back, az, 0.05, 0.08, bulge=0.06), w * 1.05, t)

    if style == 'short':  # side-swept boy cut: bangs sweep to the right, tufts lift on top
        _add_shell(shell)
        for i, az in enumerate((-46, -24, -2, 20, 42)):
            L(_sweep(70, az + 12, 38 - 2 * (i % 2), az - 24, 0.04, 0.09, bulge=0.1), 0.38, 0.22)
        for az in (-150, -110, -70, -30, 10, 50, 90, 130, 170):
            L(_sweep(62, az, 88, az + 160, 0.06, 0.14, n=3, bulge=0.05), 0.42, 0.2)
        sides_back()
    elif style == 'spiky':  # anime spikes up and back, sharp bangs
        _add_shell(shell, lift=0.02)
        for el, azs, ln in ((62, range(-150, 181, 40), 0.55), (80, range(-180, 180, 72), 0.62)):
            for az in azs:
                r = _hp(el, az, 0.03); out = (r - Vector((0, 0, -0.3))).normalized()
                tipp = r + out * ln + Vector((0, 0.18 if abs(az) < 100 else 0.05, 0.22))
                L([r, r.lerp(tipp, 0.5) + out * 0.05, tipp], 0.42, 0.34, tip=0.06)
        for az in (-30, -8, 14, 34):
            r = _hp(60, az, 0.05)
            L([r, _hp(44, az * 1.15, 0.14), _hp(34, az * 1.3, 0.2)], 0.3, 0.2, tip=0.06)
        sides_back(low_side=14, low_back=-8)
    elif style == 'curly':  # round puffs all over
        _add_shell(shell, off=0.07, lift=0.08)
        P = bmesh.new()
        for el, n, rr in ((8, 9, 0.24), (30, 13, 0.25), (52, 11, 0.26), (72, 7, 0.26), (90, 1, 0.26)):
            for k in range(n):
                az = 360 * k / n + el * 0.7
                a = abs(((az + 180) % 360) - 180)
                if a < 48 and el < 40: continue          # keep the face clear
                if el < 20 and a < 70: continue
                _add_ico(P, _hp(el, az, rr * 0.55), rr, sub=2)
        bmesh.ops.recalc_face_normals(P, faces=P.faces)
        P.transform(Matrix.Translation(HEAD_C))
        me = bpy.data.meshes.new(name + '_curls'); P.to_mesh(me); P.free()
        obs.append(_obj(name + '_curls', me, mat, smooth=True, ang=80))
    elif style == 'cap':  # baseball cap with hair peeking out at the sides and back
        cb = bmesh.new()
        _add_cyl(cb, (HEAD_C.x, HEAD_C.y + 0.02, HEAD_C.z + 0.6), HEAD_R + 0.07, 0.48, seg=40, bevel=0.22)
        _add_rbox(cb, (HEAD_C.x, HEAD_C.y - 0.82, HEAD_C.z + 0.42), (1.0, 0.52, 0.09), bevel=0.22, seg=4,
                  rot=Euler((math.radians(-6), 0, 0)))
        _add_cyl(cb, (HEAD_C.x, HEAD_C.y + 0.02, HEAD_C.z + 0.86), 0.075, 0.05, seg=16, bevel=0.02)
        me = bpy.data.meshes.new(name + '_cap'); cb.to_mesh(me); cb.free()
        obs.append(_obj(name + '_cap', me, mat2 or mat, ang=50))
        _add_shell(shell, line=lambda az: max(_hairline(az), 0.38 if abs(((az + 180) % 360) - 180) < 60 else -1))
        sides_back(low_side=4, low_back=-16, back_az=(140, 165, 195, 220))
    elif style == 'long':  # centre part, curtain bangs, long hair down the back and over the shoulders
        _add_shell(shell)
        for s in (1, -1):
            L(_sweep(80, s * 4, 40, s * 40, 0.05, 0.1, bulge=0.1), 0.42, 0.22)
            L(_sweep(74, s * 30, 26, s * 62, 0.05, 0.12, bulge=0.08), 0.42, 0.24)
            for az in (78, 98, 118):  # side curtains: full, behind the face plane, ending just above the shoulders
                top = _hp(48, s * az, 0.08)
                end = _hp(-48, s * az, 0.16) + Vector((s * 0.06, 0.06, 0))
                L([top, top.lerp(end, 0.33) + Vector((s * 0.08, 0, 0)), top.lerp(end, 0.66) + Vector((s * 0.08, 0, 0)), end],
                  0.5, 0.3, tip=0.25)
        for az in (128, 150, 172, 194, 216, 238):  # long back
            top = _hp(58, az, 0.08); mid = _hp(-10, az, 0.16)
            end = Vector((mid.x * 1.08, max(mid.y, 0.62) + 0.14, -1.3))
            L([top, mid, mid.lerp(end, 0.5) + Vector((0, 0.05, 0)), end], 0.5, 0.3, tip=0.25)
    elif style == 'pigtails':  # centre part + two tails with ties
        _add_shell(shell)
        for s in (1, -1):
            L(_sweep(80, s * 4, 40, s * 40, 0.05, 0.1, bulge=0.1), 0.4, 0.2)
            L(_sweep(72, s * 30, 30, s * 58, 0.05, 0.1, bulge=0.08), 0.38, 0.2)
            root = _hp(22, s * 100, 0.12)
            L([root, root + Vector((s * 0.28, 0.05, 0.02)), root + Vector((s * 0.45, 0.08, -0.25)),
               root + Vector((s * 0.42, 0.1, -0.62))], 0.38, 0.32, tip=0.18)
            T = bmesh.new(); _add_cyl(T, root + Vector((s * 0.1, 0.02, 0.01)), 0.15, 0.12, seg=16, bevel=0.03)
            T.transform(Matrix.Translation(HEAD_C) @ Matrix.Translation(root + Vector((s * 0.1, 0.02, 0.01)))
                        @ Matrix.Rotation(math.radians(90), 4, 'Y') @ Matrix.Translation(-(root + Vector((s * 0.1, 0.02, 0.01)))))
            me = bpy.data.meshes.new(name + '_tie%d' % s); T.to_mesh(me); T.free()
            obs.append(_obj(name + '_tie%d' % s, me, mat2 or mat))
        sides_back(low_side=20, back_az=(150, 180, 210))
    elif style == 'bun':  # slicked back into a top bun
        _add_shell(shell, lift=0.03)
        for az in (-50, -25, 0, 25, 50):
            L(_sweep(42, az, 84, 180 - az * 0.3, 0.03, 0.07, bulge=0.04), 0.4, 0.14, tip=0.4)
        B = bmesh.new()
        _add_ico(B, (0, 0.48, 0.78), 0.33, scale=(1, 1, 0.9), sub=3)
        _add_cyl(B, (0, 0.42, 0.56), 0.2, 0.12, seg=16, bevel=0.03)
        B.transform(Matrix.Translation(HEAD_C))
        me = bpy.data.meshes.new(name + '_bun'); B.to_mesh(me); B.free()
        obs.append(_obj(name + '_bun', me, mat, smooth=True, ang=80))
    elif style == 'grey_old':  # bald on top, puffy fringe around the sides and back
        _add_shell(shell, off=0.03, line=lambda az: max(_hairline(az), 0.32 if abs(((az + 180) % 360) - 180) < 75 else 0.0),
                   lift=0.0)
        for s in (1, -1):  # puffy tufts over the ears, flicking outward
            for az, el in ((68, 34), (90, 30), (112, 28)):
                r = _hp(el, s * az, 0.1)
                L([r, _hp(el - 16, s * (az + 4), 0.2), _hp(el - 30, s * (az + 6), 0.18) + Vector((s * 0.08, 0, 0))],
                  0.5, 0.36, tip=0.3)
        for az in (140, 160, 180, 200, 220):
            L(_sweep(36, az, -14, az, 0.1, 0.16, n=3, bulge=0.08), 0.5, 0.34, tip=0.3)
        # keep only the fringe of the shell: drop its top
        for v in [v for v in shell.verts if v.co.z > 0.36]: shell.verts.remove(v)
    elif style == 'buzz':  # close crop: just the shell
        _add_shell(shell, off=0.025, lift=0.0)
    elif style == 'afro':  # big round puff
        _add_shell(shell, off=0.06, lift=0.05)
        P = bmesh.new(); _add_ico(P, (0, 0.18, 0.42), 0.9, scale=(1.08, 1.0, 0.86), sub=3)
        for k in range(14):   # lumpy outline
            az = 360 * k / 14; a = abs(((az + 180) % 360) - 180)
            if a < 50: continue
            _add_ico(P, _hp(25, az, 0.22), 0.34, sub=2)
        bmesh.ops.recalc_face_normals(P, faces=P.faces); P.transform(Matrix.Translation(HEAD_C))
        me = bpy.data.meshes.new(name + '_afro'); P.to_mesh(me); P.free()
        obs.append(_obj(name + '_afro', me, mat, smooth=True, ang=80))
    elif style == 'mohawk':  # shaved sides, a crest of spikes front to back
        _add_shell(shell, off=0.015, lift=0.0)
        for el, az in ((55, 0), (70, 0), (85, 0), (85, 180), (70, 180), (52, 180), (32, 180)):
            r = _hp(el, az, 0.02); out = (r - Vector((0, 0, -0.2))).normalized()
            L([r, r + out * 0.3, r + out * 0.62 + Vector((0, 0.08, 0.05))], 0.34, 0.2, tip=0.05)
    elif style == 'ponytail':  # swept bangs, tight sides, one tail at the back
        _add_shell(shell)
        for i, az in enumerate((-40, -15, 10, 35)):
            L(_sweep(70, az + 12, 40, az - 22, 0.04, 0.08, bulge=0.08), 0.38, 0.2)
        root = _hp(40, 180, 0.1)
        L([root, root + Vector((0, 0.32, -0.08)), root + Vector((0, 0.42, -0.55)), root + Vector((0, 0.36, -1.05))], 0.42, 0.36, tip=0.2)
        T = bmesh.new(); _add_cyl(T, (0, 0, 0), 0.17, 0.12, seg=16, bevel=0.03)
        T.transform(Matrix.Translation(HEAD_C + root + Vector((0, 0.1, 0))) @ Matrix.Rotation(math.radians(80), 4, 'X'))
        me = bpy.data.meshes.new(name + '_tie'); T.to_mesh(me); T.free(); obs.append(_obj(name + '_tie', me, mat2 or mat))
        sides_back(low_side=12, low_back=10, back_az=(150, 210))
    elif style == 'bob':  # chin-length, straight bangs
        _add_shell(shell, off=0.06)
        for az in (-42, -21, 0, 21, 42):
            L(_sweep(78, az, 44, az * 1.05, 0.06, 0.1, bulge=0.06), 0.42, 0.22, tip=0.5)
        for s_ in (1, -1):
            for az in (70, 92, 114, 136):
                L(_sweep(50, s_ * az, -38, s_ * (az + 4), 0.08, 0.14, bulge=0.06), 0.46, 0.28, tip=0.55)
        for az in (156, 180, 204):
            L(_sweep(56, az, -34, az, 0.08, 0.14, bulge=0.06), 0.48, 0.28, tip=0.55)
    elif style == 'braids':  # centre part, two long braids over the shoulders
        _add_shell(shell)
        for s_ in (1, -1):
            L(_sweep(80, s_ * 4, 40, s_ * 40, 0.05, 0.1, bulge=0.1), 0.4, 0.2)
        P = bmesh.new()
        for s_ in (1, -1):
            top = _hp(0, s_ * 100, 0.14)
            for k in range(9):
                _add_ico(P, top + Vector((s_ * 0.06, -0.12 * min(k, 3) / 3, -0.17 * k)), 0.16 - 0.006 * k, sub=2)
        bmesh.ops.recalc_face_normals(P, faces=P.faces); P.transform(Matrix.Translation(HEAD_C))
        me = bpy.data.meshes.new(name + '_braids'); P.to_mesh(me); P.free()
        obs.append(_obj(name + '_braids', me, mat, smooth=True, ang=80))
        sides_back(low_side=10, back_az=(150, 180, 210))
    elif style == 'messy':  # bed-head: locks every which way
        _add_shell(shell, lift=0.05)
        import random as _rnd
        rr = _rnd.Random(name)
        for k in range(16):
            az = rr.uniform(-180, 180); el = rr.uniform(45, 88)
            if abs(az) < 50 and el < 60: el = 62
            L(_sweep(el, az, el + rr.uniform(-30, 25), az + rr.uniform(-70, 70), 0.05, 0.16, n=3, bulge=0.08), 0.4, 0.24, tip=0.1)
        sides_back(low_side=10)
    else:
        raise ValueError(style)
    if len(shell.verts):
        bmesh.ops.recalc_face_normals(shell, faces=shell.faces)
        shell.transform(Matrix.Translation(HEAD_C))
        me = bpy.data.meshes.new(name); shell.to_mesh(me)
        obs.append(_obj(name, me, mat, smooth=True, ang=70))
    shell.free()
    if len(locks.verts):
        obs.append(_hair_mesh(name + '_locks', locks, mat))
    else:
        locks.free()
    return obs


def _hair_v1(name, style, mat, mat2=None):
    """previous slab-style hair (kept for reference / fallback)"""
    if style == 'bald':
        return []
    H = HEAD_C
    P = lambda x, y, z: (H.x + x, H.y + y, H.z + z)
    obs = []
    bm = bmesh.new()

    def base(top=0.4):
        _add_rbox(bm, P(0, 0.03, 0.66), (1.36, 1.34, 0.4), bevel=0.16, seg=3)            # crown block
        _add_rbox(bm, P(0, 0.42, 0.22), (1.34, 0.5, 0.78), bevel=0.15, seg=3)            # back
        for s in (1, -1):
            _add_rbox(bm, P(s * 0.6, 0.12, 0.33), (0.18, 0.95, 0.58), bevel=0.07, seg=2)  # sides
        _add_rbox(bm, P(0.08, -0.6, 0.55), (1.1, 0.16, 0.16), bevel=0.07, seg=2)        # fringe edge

    if style == 'short':
        base()
        for i, x in enumerate((-0.42, -0.14, 0.14, 0.42)):  # chunky tufts on top
            _add_rbox(bm, P(x, -0.38 + 0.05 * (i % 2), 0.82), (0.36, 0.42, 0.18), bevel=0.08, seg=2,
                      rot=Euler((math.radians(-15), 0, math.radians(8 * (i - 1.5)))))
    elif style == 'curly':
        base()
        for el, n, rr in ((20, 12, 0.27), (46, 10, 0.28), (70, 6, 0.27), (90, 1, 0.28)):
            for k in range(n):
                az = 2 * math.pi * k / n + el * 0.05
                e = math.radians(el)
                v = Vector((math.cos(e) * math.sin(az), -math.cos(e) * math.cos(az), math.sin(e)))
                c = Vector((0, 0.05, 0.3)) + Vector((v.x * 0.66, v.y * 0.68, v.z * 0.52))
                if c.y < -0.2 and c.z - rr < 0.42:
                    continue
                _add_ico(bm, P(*c), rr, scale=(1, 1, 0.8), sub=1)
    elif style == 'spiky':
        base()
        for k in range(9):
            az = 2 * math.pi * k / 9
            d = Vector((0.45 * math.sin(az), -0.45 * math.cos(az) * 0.9 + 0.05, 1.0))
            b = Vector((0.42 * math.sin(az), -0.42 * math.cos(az) + 0.05, 0.7))
            _add_cone(bm, P(*b), d, 0.2, 0.5)
        _add_cone(bm, P(0, 0.05, 0.75), (0, -0.2, 1), 0.24, 0.55)
    elif style == 'cap':
        for s in (1, -1):
            _add_rbox(bm, P(s * 0.6, 0.12, 0.3), (0.18, 0.9, 0.5), bevel=0.07, seg=2)
        _add_rbox(bm, P(0, 0.42, 0.22), (1.3, 0.5, 0.6), bevel=0.15, seg=3)
        cb = bmesh.new()
        _add_cyl(cb, P(0, 0.02, 0.6), HEAD_R + 0.07, 0.48, seg=32, bevel=0.2)
        _add_rbox(cb, P(0, -0.86, 0.43), (1.0, 0.62, 0.07), bevel=0.03, seg=2)
        _add_cyl(cb, P(0, 0.02, 0.85), 0.07, 0.05, seg=12)
        me = bpy.data.meshes.new(name + '_cap'); cb.to_mesh(me); cb.free()
        obs.append(_obj(name + '_cap', me, mat2 or mat))
    elif style == 'long':
        base()
        _add_rbox(bm, P(0, 0.6, -0.25), (1.34, 0.3, 1.4), bevel=0.12, seg=3)
        for s in (1, -1):
            _add_rbox(bm, P(s * 0.66, 0.15, -0.02), (0.16, 0.85, 1.05), bevel=0.07, seg=2)
    elif style == 'pigtails':
        base()
        for s in (1, -1):
            _add_ico(bm, P(s * 0.8, 0.25, 0.1), 0.26, scale=(0.9, 0.9, 1.25), sub=2)
            _add_ico(bm, P(s * 0.68, 0.22, 0.32), 0.1, sub=1)
    elif style == 'bun':
        base()
        _add_ico(bm, P(0, 0.42, 0.88), 0.3, sub=2)
    elif style == 'grey_old':
        _add_rbox(bm, P(0, 0.42, 0.18), (1.34, 0.5, 0.55), bevel=0.15, seg=3)
        for s in (1, -1):
            _add_rbox(bm, P(s * 0.6, 0.15, 0.22), (0.18, 0.8, 0.45), bevel=0.07, seg=2)
    else:
        raise ValueError(style)
    if len(bm.verts):
        me = bpy.data.meshes.new(name); bm.to_mesh(me)
        obs.append(_obj(name, me, mat, smooth=style not in ('curly', 'spiky'), ang=40))
    bm.free()
    return obs


# ---------------------------------------------------------------- build
def _parent(ob, arm, bname):
    bone = arm.data.bones[bname]
    mw = ob.matrix_basis.copy()
    ob.parent = arm
    ob.parent_type = 'BONE'
    ob.parent_bone = bname
    ob.matrix_parent_inverse = (bone.matrix_local @ Matrix.Translation((0, bone.length, 0))).inverted()
    ob.matrix_basis = mw


def _shade_col(rgb, f):
    return tuple(max(0, min(1, c * f)) for c in rgb)



# ---------------------------------------------------------------- shirt prints (Beta Version)
from pathlib import Path as _Path
_WM = _Path(__file__).resolve().parents[1] / 'assets' / 'brand' / 'bv-wordmark-transparent.png'
_WMB = "iVBORw0KGgoAAAANSUhEUgAAAUAAAACICAMAAAChgsL1AAAAwFBMVEUAAAA75P3v8vcv4/n8/fw74uo64+8+vr4vh54tbILg8eQy46Y04q+u9abg8N+MlqaOl6eRlZ2hoqLI8Jt8fHwD/gJnna1k/P3p8rd9fbsaHSu38NJ1lKT8/n+hlW6qqv9y+G+l+uhfnNlA9/8AAP8Df////wD/vf8RE2YFbW0srPp9lKn/AADuoBg447V/f/9k8xBy65oVqCgkKTgiTF0kJTYv5KiVjwp4lHpA4+o1sMj/AP+u8V4sYXTKlVU/f780res4AAAAQHRSTlMA/PwdBqNhBMqZmWOTGGDloGcSXwIBGAMvBPdOVgMeAwgPG/8BAgEDDgIFlQEH0QIJEwdS8KQ3Dy5g+wEVjxUEozdX8AAACqpJREFUeNrtnGlD2zgQhmVkma7t+CIHKSkNIQEKlF7b7nbb7v7/f7UjO4lHysjxlbKb6v1AsCQ78eORNKPDjFlZWVlZWVlZWVlZWVlZWVlZWVlZWVlZWT2T+Okpv5/wOiUnp5zXKllLc1cXynQJ3ZCp2/Nc97UifD2uaiehie7xTUxwzoL8Mk6l0iXJExvIvXIPZSU9AkR3NtEzJiaA9DW6AHSZGyly3StIvipyB7Sl7bHA3fIlQK8U5ys9waPEyXTNgIJACAckRJHFlvq1J2tQXllycw3tG7h25h6A/okuP/qQ3/MrNjghdM6iE1JwyoiNdi+HAQbOWteC8zEkhNebFPipDiEox0Mq3SvtJwiJHO3LJgXoUL92UQ/KnyF/R/mF8szGAEEX8qZbALxh85oAHQeaMYVNQ4D5CYVZBUQOV75MAuTUhdYluXBogE5LgEAwawNwTpyiAOQYIFeOGwOUZywnBL+CrQaQ09dZExSmL2wL8ASavxYAXeqUEuBEBTaZaEAbAiyeQWBguwvQXPIAAMFuWgG82E2HhrG0wFD95V4ngB43ZQoCIMlvXbuF+lh6AHjygQ2aAxyws930OeNlHQ6rjKQpQGHEkl9dAxhWPAWhJvQBMAJfpoUFEnkDaBqJXqQHgI45T+xcPKh4Cj0B9H2t7W8B0KcATiiAogeAXmX7WA+gowMUbQFGcOzvB3jWFGBE+zEaQI8GeL0PIL5zLSswPgW9ZE8AIWhATRi7xQD9rcAC888TLRP4j9DlGHKJBkaAoQmg2Eq9d4gN8BG2KwVZJUBPP1IAOu0tUOlEVQs83z1Xsb21ykCE0RaoOYImgEKJRtW7/YKLGaupZ24fdktyzSQPABDHtpP840zPlIHI+5I45Unrjh/64bw2QHRSBUBRDVA7PDzA87IeFuMMSm3fDCSwq9J58QmAK93mwjYAQxKg0xtA8WwAsev9ngK4NFZa4qYo57EKoFJpr/+XAAfo/JFPNJHskAAhTx2VagvQ6QWg3wJghhKRszPCoUhgbubrAhQGgOu4dqufDhA6gqgTQByIoH9fGR1BLS6h2sBVdRuo+ohePwC9PhxpLZTTB54NAH0KoCGWqwdQ60S+mn2V7egU7XMeHqCvuCbaYILuB5IAbxnqOa4o69WaveYAhRBOBUBEsANA0cNgQsSyV2QksnaL91mgj06+KKvwqeoIBurQHhWJeHtCOT1zS/B5Afojd2QYD6wEeEJZYKRYYEiGTDrArTvydc9wFudPNMEOAJ3OAKP30NY1BoinlCIUlKixXEh5/MIE0PGqB1RXu8MsxSj9swL0P8qJzcYAXfYB90hULMf6BLiZESIJdgL41LkKS6NpDHCutHsmgLjjwL/ztCFAsbU0gw12AOh070RgDKoxQNxtR9glMgD8yrVptBYAi2aBkTNFzwrwZO4OmlfhC+T7oSt/3E4raXaB73jcpgovNlPrVO/yvAAv2KC5BZ7RAJVpJVRvv3QD6Hhbj4Uk2ArgU3uAUOu+1xjSr7LACDve+GBOOYIiaF6FdT96+1iCpz2zcjUBhh0AguvyHU3n0gD9KoA+PvuMnlZCXS/2oyf1AMKAtOJjLJbLJdUXi7YARRcLdJEnLCshAhjViIUVgLeoQTQ5ggH6mSsFoFAWS4Wm4E0dO3iqnJWrC1B0Auj6uBI2jIUxfqUBQNNKiiOI3UA1yqsakTYB3Bnaagcw7AIQjQZITw4DdAf7LBAHImoLGhn8GAUgbwXQEyhqDpzuQ/oi6AtgxBqOB+K1bX7muoO9nvQT7g1qD6gG9HCENlnZFiB7PoA4EFHnPX8awMCh85pY4JdnA+jqw18GgJx26PoAyHsAyJ8N4BW1to2YVjokwLAHgOFhOpH9AMm1bfoSQUYGFvwYAbaowpEJ4LnBEUQOcT8AvRYAWdVEXzOA52Y/UN/OQAI0xdV4WonRANu6MW0BejVnSptOaxojkRqOdAXAc8WTDsghj14AhmY3Jqy3uEiobXTTaU1E5bsaypVqAdDkSeNBAbV38fCsUj2Aoi7AyuVt2lRzo2nNKMIE1PWBeo9AzomcmAGeNwRYcbeBaWG6EGFFKBfQ0249AtwddWkE8AYDLGy1gwXWBlgxVthqjbTgekTY94CqCSBe2+azqlCE9wkwqLtGmv9kgPOmAPEUip9313MTwJBwA3sGKNpuc9AWu3fYaHP7qhnAgba0Sx/dMgMUm01vbQCaN9Lt7FSqmJwXpv6mNcAPE7chQLy2LSoA+lQowiiA7S2QNkFRe6uXvleuJ4BX5nlhcxsYqb3uLT2txKgZINYeIMmFUwBNmw13LDDoDPCiYmWCGaCvLifCCYOqbtjrAPCeJEjMCy+Ycbvrqm+A/lW+Zb0DwDNpga6yRHBSDbAI5a6J1UWevh062BmECEJqzQLacO0YNlx7Oxuur4sO+7r+huvIVxVdTGR7Vozv+ZQ2AMuUTRXeJgwKCzzfJsgGAW38F4q2AAUlTxu354GyCWe75X/rTXubfehKwc2W/y3CouCksH3lC7TD5u+GcIeHfUEJ9WKHJbtv/eaJ9X9esHmXgjQ3Zn4RhVKw81s7dt4Rgd7ZMap4uQSTJdWUK73MnHyXSjWGVq/uqJFmLtj7a08OrpX+E1d0MqmV4e62lsbJ57QqC97vvHhG+4rlfx2glZWVlZWVlZWVlZWVlZXV/1p3/5xamfUPIHpTge+NtaBOkvx+/GZl1o/Pn9mnCn6fXjhW1fr95cuXpuaPMcuvHsE7EuCE/Wbx1BAA/GzoLf6ydGqIGSrxGwuwnl7kdfiOagItwPoAbRvYqRcZ2l64kwF+ojsR6wfW5ndnjER+sBdWZrHfwYW5M/GzsXDdEZeqcHjiWlWI7+FnZWVlZWVl9bxaDqcZOpyiyG+oRoHvfgUc4+k033wloXD5Z1hn3f12MbD7+Iub0w6tpdnypoWNLdIkRckpOkjhObgbGx0vsmwsn8h0Ojxafi7LkvQSPgDKWzaWMOCeK+/3YxIncbreX+OO4zh+CxuoC8UlzCUYafxn/hWbP0eojM2ARnzJHuAjGSVJnN3H2XJIVtoxkAYbG8d/w1nr9o/NklkOcJxlQwkwlYVW0kb5LI2T/IkkSca+HSfAbyNpM3H6ERgu4ixmD+nD2rgIgFAW6C3iy2wW37Ci8fuTzbAFyufA3hQ2moJxJgmcIp8LO9JajACexpeJFJuarBXyHmIAPYsltMdh3sm+k/+zRZIUV4Lst+P4cprbaF6FwTYl+uGRVuEHaR+XYDqp/MhmSZYZyr4GW3sfpyPVAsfjWfx3dgOtZ5oDnC7iPxbS8hI2vI9TuNo4zu3xSC3wEXqPOHkcj+UHHCfm6gbvjYxTgDwG25rFj98exwVqeYw6kRzgH/BsOLuH0pCW5OnH2xFDhZN3B3XuNTSBSTozVeKhNFcoBF0DfGZMdj6yh4Bj6aqMZScCiOOb+6LE61Ussx6gZzlegO5Qtk/ZENyRjLkA8cHcCr5jYyZBADNweaBDTi5d6IVB6cZNSVLZ48oWMbmEq8iS+Z/0aAG+AwJwb0M2S3M/eJn7HC6z6iEmIYpIXw+qa/7B8jZwCKFgGRpnWe4OQonpI1vHIO6wSDzaWGRaDgNAM+ZmmbU/KysrKysrKysrKysrq19Z/wKGVx2NeLVVbQAAAABJRU5ErkJggg=="
def _wm_image():
    im = bpy.data.images.get('bv_print')
    if im: return im
    if _WM.exists():
        im = bpy.data.images.load(str(_WM)); im.name = 'bv_print'
    else:
        import base64, tempfile, os
        p = os.path.join(tempfile.gettempdir(), 'bv_print.png'); open(p, 'wb').write(base64.b64decode(_WMB))
        im = bpy.data.images.load(p); im.name = 'bv_print'
    im.pack(); return im

def _print_mat(plate):
    nm = 'rbx_print_plate' if plate else 'rbx_print'
    m = bpy.data.materials.get(nm)
    if m: return m
    m = bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes.get('Principled BSDF'); tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = _wm_image()
    tx.interpolation = 'Cubic'
    b.inputs['Roughness'].default_value = 0.6
    if plate:  # light print on a dark printed patch: reads on any shirt colour
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        mx.inputs[6].default_value = (0.012, 0.016, 0.03, 1)
        nt.links.new(tx.outputs['Alpha'], mx.inputs[0]); nt.links.new(tx.outputs['Color'], mx.inputs[7])
        nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    else:
        nt.links.new(tx.outputs['Color'], b.inputs['Base Color']); nt.links.new(tx.outputs['Alpha'], b.inputs['Alpha'])
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    return m

def _print_plane(name, center, width, back=False, plate=True):
    """Flat print on a body surface. Front faces -Y; back=True faces +Y. Aspect follows the wordmark."""
    im = _wm_image(); w = width; h = width * im.size[1] / max(1, im.size[0])
    if plate: w, h = w * 1.08, h * 1.25
    me = bpy.data.meshes.new(name); x0, x1, z0, z1 = -w / 2, w / 2, -h / 2, h / 2
    if back: vs = [(x1, 0, z0), (x0, 0, z0), (x0, 0, z1), (x1, 0, z1)]
    else: vs = [(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)]
    me.from_pydata(vs, [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(); su = 0.04 if plate else 0.0; sv = 0.1 if plate else 0.0
    for i, (u, v) in enumerate(((0 - su, 0 - sv), (1 + su, 0 - sv), (1 + su, 1 + sv), (0 - su, 1 + sv))): uv.data[i].uv = (u, v)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(_print_mat(plate)); ob.location = center
    for img_node in ob.data.materials[0].node_tree.nodes:
        if img_node.type == 'TEX_IMAGE': img_node.extension = 'CLIP'
    return ob

def make_char(name, spec):
    sc = bpy.context.scene
    skin = spec.get('skin', (1.0, 0.8, 0.6))
    shirt = spec.get('shirt', (0.2, 0.5, 0.9))
    pants = spec.get('pants', (0.15, 0.2, 0.5))
    shoes = spec.get('shoes', (0.12, 0.12, 0.14))
    hcol = spec.get('hair_color', (0.3, 0.18, 0.08))
    extras = spec.get('extras', [])
    sleeves = spec.get('sleeves', 'long' if ({'cardigan', 'jacket', 'labcoat', 'hoodie'} & set(extras)) else 'short')

    ad = bpy.data.armatures.new(name + '_rig')
    arm = bpy.data.objects.new(name, ad)
    sc.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    for o in bpy.context.selected_objects:
        o.select_set(False)
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for bn, h, t, p in BONES:
        eb = ad.edit_bones.new(bn)
        eb.head, eb.tail = h, t
        if p:
            eb.parent = ad.edit_bones[p]
            eb.use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    ad.display_type = 'STICK'
    arm.show_in_front = False
    arm.hide_render = True

    M_skin = _cmat(skin, 'skin', rough=0.4)
    M_shirt = _cmat(shirt, 'cloth', rough=0.5, sheen=0.25)
    M_pants = _cmat(pants, 'cloth', rough=0.5, sheen=0.25)
    M_shoes = _cmat(shoes, 'shoe', rough=0.45)
    M_hair = _cmat(hcol, 'hair', rough=0.5, sheen=0.3)
    parts = []

    def add(ob, bone, role):
        ob['rbx_role'] = role
        _parent(ob, arm, bone)
        parts.append(ob)

    wide = spec.get('build') == 'wide'   # a rounder, broader body (belly)
    add(_rbox(name + '_torso', (0, 0.0, 3.2), (2.0, 1.25 if wide else 1.0, 1.6), M_shirt, bevel=0.22 if wide else 0.1), 'torso', 'torso')
    add(_rbox(name + '_hips', (0, 0, 2.2), (1.98, 1.2 if wide else 0.98, 0.42), M_pants, bevel=0.14 if wide else 0.1), 'torso', 'torso')
    add(_head_mesh(name + '_head', M_skin), 'head', 'head')
    M_sole = _cmat(spec.get('sole_color', (0.93, 0.93, 0.9)), 'sole', rough=0.5)
    for s, sd in ((1, 'L'), (-1, 'R')):
        x = 1.5 * s
        if sleeves == 'long':
            # sleeve all the way: upper + forearm flush (one block when straight), small cuff edge, skin hand
            add(_limb_box(name + '_upper_arm.' + sd, (x, 0, 3.5), (0.96, 0.96, 1.0), M_shirt, round_bot=False), 'upper_arm.' + sd, 'arm')
            add(_limb_box(name + '_lower_arm.' + sd, (x, 0, 2.68), (0.96, 0.96, 0.64), M_shirt, round_top=False, bev=0.05), 'lower_arm.' + sd, 'arm')
            add(_joint(name + '_elbow.' + sd, (x, 0, 3.0), 0.9, 0.455, M_shirt), 'lower_arm.' + sd, 'arm')
            add(_limb_box(name + '_hand.' + sd, (x, 0, 2.18), (0.9, 0.9, 0.36), M_skin, round_top=False, bev=0.13), 'hand.' + sd, 'arm')
        else:
            # short sleeve: a slightly wider sleeve with a hem over the elbow; forearm + hand are one flush skin block
            add(_limb_box(name + '_upper_arm.' + sd, (x, 0, 3.47), (0.985, 0.985, 1.06), M_shirt, bev=0.07), 'upper_arm.' + sd, 'arm')
            add(_limb_box(name + '_lower_arm.' + sd, (x, 0, 2.66), (0.93, 0.93, 0.68), M_skin, round_top=False, round_bot=False), 'lower_arm.' + sd, 'arm')
            add(_joint(name + '_elbow.' + sd, (x, 0, 3.0), 0.86, 0.44, M_skin), 'lower_arm.' + sd, 'arm')
            add(_limb_box(name + '_hand.' + sd, (x, 0, 2.16), (0.93, 0.93, 0.32), M_skin, round_top=False, bev=0.14), 'hand.' + sd, 'arm')
        x = 0.5 * s
        add(_limb_box(name + '_upper_leg.' + sd, (x, 0, 1.5), (0.97, 0.97, 1.0), M_pants, round_bot=False, bev=0.06), 'upper_leg.' + sd, 'leg')
        M_shin = M_skin if ('shorts' in extras or 'skirt' in extras or 'dress' in extras) else M_pants
        add(_limb_box(name + '_lower_leg.' + sd, (x, 0, 0.64), (0.97, 0.97, 0.72), M_shin, round_top=False, round_bot=False, bev=0.06), 'lower_leg.' + sd, 'leg')
        add(_joint(name + '_knee.' + sd, (x, 0, 1.0), 0.9, 0.46, M_shin), 'lower_leg.' + sd, 'leg')
        # sneaker: rounded upper a touch wider than the leg, longer toe, light sole
        add(_limb_box(name + '_foot.' + sd, (x, -0.07, 0.175), (1.0, 1.12, 0.25), M_shoes, bev=0.1), 'foot.' + sd, 'leg')
        add(_limb_box(name + '_sole.' + sd, (x, -0.07, 0.045), (1.03, 1.16, 0.09), M_sole, bev=0.04), 'foot.' + sd, 'leg')

    # face
    M_ink = _mat('rbx_face_ink', (0.015, 0.015, 0.02), rough=0.55)
    M_mouth = _mat('rbx_face_mouth', (0.06, 0.012, 0.015), rough=0.55)
    M_glint = _mat('rbx_face_glint', (1, 1, 1), rough=0.4, emit=True)
    fo = _face_object(name + '_face', [M_ink, M_mouth, M_glint])
    fo['rbx_role'] = 'face'
    _parent(fo, arm, 'head')
    # hair
    for ob in _hair(name + '_hair', spec.get('hair', 'short'), M_hair,
                    _cmat(spec.get('cap_color', (0.1, 0.3, 0.85)), 'cap', rough=0.5)):
        ob['rbx_role'] = 'hair'
        _parent(ob, arm, 'head')
    # extras
    if 'glasses' in extras:
        g = _glasses(name + '_glasses', _mat('rbx_glasses', (0.05, 0.05, 0.06), rough=0.35))
        g['rbx_role'] = 'acc'; _parent(g, arm, 'head')
    acc = []
    if 'collar' in extras or 'tie' in extras:
        cc = _cmat(_shade_col(shirt, 0.92), 'collar', rough=0.5)
        for s in (1, -1):
            bmc = bmesh.new()
            _add_rbox(bmc, (0.25 * s, -0.51, 3.86), (0.42, 0.08, 0.2), bevel=0.03, seg=2,
                      rot=Euler((0, math.radians(-28 * s), 0)))
            me = bpy.data.meshes.new(name + '_collar' + str(s)); bmc.to_mesh(me); bmc.free()
            acc.append(_obj(name + '_collar' + str(s), me, cc))
    if 'tie' in extras:
        tc = _cmat(spec.get('tie_color', (0.8, 0.08, 0.08)), 'tie', rough=0.45)
        acc.append(_rbox(name + '_tieknot', (0, -0.53, 3.85), (0.2, 0.08, 0.17), tc, bevel=0.03))
        acc.append(_rbox(name + '_tie', (0, -0.525, 3.25), (0.24, 0.06, 1.0), tc, bevel=0.03))
    if 'pocket' in extras:
        acc.append(_rbox(name + '_pocket', (0.52, -0.51, 3.45), (0.38, 0.04, 0.34),
                         _cmat(_shade_col(shirt, 0.82), 'pocket', rough=0.5), bevel=0.03))
    if 'apron' in extras:
        ac = _cmat(spec.get('apron_color', (0.97, 0.97, 0.95)), 'apron', rough=0.55)
        acc.append(_rbox(name + '_apron', (0, -0.525, 2.75), (1.4, 0.06, 1.5), ac, bevel=0.04))
        acc.append(_rbox(name + '_apron_bib', (0, -0.525, 3.65), (0.9, 0.06, 0.45), ac, bevel=0.04))
        acc.append(_rbox(name + '_apron_pocket', (0, -0.565, 2.45), (0.7, 0.04, 0.32),
                         _cmat((0.9, 0.55, 0.6), 'apronpk', rough=0.5), bevel=0.03))
    if 'cardigan' in extras:
        inner = _cmat(spec.get('inner_color', (0.96, 0.95, 0.9)), 'inner', rough=0.5)
        acc.append(_rbox(name + '_inner', (0, -0.505, 3.35), (0.42, 0.04, 1.3), inner, bevel=0.02))
        bc = _cmat(_shade_col(shirt, 0.6), 'button', rough=0.4)
        for z in (3.5, 3.15, 2.8):
            acc.append(_rbox(name + '_btn%.1f' % z, (0.27, -0.53, z), (0.08, 0.04, 0.08), bc, bevel=0.02))
    for ob in acc:
        ob['rbx_role'] = 'acc'
        _parent(ob, arm, 'torso')
        parts.append(ob)

    # Beta Version prints: chest (unless a tie/apron/cardigan covers it), always the back, and the cap front
    prints = []
    if not ({'tie', 'apron', 'cardigan'} & set(extras)):
        prints.append(_print_plane(name + '_print_chest', (0, -0.512, 3.3), 1.45))
    prints.append(_print_plane(name + '_print_back', (0, 0.512, 3.35), 1.6, back=True))
    for ob in prints:
        ob['rbx_role'] = 'acc'; ob['brand'] = 1; _parent(ob, arm, 'torso'); parts.append(ob)
    if spec.get('hair') == 'cap':
        cp = _print_plane(name + '_print_cap', (HEAD_C.x, HEAD_C.y - 0.735, HEAD_C.z + 0.62), 0.62, plate=False)
        cp['rbx_role'] = 'hair'; cp['brand'] = 1; _parent(cp, arm, 'head')

    # ---- hats
    hat = spec.get('hat'); H_ = HEAD_C; top = H_.z + HEAD_H / 2
    if hat:
        M_hat = _cmat(spec.get('hat_color', (0.85, 0.2, 0.25)), 'hat', rough=0.55, sheen=0.2)
        M_gold = _mat('rbx_gold', (1.0, 0.72, 0.2), rough=0.25)
        hb = bmesh.new(); mat_h = M_hat
        if hat == 'beanie':
            _add_cyl(hb, (0, 0.02, top - 0.12), HEAD_R + 0.1, 0.62, seg=40, bevel=0.28)
            _add_cyl(hb, (0, 0.02, top - 0.38), HEAD_R + 0.13, 0.2, seg=40, bevel=0.05)
            _add_ico(hb, (0, 0.02, top + 0.26), 0.16, sub=2)
        elif hat == 'tophat':
            _add_cyl(hb, (0, 0.02, top + 0.03), HEAD_R + 0.42, 0.06, seg=40, bevel=0.02)
            _add_cyl(hb, (0, 0.02, top + 0.5), HEAD_R - 0.05, 0.9, seg=40, bevel=0.04)
        elif hat == 'crown':
            mat_h = M_gold
            _add_cyl(hb, (0, 0.02, top + 0.08), HEAD_R + 0.02, 0.26, seg=40, bevel=0.03)
            for k in range(8):
                a = 2 * math.pi * k / 8
                _add_cone(hb, Vector((math.sin(a) * (HEAD_R - 0.02), 0.02 - math.cos(a) * (HEAD_R - 0.02), top + 0.2)), Vector((0, 0, 1)), 0.13, 0.32)
        elif hat == 'headphones':
            mat_h = _cmat(spec.get('hat_color', (0.12, 0.12, 0.15)), 'hat', rough=0.4)
            for k in range(11):   # band over the top
                a = math.pi * k / 10
                _add_rbox(hb, (math.cos(a) * (HEAD_R + 0.2), 0.05, H_.z + 0.15 + math.sin(a) * (HEAD_H / 2 + 0.15)), (0.16, 0.22, 0.16), bevel=0.05, seg=2)
            for s_ in (1, -1): _add_cyl(hb, (s_ * (HEAD_R + 0.1), 0.05, H_.z - 0.05), 0.3, 0.22, seg=24, bevel=0.06, scale=(1, 1, 1))
        elif hat == 'bow':
            for s_ in (1, -1): _add_ico(hb, (s_ * 0.3, 0.05, top + 0.12), 0.22, scale=(1.3, 0.6, 1.0), sub=2)
            _add_ico(hb, (0, 0.05, top + 0.12), 0.11, sub=2)
        elif hat == 'headband':
            _add_cyl(hb, (0, 0.0, H_.z + 0.42), HEAD_R + 0.06, 0.16, seg=40, bevel=0.04)
        elif hat == 'chef':
            mat_h = _cmat((0.97, 0.97, 0.95), 'chefhat', rough=0.7)
            _add_cyl(hb, (0, 0.02, top + 0.0), HEAD_R + 0.06, 0.3, seg=40, bevel=0.05)
            for k in range(5):
                a = 2 * math.pi * k / 5; _add_ico(hb, (math.sin(a) * 0.32, 0.02 - math.cos(a) * 0.32, top + 0.45), 0.36, sub=2)
            _add_ico(hb, (0, 0.02, top + 0.55), 0.4, sub=2)
        elif hat == 'party':
            _add_cone(hb, Vector((0, 0.02, top - 0.02)), Vector((0, 0, 1)), 0.38, 0.95, seg=16)
            _add_ico(hb, (0, 0.02, top + 0.98), 0.12, sub=2)
        else:
            raise ValueError(f'hat {hat}: use {HATS}')
        me = bpy.data.meshes.new(name + '_hat'); hb.to_mesh(me); hb.free()
        ho = _obj(name + '_hat', me, mat_h, ang=50); ho['rbx_role'] = 'hair'; _parent(ho, arm, 'head')
    # ---- facial hair (in the hair colour)
    for fh in ('beard', 'mustache'):
        if fh in extras:
            fb = bmesh.new()
            if fh == 'beard':
                _add_rbox(fb, (0, -HEAD_R + 0.02, H_.z - 0.42), (1.05, 0.3, 0.42), bevel=0.14, seg=3)
                for s_ in (1, -1): _add_rbox(fb, (s_ * (HEAD_R - 0.04), -0.15, H_.z - 0.18), (0.18, 0.55, 0.55), bevel=0.07, seg=2)
            else:
                for s_ in (1, -1):
                    _add_rbox(fb, (s_ * 0.13, -HEAD_R - 0.03, H_.z - 0.26), (0.26, 0.08, 0.1), bevel=0.04, seg=2,
                              rot=Euler((0, math.radians(-12 * s_), 0)))
            me = bpy.data.meshes.new(name + '_' + fh); fb.to_mesh(me); fb.free()
            fo_ = _obj(name + '_' + fh, me, M_hair, ang=50); fo_['rbx_role'] = 'hair'; _parent(fo_, arm, 'head')
    # ---- sunglasses: dark lenses over the eyes
    if 'sunglasses' in extras:
        M_lens = _mat('rbx_lens', (0.02, 0.02, 0.03), rough=0.08)
        sb = bmesh.new()
        for s_ in (1, -1): _add_rbox(sb, (s_ * 0.27, -HEAD_R - 0.04, H_.z + 0.06), (0.4, 0.06, 0.26), bevel=0.06, seg=2)
        _add_rbox(sb, (0, -HEAD_R - 0.04, H_.z + 0.12), (0.2, 0.05, 0.05), bevel=0.02, seg=1)
        me = bpy.data.meshes.new(name + '_shades'); sb.to_mesh(me); sb.free()
        so_ = _obj(name + '_shades', me, M_lens, ang=50); so_['rbx_role'] = 'acc'; _parent(so_, arm, 'head')
    # ---- outfit pieces on the torso / hips
    out = []
    if 'hoodie' in extras:
        hc = _cmat(_shade_col(shirt, 0.88), 'hood', rough=0.55, sheen=0.2)
        out.append(_rbox(name + '_hood', (0, 0.42, 4.05), (1.5, 0.5, 0.42), hc, bevel=0.18))
        out.append(_rbox(name + '_hpocket', (0, -0.53, 2.75), (1.15, 0.06, 0.45), hc, bevel=0.04))
        for s_ in (1, -1): out.append(_rbox(name + '_string%d' % s_, (s_ * 0.18, -0.53, 3.7), (0.05, 0.04, 0.4), _cmat((0.95, 0.95, 0.95), 'string'), bevel=0.01))
    if 'jacket' in extras or 'labcoat' in extras:
        jc = _cmat(spec.get('jacket_color', (0.95, 0.95, 0.95) if 'labcoat' in extras else (0.2, 0.25, 0.35)), 'jacket', rough=0.5, sheen=0.2)
        ln = 2.2 if 'labcoat' in extras else 1.62
        for s_ in (1, -1):
            out.append(_rbox(name + '_jfront%d' % s_, (s_ * 0.66, -0.53, 4.0 - ln / 2), (0.72, 0.07, ln), jc, bevel=0.04))
            out.append(_rbox(name + '_jside%d' % s_, (s_ * 1.02, 0, 4.0 - ln / 2), (0.06, 1.04, ln), jc, bevel=0.03))
        out.append(_rbox(name + '_jback', (0, 0.53, 4.0 - ln / 2), (2.06, 0.07, ln), jc, bevel=0.04))
    if 'stripes' in extras:
        stc = _cmat(spec.get('stripe_color', (0.97, 0.97, 0.95)), 'stripe', rough=0.5)
        for z in (2.7, 3.15, 3.6):
            out.append(_rbox(name + '_stripe%.1f' % z, (0, 0, z), (2.03, 1.03, 0.16), stc, bevel=0.03))
    if 'scarf' in extras:
        scc = _cmat(spec.get('scarf_color', (0.85, 0.2, 0.2)), 'scarf', rough=0.7, sheen=0.2)
        out.append(_rbox(name + '_scarf', (0, 0, 3.98), (1.4, 1.12, 0.32), scc, bevel=0.12))
        out.append(_rbox(name + '_scarftail', (0.35, -0.56, 3.45), (0.32, 0.1, 0.85), scc, bevel=0.05))
    if 'belt' in extras:
        out.append(_rbox(name + '_belt', (0, 0, 2.38), (2.02, 1.02, 0.13), _cmat((0.18, 0.12, 0.08), 'belt'), bevel=0.03))
        out.append(_rbox(name + '_buckle', (0, -0.52, 2.38), (0.28, 0.05, 0.18), _mat('rbx_gold', (1.0, 0.72, 0.2), rough=0.25), bevel=0.02))
    if 'skirt' in extras or 'dress' in extras:
        skc = _cmat(spec.get('skirt_color', shirt if 'dress' in extras else pants), 'skirt', rough=0.5, sheen=0.25)
        sk = bmesh.new(); _add_cyl(sk, (0, 0, 1.8), 1.18, 0.95, seg=32, bevel=0.06, scale=(1.0, 0.72, 1.0))
        _add_cyl(sk, (0, 0, 2.3), 1.03, 0.25, seg=32, bevel=0.04, scale=(1.0, 0.55, 1.0))
        me = bpy.data.meshes.new(name + '_skirt'); sk.to_mesh(me); sk.free(); out.append(_obj(name + '_skirt', me, skc, ang=40))
    for ob in out:
        ob['rbx_role'] = 'acc'; _parent(ob, arm, 'torso'); parts.append(ob)

    # face fx: tears, blush, sweat drop (hidden at scale 0 until an actor's face asks for them)
    M_tear = _mat('rbx_tear', (0.55, 0.8, 1.0), rough=0.05, emit=True)
    M_blush = _mat('rbx_blush', (1.0, 0.45, 0.5), rough=0.6)
    fy = HEAD_C.y - HEAD_R - 0.05
    ffx = []
    for sd, x in (('L', 0.21), ('R', -0.21)):
        bm = bmesh.new(); _add_ico(bm, (0, 0, 0), 0.055, scale=(0.8, 0.5, 1.3), sub=2)
        me = bpy.data.meshes.new(name + '_tear.' + sd); bm.to_mesh(me); bm.free()
        t = _obj(name + '_tear.' + sd, me, M_tear); t.location = (x, fy, HEAD_C.z - 0.02); ffx.append(t)
        bm = bmesh.new(); _add_ico(bm, (0, 0, 0), 0.11, scale=(1.3, 0.25, 0.7), sub=2)
        me = bpy.data.meshes.new(name + '_blush.' + sd); bm.to_mesh(me); bm.free()
        b = _obj(name + '_blush.' + sd, me, M_blush); b.location = (x * 1.75, fy + 0.03, HEAD_C.z - 0.17); ffx.append(b)
    bm = bmesh.new(); _add_ico(bm, (0, 0, 0), 0.08, scale=(0.7, 0.5, 1.2), sub=2)
    me = bpy.data.meshes.new(name + '_sweat'); bm.to_mesh(me); bm.free()
    sw = _obj(name + '_sweat', me, M_tear); sw.location = (0.6, fy + 0.25, HEAD_C.z + 0.3); ffx.append(sw)
    for ob in ffx:
        ob['rbx_role'] = 'facefx'; ob.scale = (0, 0, 0); _parent(ob, arm, 'head'); ob['rest'] = tuple(ob.location)

    h = spec.get('height', 1.0)
    arm.scale = (h, h, h)
    arm['rbx_height'] = h
    arm['rbx_face'] = fo.name
    arm.rotation_mode = 'XYZ'
    return arm


def body_parts(arm):
    return [c for c in arm.children if c.type == 'MESH']


# ---------------------------------------------------------------- animation helpers
def _key(dp_owner, path, frame, interp='LINEAR'):
    dp_owner.keyframe_insert(path, frame=frame)


def _set_interp(arm_or_key, interp='LINEAR'):
    pass


def place(arm, frame, loc, yaw_deg):
    arm.location = loc
    arm.rotation_euler = (0, 0, math.radians(yaw_deg))
    keys.key(arm, 'location', frame)
    keys.key(arm, 'rotation_euler', frame)


def _R(x=0, y=0, z=0):
    return Euler((math.radians(x), math.radians(y), math.radians(z)), 'XYZ').to_matrix()


def _arm_fk(side, fwd=0, out=0, elbow=0, spread=0, wrist=0):
    """side +1 = L (+X), -1 = R. fwd: raise forward, out: raise sideways, elbow: forearm bend forward,
    spread: forearm swing outward (+) / across body (-)."""
    s = 'L' if side > 0 else 'R'
    return {'upper_arm.' + s: _R(-fwd, -side * out, 0),
            'lower_arm.' + s: _R(-elbow, 0, side * spread),
            'hand.' + s: _R(-wrist, 0, 0)}


def _arm_ik(side, target, pole=(0, 0.3, -1)):
    """two-bone IK in rest armature space. target = wrist point."""
    s = 'L' if side > 0 else 'R'
    S = Vector((1.5 * side, 0, SHOULDER_Z))
    T = Vector(target)
    d = T - S
    D = min(d.length, L_UP + L_LO - 1e-3)
    dn = d.normalized()
    a = (L_UP ** 2 + D ** 2 - L_LO ** 2) / (2 * D)
    h = math.sqrt(max(0, L_UP ** 2 - a * a))
    p = Vector((pole[0] * side, pole[1], pole[2]))
    p = (p - p.dot(dn) * dn).normalized()
    E = S + dn * a + p * h
    T2 = S + dn * D
    u = (E - S).normalized()
    f = (T2 - E).normalized()
    nperp = f - f.dot(u) * u
    if nperp.length < 1e-4:
        nperp = Vector((0, -1, 0)) - Vector((0, -1, 0)).dot(u) * u
    n = nperp.normalized()
    Rm = Matrix((n.cross(u), -n, -u)).transposed()  # columns
    e = math.degrees(u.angle(f))
    return {'upper_arm.' + s: Rm, 'lower_arm.' + s: _R(-e, 0, 0), 'hand.' + s: _R()}


def _leg(side, fwd=0, knee=0, foot=0, out=0):
    s = 'L' if side > 0 else 'R'
    return {'upper_leg.' + s: _R(-fwd, -side * out, 0), 'lower_leg.' + s: _R(knee, 0, 0),
            'foot.' + s: _R(foot, 0, 0)}


def _idle(t, talk=False):
    br = math.sin(2 * math.pi * t / 3.2)
    sh = math.sin(2 * math.pi * t / 6.0)
    dx = 0.045 * sh
    beta = math.degrees(math.asin(dx / HIP_Z))
    P = {'torso': _R(0.8 * br, -1.2 * sh, 1.5 * math.sin(2 * math.pi * t / 7.3)),
         'head': _R(-1.0 * br + (2 * math.sin(2 * math.pi * t * 0.7) if talk else 0),
                    1.5 * sh, 3 * math.sin(2 * math.pi * t / 5.1) + (4 * math.sin(2 * math.pi * t * 0.31) if talk else 0))}
    P.update(_arm_fk(1, fwd=2, out=3 + 1.2 * br, elbow=6))
    P.update(_arm_fk(-1, fwd=2, out=3 + 1.2 * br, elbow=6))
    for s in (1, -1):
        P['upper_leg.' + ('L' if s > 0 else 'R')] = _R(0, beta, 0)
    root = Vector((dx, 0, 0.012 * br - 0.012))
    if talk:
        g1 = 0.5 + 0.5 * math.sin(2 * math.pi * 0.85 * t)
        g2 = 0.5 + 0.5 * math.sin(2 * math.pi * 0.6 * t + 1.3)
        P.update(_arm_fk(-1, fwd=14 + 10 * g1, out=6, elbow=30 + 35 * g1, spread=12 * g2))
        P.update(_arm_fk(1, fwd=6 + 6 * g2, out=5, elbow=12 + 30 * g2 * (1 - g1 * 0.5), spread=8 * g1))
    return P, root


def _walk(t, run=False):
    T = 0.6 if run else 1.0
    c = (t / T) % 1.0
    w = 2 * math.pi * c
    A = 38 if run else 21.8
    K = 95 if run else 45
    B = 50 if run else 24
    th = A * math.sin(w)
    P = {}
    for s, ph in ((1, 0), (-1, math.pi)):
        thl = A * math.sin(w + ph)
        sw = max(0.0, math.cos(w + ph))
        knee = K * sw ** 1.3 + (8 if run else 3)
        P.update(_leg(s, fwd=thl, knee=knee, foot=0.85 * (thl - knee)))
        aphase = -math.sin(w + ph)
        P.update(_arm_fk(s, fwd=B * aphase, out=4, elbow=(80 if run else 14) + (10 if run else 12) * max(0, aphase)))
    lean = 12 if run else 2
    P['torso'] = _R(lean + (2 if run else 1) * math.cos(2 * w), 0, (8 if run else 5) * math.sin(w))
    P['head'] = _R(-lean * 0.6, 0, -(6 if run else 4) * math.sin(w))
    dz = HIP_Z * math.cos(math.radians(th)) - HIP_Z
    if run:
        dz += 0.18 * abs(math.sin(w)) - 0.1
    return P, Vector((0, 0, dz))


def _static(anim, t):
    P, root = {}, Vector()
    osc = math.sin(2 * math.pi * t)
    if anim == 'point':
        P.update(_arm_fk(-1, fwd=88, out=6, elbow=0))
        P.update(_arm_fk(1, fwd=3, out=4, elbow=10))
        P['torso'] = _R(2, 0, -6); P['head'] = _R(0, 0, -4)
    elif anim == 'shrug':
        for s in (1, -1):
            P.update(_arm_fk(s, fwd=8, out=22, elbow=78, spread=40))
        P['head'] = _R(-4, 10, 0); P['torso'] = _R(-3, 0, 0)
    elif anim == 'shock':
        for s in (1, -1):
            P.update(_arm_fk(s, fwd=90, out=10, elbow=130, spread=30))  # hands up beside/behind head
        P['torso'] = _R(-9, 0, 0); P['head'] = _R(-8, 0, 0)
        root = Vector((0, 0.08, 0))
    elif anim == 'scared':
        for s in (1, -1):
            P.update(_arm_fk(s, fwd=80, out=-10, elbow=130, spread=-30))  # hands beside the head, behind face plane
        P['torso'] = _R(6, 0, 0); P['head'] = _R(6, 0, 0)
        tr = 0.6 * math.sin(2 * math.pi * 9 * t)
        P['torso'] = _R(6 + tr, 0, tr)
        root = Vector((0, 0, -0.04))
    elif anim == 'cheer':
        pump = 0.5 + 0.5 * math.sin(2 * math.pi * 1.6 * t)
        for s in (1, -1):
            P.update(_arm_fk(s, fwd=12, out=150 + 12 * pump, elbow=12 + 15 * (1 - pump)))
        P['torso'] = _R(-4, 0, 0); P['head'] = _R(-10, 0, 0)
        root = Vector((0, 0, 0.12 * pump))
    elif anim == 'eat':
        k = 0.5 - 0.5 * math.cos(2 * math.pi * 0.7 * t)
        P.update(_arm_fk(-1, fwd=70 + 50 * k, out=20 * k, elbow=50 + 10 * k, spread=-100 + 10 * k))
        P.update(_arm_fk(1, fwd=42, out=6, elbow=50, spread=-10))
        P['head'] = _R(8 - 6 * k, 0, -4 * k)
    elif anim == 'cross_arms':
        P.update(_arm_fk(1, fwd=70, out=0, elbow=60, spread=-90))
        P.update(_arm_fk(-1, fwd=80, out=0, elbow=72, spread=-90))
        P['torso'] = _R(-2, 0, 0); P['head'] = _R(-3, 4, 0)
    elif anim == 'think':
        P.update(_arm_fk(-1, fwd=120, out=20, elbow=60, spread=-90))
        P.update(_arm_fk(1, fwd=70, out=0, elbow=60, spread=-90))
        P['head'] = _R(-6, -6, -10 + 3 * math.sin(2 * math.pi * 0.3 * t))
    elif anim == 'sad':
        for s in (1, -1):
            P.update(_arm_fk(s, fwd=6, out=1, elbow=6))
        P['torso'] = _R(13, 0, 0); P['head'] = _R(22, 0, 0)
        root = Vector((0, 0, -0.04))
    elif anim == 'angry':
        sh = math.sin(2 * math.pi * 6 * t) * 1.2
        for s in (1, -1):
            P.update(_arm_fk(s, fwd=-6, out=14 + sh, elbow=40, spread=-8))
        P['torso'] = _R(9, 0, sh); P['head'] = _R(6, 0, 0)
    elif anim == 'wave':
        P.update(_arm_fk(-1, fwd=10, out=145 + 15 * math.sin(2 * math.pi * 1.8 * t), elbow=18))
        P.update(_arm_fk(1, fwd=2, out=4, elbow=8))
        P['torso'] = _R(0, -4, 0); P['head'] = _R(-3, 5, 0)
    elif anim == 'sit':
        for s in (1, -1):
            P.update(_leg(s, fwd=90, knee=90, out=2))
            P.update(_arm_fk(s, fwd=28, out=4, elbow=38))
        P['torso'] = _R(-3, 0, 0)
        root = Vector((0, 0, 1.6 + 0.485 - HIP_Z))
    elif anim == 'hold':        # right hand out in front, holding something
        P.update(_arm_fk(-1, fwd=48, out=8, elbow=55, spread=-15)); P.update(_arm_fk(1, fwd=3, out=4, elbow=10))
        P['head'] = _R(8, 0, 4)
    elif anim == 'carry':       # both hands in front at chest height
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=55, out=2, elbow=60, spread=-28))
        P['torso'] = _R(-3, 0, 0); P['head'] = _R(6, 0, 0)
    elif anim == 'give':        # right arm stretched out, offering
        P.update(_arm_fk(-1, fwd=78, out=6, elbow=8)); P.update(_arm_fk(1, fwd=4, out=4, elbow=10))
        P['torso'] = _R(6, 0, -5); P['head'] = _R(2, 0, -4)
    elif anim == 'throw':       # one shot: wind up 0.25 s, swing through, follow
        k = min(1.0, max(0.0, (t - 0.22) / 0.2)); wind = min(1.0, t / 0.22)
        f = -45 * wind * (1 - k) + 115 * k - 25 * max(0.0, min(1.0, (t - 0.6) / 0.4))
        P.update(_arm_fk(-1, fwd=f, out=12, elbow=70 * (1 - k) + 10)); P.update(_arm_fk(1, fwd=20, out=8, elbow=20))
        P['torso'] = _R(4 + 10 * k, 0, 25 * (1 - k) * wind - 15 * k)
    elif anim == 'hug':
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=80, out=12, elbow=68, spread=-62))
        P['torso'] = _R(7, 0, 0); P['head'] = _R(4, 0, 12)
    elif anim == 'hold_hand':   # right arm down and out to the side, toward a partner
        P.update(_arm_fk(-1, fwd=12, out=30, elbow=12)); P.update(_arm_fk(1, fwd=3, out=4, elbow=10))
        P['head'] = _R(0, 0, -12)
    elif anim == 'high_five':
        P.update(_arm_fk(-1, fwd=30, out=140, elbow=10)); P.update(_arm_fk(1, fwd=4, out=4, elbow=12))
        P['torso'] = _R(-4, 0, -8); P['head'] = _R(-6, 0, -6)
    elif anim == 'cry':         # hands to face, shoulders shaking
        sob = math.sin(2 * math.pi * 2.4 * t)
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=112 + 3 * sob, out=12, elbow=95, spread=-58))
        P['torso'] = _R(14 + 2 * sob, 0, 0); P['head'] = _R(18 + 2 * sob, 0, 0)
        root = Vector((0, 0, -0.05 + 0.015 * sob))
    elif anim == 'kneel':       # left knee up, right knee on the floor
        P.update(_leg(1, fwd=88, knee=88, foot=-2)); P.update(_leg(-1, fwd=-4, knee=92, foot=-60))
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=20, out=6, elbow=30))
        P['torso'] = _R(6, 0, 0); P['head'] = _R(8, 0, 0)
        root = Vector((0, 0.1, -0.72))
    elif anim == 'look_back':   # glance over the right shoulder
        P['torso'] = _R(0, 0, -30); P['head'] = _R(-2, 0, -55)
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=4, out=5, elbow=12))
    elif anim == 'nod':         # one shot
        a = 14 * math.exp(-2.2 * t) * max(0.0, math.sin(2 * math.pi * 2.2 * t))
        P['head'] = _R(a, 0, 0)
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=2, out=3, elbow=6))
    elif anim == 'headshake':   # one shot
        P['head'] = _R(4, 0, 22 * math.exp(-1.8 * t) * math.sin(2 * math.pi * 2.6 * t))
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=2, out=3, elbow=6))
    elif anim == 'jump_joy':    # one shot: crouch, jump with arms up, land
        c = t % 0.9; up = max(0.0, math.sin(math.pi * min(1.0, max(0.0, (c - 0.18) / 0.5))))
        crouch = max(0.0, math.sin(math.pi * min(1.0, c / 0.18))) * 0.15
        for sd in (1, -1):
            P.update(_arm_fk(sd, fwd=14, out=60 + 100 * up, elbow=20)); P.update(_leg(sd, fwd=20 * crouch * 6, knee=40 * crouch * 6))
        P['head'] = _R(-10 * up, 0, 0); root = Vector((0, 0, 0.9 * up - crouch))
    elif anim == 'fall':        # one shot: tip backwards and sit down hard
        k = min(1.0, t / 0.45); k = k * k
        for sd in (1, -1):
            P.update(_arm_fk(sd, fwd=40 + 60 * k, out=30, elbow=20)); P.update(_leg(sd, fwd=90 * k, knee=40 * k))
        P['torso'] = _R(-25 * k, 0, 0); P['head'] = _R(-10 * k, 0, 0)
        root = Vector((0, 0.5 * k, -1.2 * k))
    elif anim == 'clap':
        k = 0.5 + 0.5 * math.sin(2 * math.pi * 2.3 * t)
        for sd in (1, -1): P.update(_arm_ik(sd, (sd * (0.32 + 0.45 * k), -1.25, 3.35), pole=(0.6, 0.3, -1)))
        P['head'] = _R(-4, 0, 0); root = Vector((0, 0, 0.02 * k))
    elif anim == 'thumbs_up':   # fist forward at chest height
        P.update(_arm_ik(-1, (-0.95, -1.25, 3.45), pole=(0.3, 0.3, -1))); P.update(_arm_fk(1, fwd=3, out=4, elbow=10))
        P['head'] = _R(-3, 6, -4); P['torso'] = _R(-2, 0, -4)
    elif anim == 'salute':      # right fingertips at the brow
        P.update(_arm_ik(-1, (-0.55, -0.62, 4.95), pole=(1, 0.2, -0.6))); P.update(_arm_fk(1, fwd=0, out=3, elbow=4))
        P['torso'] = _R(-4, 0, 0); P['head'] = _R(-3, 0, 0)
    elif anim == 'arms_open':
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=30, out=58, elbow=14))
        P['torso'] = _R(-5, 0, 0); P['head'] = _R(-6, 0, 0)
    elif anim == 'hands_hips':  # fists on the hips, elbows out
        for sd in (1, -1): P.update(_arm_ik(sd, (1.25 * sd, 0.05, 2.15), pole=(1, 0.4, 0)))
        P['torso'] = _R(-4, 0, 0); P['head'] = _R(-5, 0, 3)
    elif anim == 'bow':
        k = min(1.0, t / 0.5); k = k * k * (3 - 2 * k)
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=8 + 10 * k, out=2, elbow=8))
        P['torso'] = _R(42 * k, 0, 0); P['head'] = _R(10 * k, 0, 0)
    elif anim == 'peek':
        P['torso'] = _R(5, 22, 0); P['head'] = _R(0, 14, 0)
        P.update(_arm_fk(-1, fwd=60, out=10, elbow=40)); P.update(_arm_fk(1, fwd=30, out=6, elbow=50, spread=-20))
        root = Vector((0.25, 0, -0.05))
    elif anim == 'crouch':      # duck down, arms over the head
        for sd in (1, -1):
            P.update(_leg(sd, fwd=100, knee=125, foot=25, out=6)); P.update(_arm_fk(sd, fwd=112, out=22, elbow=118, spread=-42))
        P['torso'] = _R(25, 0, 0); P['head'] = _R(22, 0, 0); root = Vector((0, 0.1, -0.72))
    elif anim == 'reach_up':
        P.update(_arm_fk(-1, fwd=165, out=12, elbow=4)); P.update(_arm_fk(1, fwd=10, out=8, elbow=12))
        P['torso'] = _R(-6, 0, 0); P['head'] = _R(-22, 0, 0); root = Vector((0, 0, 0.12 + 0.03 * osc))
    elif anim == 'push':
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=86, out=4, elbow=10))
        P.update(_leg(1, fwd=28, knee=18, foot=-10)); P.update(_leg(-1, fwd=-24, knee=6, foot=18))
        P['torso'] = _R(20 + 2 * osc, 0, 0); P['head'] = _R(-10, 0, 0); root = Vector((0, -0.1, -0.08))
    elif anim == 'pull':
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=72, out=4, elbow=38))
        P.update(_leg(1, fwd=24, knee=8)); P.update(_leg(-1, fwd=-8, knee=20, foot=10))
        P['torso'] = _R(-16 - 2 * osc, 0, 0); P['head'] = _R(8, 0, 0); root = Vector((0, 0.15, -0.06))
    elif anim == 'pray':        # palms together at the chest (please / hope)
        for sd in (1, -1): P.update(_arm_ik(sd, (sd * 0.3, -1.05, 3.35), pole=(0.6, 0.3, -1)))
        P['head'] = _R(10, 0, 0); P['torso'] = _R(5, 0, 0)
    elif anim == 'yawn':        # one shot: stretch up, then settle
        k = math.sin(math.pi * min(1.0, t / 1.8))
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=20 + 140 * k, out=30, elbow=40 * k))
        P['torso'] = _R(-8 * k, 0, 0); P['head'] = _R(-22 * k, 0, 0)
    elif anim == 'scratch_head':
        P.update(_arm_ik(-1, (-0.65, 0.1, 5.25 + 0.05 * math.sin(2 * math.pi * 3 * t)), pole=(1, 0.3, 0)))
        P.update(_arm_fk(1, fwd=3, out=4, elbow=10)); P['head'] = _R(4, -10, 8)
    elif anim == 'phone':       # looking down at a phone in the right hand (hold='phone')
        P.update(_arm_ik(-1, (-0.55, -1.2, 3.55), pole=(0.4, 0.3, -1))); P.update(_arm_fk(1, fwd=4, out=4, elbow=12))
        P['head'] = _R(20, 0, -4); P['torso'] = _R(4, 0, 0)
    elif anim == 'read':        # a book held in both hands (hold='book')
        for sd in (1, -1): P.update(_arm_ik(sd, (sd * 0.55, -1.2, 3.25), pole=(0.6, 0.3, -1)))
        P['head'] = _R(22, 0, 0); P['torso'] = _R(4, 0, 0)
    elif anim == 'wipe_tears':
        P.update(_arm_ik(-1, (-0.45, -0.85, 4.6 + 0.06 * math.sin(2 * math.pi * 1.6 * t)), pole=(0.8, 0.2, -1)))
        P.update(_arm_fk(1, fwd=6, out=4, elbow=12)); P['head'] = _R(14, 0, -6); P['torso'] = _R(8, 0, 0)
    elif anim == 'flinch':      # one shot: jerk back, arms up to guard
        k = min(1.0, t / 0.12) * math.exp(-max(0.0, t - 0.12) * 1.2)
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=75 * k, out=8, elbow=110 * k, spread=-40 * k))
        P['torso'] = _R(-12 * k, 0, 6 * k); P['head'] = _R(-6 * k, 0, 12 * k); root = Vector((0, 0.25 * k, -0.05 * k))
    elif anim == 'slump':       # one shot: shoulders drop into sadness
        k = min(1.0, t / 0.7); k = k * k * (3 - 2 * k)
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=4, out=1, elbow=4))
        P['torso'] = _R(20 * k, 0, 0); P['head'] = _R(26 * k, 0, 0); root = Vector((0, 0, -0.08 * k))
    elif anim == 'surrender':
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=12, out=88, elbow=88))
        P['torso'] = _R(-6, 0, 0); P['head'] = _R(-4, 0, 0)
    elif anim == 'head_tilt':   # one shot
        k = min(1.0, t / 0.3); P['head'] = _R(0, 16 * k, 4 * k)
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=3, out=4, elbow=8))
    elif anim == 'what':        # palms up: "what?"
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=28, out=28, elbow=82, spread=38))
        P['torso'] = _R(-4, 0, 0); P['head'] = _R(-4, 12, 0)
    elif anim == 'dance':
        b = math.sin(2 * math.pi * 2.0 * t); c = math.cos(2 * math.pi * 2.0 * t)
        P.update(_arm_fk(1, fwd=45 + 35 * b, out=30, elbow=75)); P.update(_arm_fk(-1, fwd=45 - 35 * b, out=30, elbow=75))
        P.update(_leg(1, fwd=8 * max(0, b), knee=20 * max(0, b))); P.update(_leg(-1, fwd=8 * max(0, -b), knee=20 * max(0, -b)))
        P['torso'] = _R(0, 6 * b, 14 * c); P['head'] = _R(-4, -8 * b, -10 * c); root = Vector((0.15 * b, 0, 0.06 * abs(c) - 0.06))
    elif anim == 'sit_floor':
        for sd in (1, -1): P.update(_leg(sd, fwd=88, knee=4, foot=-10, out=4)); P.update(_arm_fk(sd, fwd=-28, out=16, elbow=4))
        P['torso'] = _R(-10, 0, 0); P['head'] = _R(4, 0, 0); root = Vector((0, 0.15, -1.35))
    elif anim == 'hug_knees':   # sitting on the floor, arms around the knees
        for sd in (1, -1): P.update(_leg(sd, fwd=125, knee=150, foot=30, out=4)); P.update(_arm_fk(sd, fwd=72, out=2, elbow=55, spread=-55))
        P['torso'] = _R(24, 0, 0); P['head'] = _R(20, 0, 0); root = Vector((0, 0.3, -1.3))
    elif anim == 'stomp':       # one shot
        k = math.sin(math.pi * min(1.0, t / 0.35))
        P.update(_leg(-1, fwd=45 * k, knee=70 * k)); P.update(_leg(1, fwd=0, knee=0))
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=-10, out=16, elbow=55))
        P['torso'] = _R(10, 0, 0); P['head'] = _R(8, 0, 0); root = Vector((0, 0, 0.1 * k))
    elif anim == 'shiver':      # hugging yourself in the cold
        tr = 1.2 * math.sin(2 * math.pi * 11 * t)
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=74 + tr, out=0, elbow=102, spread=-96))
        P['torso'] = _R(8, 0, tr); P['head'] = _R(10 + tr, 0, 0); root = Vector((0.01 * tr, 0, -0.04))
    elif anim == 'point_up':
        P.update(_arm_fk(-1, fwd=170, out=12, elbow=0)); P.update(_arm_fk(1, fwd=4, out=4, elbow=10))
        P['head'] = _R(-26, 0, 0); P['torso'] = _R(-4, 0, 0)
    elif anim == 'hands_on_head':  # "oh no"
        for sd in (1, -1): P.update(_arm_ik(sd, (sd * 0.55, -0.05, 5.4), pole=(1, 0.3, 0)))
        P['torso'] = _R(-3, 0, 0); P['head'] = _R(4, 0, 0)
    elif anim == 'cover_mouth':  # gasp, hand over the mouth
        P.update(_arm_ik(-1, (-0.2, -0.95, 4.35), pole=(0.8, 0.2, -1))); P.update(_arm_ik(1, (0.5, -1.0, 3.4), pole=(0.6, 0.3, -1)))
        P['torso'] = _R(-6, 0, 0); P['head'] = _R(-4, 0, 0); root = Vector((0, 0.06, 0))
    elif anim == 'fist_pump':   # one shot: "yes!"
        k = min(1.0, t / 0.18); pull = min(1.0, max(0.0, (t - 0.18) / 0.2))
        P.update(_arm_fk(-1, fwd=40 + 60 * k - 40 * pull, out=60 * k - 40 * pull, elbow=40 + 80 * pull))
        P.update(_arm_fk(1, fwd=4, out=6, elbow=14)); P['torso'] = _R(4 * pull, 0, -6); P['head'] = _R(-8 * k, 0, 0)
    elif anim == 'kick':        # one shot
        k = math.sin(math.pi * min(1.0, t / 0.5))
        P.update(_leg(-1, fwd=85 * k, knee=30 * (1 - k))); P.update(_leg(1, fwd=-6 * k, knee=8 * k))
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=10 * k, out=30 + 20 * k, elbow=30))
        P['torso'] = _R(-14 * k, 0, 0)
    elif anim == 'wave_both':
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=10, out=145 + 15 * math.sin(2 * math.pi * 1.8 * t + (0 if sd > 0 else math.pi)), elbow=18))
        P['head'] = _R(-6, 0, 0); root = Vector((0, 0, 0.04 * abs(osc)))
    elif anim == 'facepalm':
        P.update(_arm_fk(-1, fwd=120, out=20, elbow=50, spread=-70))
        P.update(_arm_fk(1, fwd=4, out=3, elbow=10))
        P['torso'] = _R(8, 0, -6); P['head'] = _R(14, 8, -10)
    else:
        raise ValueError(anim)
    return P, root


def _pose_dict(anim, phase):
    if anim in ('idle', 'talk'):
        return _idle(phase, anim == 'talk')
    if anim in ('walk', 'run'):
        return _walk(phase, anim == 'run')
    if anim == 'sneak':         # slow tiptoe, crouched, hands up in front
        P, root = _walk(phase * 0.8)
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=55, out=8, elbow=85, spread=-25))
        P['torso'] = _R(16, 0, 0) @ P['torso']; P['head'] = _R(-6, 0, 0)
        return P, root + Vector((0, 0, -0.15))
    if anim == 'flee':          # run with the arms flailing up
        P, root = _walk(phase, True); w = math.sin(2 * math.pi * phase * 3)
        for sd in (1, -1): P.update(_arm_fk(sd, fwd=30, out=120 + 25 * w * sd, elbow=30))
        P['head'] = _R(-10, 0, 0)
        return P, root
    P, root = _static(anim, phase)
    # breathing on top of static poses
    br = math.sin(2 * math.pi * phase / 3.2)
    if 'head' in P:
        P['head'] = _R(-0.8 * br) @ P['head']
    return P, root


def pose(arm, frame, anim, phase=0.0, amount=1.0):
    P, root = _pose_dict(anim, phase)
    I = Quaternion()
    for bn in BONE_NAMES:
        pb = arm.pose.bones[bn]
        bone = arm.data.bones[bn]
        r3 = bone.matrix_local.to_3x3()
        if bn == 'root':
            pb.location = r3.inverted() @ (root * amount)
            pb.rotation_quaternion = I
            keys.key(pb, 'location', frame)
        else:
            R = P.get(bn, Matrix.Identity(3))
            q = (r3.inverted() @ R @ r3).to_quaternion()
            if amount != 1.0:
                q = I.slerp(q, amount)
            if q.w < 0:
                q.negate()
            pb.rotation_quaternion = q
        keys.key(pb, 'rotation_quaternion', frame)


def face(arm, frame, expr, viseme=None, blink=0.0, look=(0, 0), mix_from=None, mix=1.0):
    fo = bpy.data.objects[arm['rbx_face']]
    kb = fo.data.shape_keys.key_blocks
    w = {e: 0.0 for e in EXPRS}
    w[expr] += mix
    if mix_from is not None:
        w[mix_from] += 1.0 - mix
    else:
        w['neutral'] += 1.0 - mix
    blink = max(0.0, min(1.0, blink))
    vs = 0.8 if viseme else 0.0
    for e in EXPRS:
        if e == 'neutral':
            continue
        ew = w[e] * (1 - blink) + (blink if e == 'blink' else 0.0)
        kb['eyes_' + e].value = ew
        kb['brows_' + e].value = w[e]
        kb['mouth_' + e].value = w[e] * (1 - vs)
    for v in VISEMES:
        kb['vis_' + v].value = vs if v == viseme else 0.0
    kb['look_x'].value = max(-1, min(1, look[0]))
    kb['look_y'].value = max(-1, min(1, look[1]))
    for k in kb[1:]:
        keys.key(k, 'value', frame)


def face_fx(arm, frame, t, tears=False, blush=False, sweat=False):  # noqa
    """Key the face fx: tears run down from the eyes, blush shows on the cheeks, a sweat drop slides at the temple."""
    for ob in arm.children:
        if ob.get('rbx_role') != 'facefx': continue
        rest = Vector(ob['rest']); kind = ob.name.split('_')[-1].split('.')[0]
        on = {'tear': tears, 'blush': blush, 'sweat': sweat}.get(kind, False)
        if kind == 'tear' and on:   # bone-local Y is world up for the head bone
            ph = (t * 0.9 + (0.45 if ob.name.endswith('R') else 0.0)) % 1.0
            ob.location = rest + Vector((0, -0.02 * ph, -0.5 * ph)); sc_ = 1.0 - 0.3 * ph
        elif kind == 'sweat' and on:
            ph = (t * 0.5) % 1.0; ob.location = rest + Vector((0, 0, -0.3 * ph)); sc_ = 1.0
        else:
            ob.location = rest; sc_ = 1.0 if on else 0.0
        ob.scale = (sc_, sc_, sc_)
        keys.key(ob, 'location', frame); keys.key(ob, 'scale', frame)


def set_linear(*ids):
    """optional: make all fcurves LINEAR on given ids (armatures / shape key datablocks)."""
    for idb in ids:
        ad = getattr(idb, 'animation_data', None)
        if not ad or not ad.action:
            continue
        for fc in _fcurves(ad.action):
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'


def _fcurves(action):
    try:
        return list(action.fcurves)
    except Exception:
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out += list(cb.fcurves)
        return out


try:  # new keys default to linear
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
except Exception:
    pass
