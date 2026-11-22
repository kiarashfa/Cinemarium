# House M.D.: assemble the Department of Diagnostic Medicine (the conference room, House's office, the corridor's
# glass) and its people (House, Foreman, Cameron, Chase, Cuddy); then preview, bake and export.
import math, os
import bpy
from mathutils import Vector, Matrix
import cine, people, stages
from stages import camera
import rooms.house_md as R

ROOM = 'house-md'
OUT = os.path.join(cine.OUT, ROOM)
WEB = os.path.join(cine.ROOT, 'public', 'rooms', ROOM)
PEOPLE_TEX = os.path.join(cine.OUT, 'people')
ARGS = {}
SEATED = []
MATS = {}
RIG = {'lights': []}
S = R.SCALE


def P(x, y, z=0.0):
    return Vector((x, y, z)) * S


def build(args):
    ARGS.clear(); ARGS.update(args)
    sc = cine.reset(int(args.get('samples', 256)))
    M = R.mats(); MATS.update(M)
    static, phantom, crowd = cine.coll('static'), cine.coll('phantom'), cine.coll('people')
    seated = [] if args.get('nocast') else cast(crowd, args)
    SEATED[:] = seated
    R.shell(M, static, phantom)
    R.windows(M, static)
    R.conference(M, static)
    R.office(M, static)
    RIG['lights'] = R.lights()
    objs = [o for o in static.objects if o.type == 'MESH']; phantoms = [o for o in phantom.objects if o.type == 'MESH']
    R.tidy(objs)
    bpy.context.view_layer.update()
    cine.bake_ready(objs + phantoms)
    for o in objs + phantoms:
        if not o.data.uv_layers: cine.world_uv(o, 1.0)
        elif 'UVMap' not in o.data.uv_layers: o.data.uv_layers[0].name = 'UVMap'
    R.shrink(objs + phantoms, RIG['lights'])
    cine.bake_ready(objs + phantoms)
    R.section(objs, M)
    objs = _merge(objs)
    for o in phantoms: cine.phantom(o)
    cine.check_module(objs)
    cams = {'case': camera('cam_case', (1.0, -17.5, 7.6), (0.0, 0.4, 0.6), 30),
            'close': camera('cam_close', (0.4, -7.4, 2.9), (0.2, 0.5, 0.7), 40),
            'master': camera('cam_master', (0.6, -3.4, 1.15), (-1.6, 0.6, 0.55), 62),     # the conference room from the front right
            'board': camera('cam_board', (0.4, -1.6, 1.05), (-3.2, -0.2, 0.75), 52),      # the team's view of the board
            'corner': camera('cam_corner', (-0.6, -1.0, 1.1), (1.4, 2.8, 0.7), 56),       # the computer corner and the shelving
            'office': camera('cam_office', (1.9, -3.4, 1.15), (3.4, 1.2, 0.5), 60),
            'back': camera('cam_back', (0.0, 2.4, 1.1), (-2.6, -2.0, 0.55), 64),
            'kitchen': camera('cam_kitchen', (-2.2, 0.6, 1.2), (-4.9, 3.0, 0.9), 58),
            'kia2': camera('cam_kia2', (-2.6, -2.2, 1.45), (1.2, 1.6, 0.75), 56),
            'corner2': camera('cam_corner2', (-1.6, -0.6, 1.5), (1.4, 3.6, 0.7), 58),
            'top_corner': camera('cam_top_corner', (0.0, 2.2, 9.0), (0.0, 2.3, 0.0), 40),
            'team': camera('cam_team', (-1.2, -3.3, 1.15), (-1.6, 0.2, 0.75), 60),
            'c_board': camera('cam_c_board', (-1.3, -0.7, 1.15), (-2.55, 0.75, 0.95), 42),
            'c_team': camera('cam_c_team', (-1.6, -2.4, 1.05), (-0.1, -0.95, 0.62), 44),
            'c_office': camera('cam_c_office', (3.6, -2.65, 1.2), (2.2, -0.85, 0.95), 46),
            'library': camera('cam_library', (-1.0, -2.6, 1.15), (-4.8, -0.9, 0.75), 60),
            'front_left': camera('cam_front_left', (-2.6, -2.6, 1.0), (-4.6, -3.0, 0.6), 64),
            'kia_frame': camera('cam_kia_frame', (-0.3, -3.6, 1.05), (-1.6, 2.0, 0.85), 50),
            'top': camera('cam_top', (0.0, 0.0, 14.0), (0.0, 0.1, 0.0), 38),
            'right': camera('cam_right', (12.0, -6.0, 6.0), (0.5, 0.2, 0.8), 34)}
    return sc, M, objs, list(phantom.objects), seated, cams


KEEP = ('left_wall', 'back_wall', 'back_board', 'back_outside', 'part_wall', 'part_head', 'kerb', 'floor', 'subfloor', 'board_face')


def _merge(objs):
    """Join the many small pieces, one object per atlas and material: fewer meshes to draw."""
    groups = {}
    for o in objs:
        if o.get('role') or len(o.material_slots) != 1 or o.name.startswith(KEEP): continue
        groups.setdefault((o.get('lm', ''), o.material_slots[0].material.name), []).append(o)
    out = [o for o in objs if not any(o in g for g in groups.values())]
    for (lm, mat), g in groups.items():
        if len(g) == 1: out += g; continue
        bpy.ops.object.select_all(action='DESELECT')
        for o in g: o.select_set(True)
        bpy.context.view_layer.objects.active = g[0]
        bpy.ops.object.join()
        j = bpy.context.view_layer.objects.active; j.name = f'{lm}_{mat}' if lm else mat
        if lm: j['lm'] = lm
        out.append(j)
    cine.log(f'merged {len(objs)} meshes into {len(out)}')
    return out


def preview(sc, cams, which, samples, path, size=(1440, 900)):
    """A Cycles render from one camera; pose=who:act:frame poses one person first; seq=who:act:s1;s2;... renders the
    act at those seconds with everyone it cues posed alongside."""
    if ARGS.get('seq'):
        who, act, ts = str(ARGS['seq']).split(':')
        for t in ts.split(';'):
            for c, arm, mesh in SEATED:
                if act in c['acts'] and (c['who'] == who or act == 'scene'):
                    people.pose_at(arm, c['acts'][act], int(c['acts'][act].frame_range[0]) + int(float(t) * people.FPS))
            stages.render(sc, cams[which], samples, path.replace('.png', f'_{act}_{float(t):05.1f}.png'), (960, 600), float(ARGS.get('exposure', 0.0)))
        return
    for spec in filter(None, str(ARGS.get('pose', '')).split(',')):
        who, act, f = spec.split(':')
        for c, arm, mesh in SEATED:
            if c['who'] == who and act in c['acts']: people.pose_at(arm, c['acts'][act], int(c['acts'][act].frame_range[0]) + int(f))
    stages.render(sc, cams[which], samples, path, size, float(ARGS.get('exposure', 0.0)))


# ---------------------------------------------------------------- the cast
# The loop (one clock, TL, true seconds): House at the whiteboard writes the case's symptoms (left hand; the cane in his
# right), limps out to the table's front left and faces the team; Foreman, Cameron and Chase pitch their ideas in turn
# from their chairs, House answers; he limps back to the board and circles a symptom; Cuddy, waiting in his office,
# taps on the glass and beckons; he limps along the front of the table, through the door, to her; she lectures him,
# he answers, she has the last word; he limps back the same way to the board and writes the next line. Between his
# exits the team talks among itself. Positions in true metres (P() brings them into the module). Costumes:
# people_textures.house_md.
from rooms.twin_peaks_build import Seq, _at, _clips, _idle, _look, _hand_to, _smooth, _win, _live, _P, SPINE, FINGERS, ALL


def _tex(who, prefix, *names):
    return {f'{prefix}_{n}.tga': f'{who}/{prefix}_{n}.png' for n in names}


HEAD = {w: os.path.join(cine.OUT, 'people', w, f'{w}_head.glb') for w in ('house', 'foreman', 'cuddy')}
HEAD_FIT = {                                      # who -> swap_head settings (eyes measured on each head by raycast)
    'house': dict(front='-y', eyes=((-0.11, -0.286, 0.035), (0.135, -0.286, 0.035)), cut=0.0, fan_cut=-0.12, keep_r=(0.3, 0.3)),
    'foreman': dict(front='-y', eyes=((-0.112, -0.306, 0.06), (0.1475, -0.302, 0.045)), cut=0.0, fan_cut=-0.12, keep_r=(0.3, 0.3)),
    'cuddy': dict(front='-y', eyes=((-0.09, -0.272, 0.1), (0.095, -0.272, 0.113)), cut=0.02, fan_cut=0.02),
}
CAST = [
    dict(who='house', avatar='Business_Male_01', shape=('lean', 0.6), height=1.88, tex=_tex('house', 'm005', 'body_color', 'body_normal')),
    dict(who='foreman', avatar='Male_Adult_12', shape=None, height=1.80, tex=_tex('foreman', 'm007', 'body_color', 'body_normal')),
    dict(who='chase', avatar='Male_Adult_08', shape=('lean', 0.7), height=1.80, tex=_tex('chase', 'm014', 'body_color', 'body_normal', 'head_color', 'opacity_color')),
    dict(who='cameron', avatar='Medical_Female_02', shape=None, height=1.67, tex=_tex('cameron', 'f153', 'body_color', 'head_color', 'opacity_color')),
    dict(who='cuddy', avatar='Business_Female_03', shape=None, height=1.70, tex=_tex('cuddy', 'f016', 'body_color', 'body_normal')),
]
for c in CAST:
    if c['who'] in HEAD_FIT and os.path.exists(HEAD[c['who']]): c['head'] = dict(glb=HEAD[c['who']], **HEAD_FIT[c['who']])
K = {c['who']: S * c['height'] / 1.78 for c in CAST}
SITTERS = ('foreman', 'cameron', 'chase')
FEMALE = ('cameron', 'cuddy')


def _seat(name):
    (x, y), f = R.CHAIRS[name]; return (x - f[0] * 0.06, y - f[1] * 0.06), f


def _n(v): v = Vector(v); return tuple(v.normalized())


# the places (true metres) and facings
_bc, _bf = R.BOARD
_ba = math.atan2(_bf.y, _bf.x) + math.pi / 2; _bx = Vector((math.cos(_ba), math.sin(_ba)))   # the board's across (its local x)
_hb = _bc + _bf * 0.42 - _bx * 0.42
HB = (tuple(_hb), _n(-(_bf * 0.42 - _bx * 0.42)))    # House at the board's near end (the visitor sees him), facing its middle, his right hand on it
HF = ((-2.4, -2.95), _n((0.86, 0.52)))           # House before the table's front, facing the team at its right end
HO = ((2.9, -1.85), _n((0.95, 0.3)))             # House in his office, facing Cuddy
CU = ((3.2, -0.55), _n((-0.75, -0.66)))          # Cuddy waiting by the glass, watching the room
CK = ((2.66, -0.5), (-1.0, 0.0))                 # Cuddy at the glass, knocking
CM = ((3.62, -1.6), _n((-0.95, -0.3)))           # Cuddy meeting him inside the door
HOME = {'house': HB, 'foreman': _seat('b2'), 'cameron': _seat('f2'), 'chase': _seat('r'), 'cuddy': CU}
BASES = {'house': 'm_idle_neutral_02', 'foreman': 'm_sit_chair_breathe_01', 'cameron': 'f_sit_chair_breathe_01', 'chase': 'm_sit_chair_breathe_01',
         'cuddy': 'f_idle_waiting_01'}
WORK = {w: ('wait', 6, 12) for w in HOME}
FIRST = {'house': 'scene'}
CUE = {'house': {'scene': {w: 'scene' for w in HOME if w != 'house'}}}
TL = dict(start=0.8, write1=(0.8, 9.0), to_front=(9.0, 13.5), f_talk=(13.5, 22.0), h_rep1=(22.0, 26.0), c_talk=(26.0, 33.0), ch_talk=(33.0, 39.0),
          h_rep2=(39.0, 43.0), to_board=(43.0, 47.5), circle=(47.5, 53.0), look=(53.0, 55.0), to_office=(55.0, 69.0), cu_talk1=(69.0, 79.0),
          h_talk=(79.0, 85.0), cu_talk2=(85.0, 91.0), to_back=(91.0, 105.0), write2=(105.0, 112.4), end=114.0,
          cu_to_glass=(48.6, 51.0), knock=(51.2, 53.2), beckon=(53.2, 55.0), cu_meet=(57.0, 63.0), cu_home=(96.0, 102.0), team_chat=(71.0, 86.0))
ROUTE_F = [HB[0], (-4.2, -0.9), (-3.85, -2.65), HF[0]]
ROUTE_B = list(reversed(ROUTE_F))
ROUTE_O = [HB[0], (-4.2, -0.9), (-3.85, -2.7), (-1.6, -3.1), (0.5, -2.95), (1.7, -2.15), (2.35, -1.95), HO[0]]
ROUTE_BACK = list(reversed(ROUTE_O))
ROUTE_CK = [CU[0], (2.95, -0.52), CK[0]]
ROUTE_CM = [CK[0], (2.95, -0.9), (3.45, -1.4), CM[0]]
ROUTE_CH = [CM[0], (3.45, -1.15), (3.3, -0.75), CU[0]]
# the board's writing: lines 0..4 from the top (true metres on the board: across, up from its centre)
LINES = [0.32, 0.18, 0.04, -0.1, -0.24]
REC = {}


def _all(arm, fingers=False):
    return (next(b.name for b in arm.data.bones if b.parent is None),) + ALL + (FINGERS if fingers else ())


def _record(who, arm, f):
    REC.setdefault(who, {})[f] = {'head': _P(arm, 'Bip01 Head'), 'hand': _P(arm, 'Bip01 R Hand')}


def _rec(who, f, key='head'):
    r = REC.get(who, {})
    if not r: (x, y), _ = HOME[who]; return P(x, y, 1.15 if who in SITTERS else 1.65)
    return (r.get(f) or r[min(r, key=lambda g: abs(g - f))])[key]


def _long(arm, who, clip, key, inplace=False):
    n = int(round(TL['end'] * people.FPS)) + 90
    return people.retarget(arm, clip, cycles=80, limit=n, inplace=inplace, action_name=f'{who}_src_{key}')


def make_person(c, col):
    """One of them, standing at the origin facing -y: the avatar, its build, its head, its height (true size; `_place`
    shrinks them with the room)."""
    tex = {k: os.path.join(PEOPLE_TEX, v) for k, v in c.get('tex', {}).items() if os.path.exists(os.path.join(PEOPLE_TEX, v))}
    arm, mesh = people.load_avatar(c['avatar'], textures=tex, collection=col)
    arm.animation_data_clear()
    mesh['person'] = c['who']; arm['person'] = c['who']
    if c.get('shape'): people.reshape(arm, mesh, *c['shape'])
    if c.get('head'):
        h = c['head']
        people.swap_head(arm, mesh, h['glb'], None, h['front'], h['eyes'], cut=h.get('cut', 0.0), fan_cut=h.get('fan_cut', -0.03), tone=h.get('tone'),
                         neck_skin=h.get('neck_skin', False), scalp=h.get('scalp'))
        if h.get('keep_r'):
            from rooms.rear_window_build import _bust_cut
            _bust_cut(arm, mesh, c['who'], h['keep_r'])
        people.remove_hair_cards(mesh)
    for ca in list(mesh.data.color_attributes): mesh.data.color_attributes.remove(ca)
    bpy.context.view_layer.update()
    top = max((mesh.matrix_world @ v.co).z for v in mesh.data.vertices)
    s = c['height'] / top
    arm.scale = arm.scale * s; arm.location = (arm.location.x, arm.location.y, arm.location.z * s)
    bpy.context.view_layer.update()
    return arm, mesh


def cast(col, args):
    """Load, dress, shape and place them, and bake their acts (cached: retargets and IK take minutes)."""
    full = bool(args.get('full'))
    spec = {'cast': CAST, 'bases': BASES, 'work': WORK, 'cue': CUE, 'tl': TL, 'home': HOME, 'routes': [ROUTE_F, ROUTE_O, ROUTE_CK, ROUTE_CM, ROUTE_CH],
            'board': [list(R.BOARD[0]), list(R.BOARD[1])], 'chairs': {k: [list(p), list(f)] for k, (p, f) in R.CHAIRS.items()}, 'seat_h': R.SEAT_H,
            'table': [list(R.TABLE[0]), R.TABLE[1], R.TABLE[2]], 'scale': S, 'full': full, 'v': 6}
    for c in CAST:
        c['work'] = WORK[c['who']]; c['idles'] = {'scene': (None, 1.0 if c['who'] == 'house' else 0.0)}; c['cue'] = CUE.get(c['who'], {})
        c['roam'] = ('scene',)
    seated = stages.cast_cache(OUT, CAST, spec, lambda: _make_cast(col, full), col)
    for c, arm, mesh in seated:
        people.pose_at(arm, c['acts'][c['work'][0]], int(c['acts'][c['work'][0]].frame_range[0]) + 10)
    return seated


def _place(c, arm):
    """Shrink a person with the room and set them at home facing their way; the base clip retargeted there and slid so
    its pelvis is over the place (a sitter's onto the seat)."""
    who = c['who']; (x, y), f = HOME[who]; f = Vector((*f, 0)).normalized()
    arm.scale = arm.scale * S; arm.location = arm.location * S
    bpy.context.view_layer.update()
    people.face(arm, f); arm.location = (x * S, y * S, arm.location.z); bpy.context.view_layer.update()
    arm['fwd'] = list(f)
    base, frames, _ = people.retarget(arm, BASES[who], cycles=2, action_name=f'{who}_base')
    people.pose_at(arm, base, frames[0])
    pel = _P(arm, 'Bip01 Pelvis'); want = P(x, y)
    arm.location.x += want.x - pel.x; arm.location.y += want.y - pel.y
    bpy.context.view_layer.update()
    people.pose_at(arm, base, frames[0])
    arm['pel_fwd'] = list(people._world(arm, arm.pose.bones['Bip01 Pelvis']).to_3x3().inverted() @ f)
    return base, frames


def _cane(arm, mesh):
    """House's cane, bound to his right hand for good: a dark wooden shaft from the palm to the floor (as he stands in
    his base pose), a crook over the hand, a rubber ferrule."""
    import bmesh
    from rooms.the_godfather_build import _bind
    pb = arm.pose.bones['Bip01 L Hand']; Hm = people._world(arm, pb); h = Hm.translation.copy()
    palm = h + people._palm(arm, 'L') * 0.025 * S + (Hm.to_3x3() @ Vector((1, 0, 0))).normalized() * 0.0
    pel, fwd, right, up = _live(arm)
    top = palm + up * 0.02 * S; tip = Vector((top.x, top.y, 0.004))
    bm = bmesh.new(); seg = 10; r = 0.0115 * S
    def ring(c, rr): return [bm.verts.new(c + (right * math.cos(2 * math.pi * k / seg) + fwd * math.sin(2 * math.pi * k / seg)) * rr) for k in range(seg)]
    shaft = [ring(tip + (top - tip) * t, r * (0.9 + 0.1 * t)) for t in (0.0, 0.03, 0.5, 1.0)]
    for a, b in zip(shaft, shaft[1:]):
        for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bm.faces.new(list(reversed(shaft[0])))
    # the crook: a half ring over the hand, forward of the shaft, its end turned down
    hook = []
    for j in range(9):
        a = math.pi * j / 8; c = top + up * (math.sin(a) * 0.045 * S) + fwd * ((1 - math.cos(a)) * 0.045 * S)
        tng = (up * math.cos(a) + fwd * math.sin(a)).normalized(); n1 = right; n2 = tng.cross(n1).normalized()
        hook.append([bm.verts.new(c + (n1 * math.cos(2 * math.pi * k / seg) + n2 * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)])
    for a, b in zip([shaft[-1]] + hook[:-1], hook):
        for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bm.faces.new(hook[-1])
    wood = bpy.data.materials.get('house_cane') or cine.material('house_cane', (0.07, 0.04, 0.025), rough=0.35, coat=0.6)
    _bind(arm, mesh, bm, 'Bip01 L Hand', [wood], 'cane')
    cine.log('cane bound, length', round((top - tip).length / S, 3))
    return (top - tip).length


def _make_cast(col, full):
    seated, made = [], {}
    for c in CAST:
        arm, mesh = make_person(c, col)
        base, frames = _place(c, arm)
        made[c['who']] = dict(c=c, arm=arm, mesh=mesh, base=base, frames=frames, k=K[c['who']])
        seated.append((c, arm, mesh))
    h = made['house']; people.pose_at(h['arm'], h['base'], h['frames'][0]); h['cane'] = _cane(h['arm'], h['mesh'])
    acts = {k: {} for k in made}
    for m in made.values(): m['mesh'].hide_viewport = True
    for who, fn in (('house', _house_acts), ('cuddy', _cuddy_acts), ('foreman', _sitter_acts), ('cameron', _sitter_acts), ('chase', _sitter_acts)):
        for w2, m2 in made.items(): m2['arm'].hide_viewport = w2 != who
        fn(made[who], acts[who], full)
    for m2 in made.values(): m2['arm'].hide_viewport = False
    for who, m in made.items():
        m['c']['acts'] = acts[who]
        if m['base'] not in acts[who].values(): bpy.data.actions.remove(m['base'])
        m['mesh'].hide_viewport = False
        people.pose_at(m['arm'], acts[who][m['c']['work'][0]], int(m['frames'][0]) + 10)
    return seated


# ---------------------------------------------------------------- shared
def _board():
    """The board's face in the module: its centre, across, up and facing."""
    c, u, v, n = R.board_frame(); return c * S, u, v, n


def _board_pt(line, x):
    c, u, v, n = _board(); return c + n * 0.035 * S + u * (x * S) + v * (LINES[line] * S)


def _house_at(t):
    """Where House's head is at t (his routes, before his act is made): for the others' eyes."""
    T = TL
    def on(route, a, b):
        at, L = people.path([P(*p) for p in route]); p, _ = at(min(max((t - a) / (b - a), 0), 1) * L); return p + Vector((0, 0, 1.68 * S))
    for key, route in (('to_front', ROUTE_F), ('to_board', ROUTE_B), ('to_office', ROUTE_O), ('to_back', ROUTE_BACK)):
        a, b = T[key]
        if a <= t <= b: return on(route, a, b)
    if T['to_front'][1] < t < T['to_board'][0]: return P(*HF[0], 1.68)
    if T['to_office'][1] < t < T['to_back'][0]: return P(*HO[0], 1.68)
    return P(*HB[0], 1.68)


def _cuddy_at(t):
    T = TL
    def on(route, a, b):
        at, L = people.path([P(*p) for p in route]); p, _ = at(min(max((t - a) / (b - a), 0), 1) * L); return p + Vector((0, 0, 1.6 * S))
    for key, route in (('cu_to_glass', ROUTE_CK), ('cu_meet', ROUTE_CM), ('cu_home', ROUTE_CH)):
        a, b = T[key]
        if a <= t <= b: return on(route, a, b)
    if T['cu_to_glass'][1] < t < T['cu_meet'][0]: return P(*CK[0], 1.6)
    if T['cu_meet'][1] < t < T['cu_home'][0]: return P(*CM[0], 1.6)
    return P(*CU[0], 1.6)


def _m(spot):
    """A place (true metres) and its facing, brought into the module."""
    (x, y), f = spot; return (x * S, y * S), f


def _mr(route):
    return [(x * S, y * S) for x, y in route]


# ---------------------------------------------------------------- House
def _house_acts(m, acts, full):
    arm, base, frames, k = m['arm'], m['base'], m['frames'], m['k']; FPS = people.FPS; T = TL; who = 'house'
    cane_l = m['cane']
    def stand_cane(w=1.0):
        pel, fwd, right, up = _live(arm)
        tgt = Vector((pel.x, pel.y, 0)) + fwd * 0.16 * k - right * 0.24 * k + Vector((0, 0, cane_l))
        _hand_to(arm, 'L', tgt, w, tgt - up * 0.4 * k - right * 0.3 * k - fwd * 0.2 * k)
        people.hand_shape(arm, 'L', 'fist', 0.8 * w)
    board_c = _board()[0]
    def wait(f, t):
        stand_cane(); _look(arm, board_c, 0.5)
    acts['wait'] = people.custom_act(arm, base, frames, f'{who}_wait', wait, _all(arm, True))
    if not full: return
    C = _clips(arm, who, {'walk': ('m_walk_slow_01', dict(inplace=True, cycles=24))})
    still = _long(arm, who, 'm_idle_neutral_02', 'still'); idle = _long(arm, who, 'm_idle_breathe_01', 'idle')
    talk = _long(arm, who, 'm_gestic_talk_cool', 'talk', inplace=True); talk2 = _long(arm, who, 'm_gestic_talk_neutral_02', 'talk2', inplace=True)
    walk, vs = (C['walk'][0], C['walk'][1]), C['walk'][2]
    Q = Seq()
    Q.pad('start', T['start'], src=base, f0=frames[0], at=Matrix.Identity(4))
    _idle(Q, 'write1', T['write1'][1], still, *_m(HB), arm=arm)
    Q.walk_to(arm, 'to_front', walk, vs, _mr(ROUTE_F), T['to_front'][1])
    _idle(Q, 'listen1', T['h_rep1'][0], idle, *_m(HF), arm=arm)
    f0 = talk[1][0] + int(Q.t() * FPS); Q.pad('rep1', T['h_rep1'][1], src=talk[0], f0=f0, at=_at(arm, talk[0], f0, *_m(HF)), blend=0.8)
    _idle(Q, 'listen2', T['h_rep2'][0], idle, *_m(HF), arm=arm)
    f0 = talk2[1][0] + int(Q.t() * FPS); Q.pad('rep2', T['h_rep2'][1], src=talk2[0], f0=f0, at=_at(arm, talk2[0], f0, *_m(HF)), blend=0.8)
    Q.walk_to(arm, 'to_board', walk, vs, _mr(ROUTE_B), T['to_board'][1])
    _idle(Q, 'circle', T['circle'][1], still, *_m(HB), arm=arm)
    _idle(Q, 'look', T['look'][1], still, *_m(HB), arm=arm)
    Q.walk_to(arm, 'to_office', walk, vs, _mr(ROUTE_O), T['to_office'][1])
    _idle(Q, 'listen3', T['h_talk'][0], idle, *_m(HO), arm=arm)
    f0 = talk[1][0] + int(Q.t() * FPS); Q.pad('h_talk', T['h_talk'][1], src=talk[0], f0=f0, at=_at(arm, talk[0], f0, *_m(HO)), blend=0.8)
    _idle(Q, 'listen4', T['cu_talk2'][1], idle, *_m(HO), arm=arm)
    Q.walk_to(arm, 'to_back', walk, vs, _mr(ROUTE_BACK), T['to_back'][1])
    _idle(Q, 'write2', T['write2'][1], still, *_m(HB), arm=arm)
    Q.pad('end', T['end'], src=base, f0=frames[0], at=Matrix.Identity(4), blend=1.2)
    Q.log(who)
    team = {'f_talk': 'foreman', 'c_talk': 'cameron', 'ch_talk': 'chase'}
    seats = {w: P(*HOME[w][0], 1.12) for w in SITTERS}

    def overlay(tt, i, lt):
        tag = Q.segs[i]['tag']; f = int(round(tt * FPS)); dur = Q.segs[i]['dur']
        pel, fwd, right, up = _live(arm)
        walking = tag.startswith('to_')
        if walking:
            # the limp: the cane goes forward with the right foot and is planted as it lands; the body dips and leans
            # onto it while the right leg bears weight
            fr = _P(arm, 'Bip01 R Foot'); fl = _P(arm, 'Bip01 L Foot')
            ahead = (fr - fl).dot(fwd)                                           # > 0: the right foot leads
            stance = _smooth((-ahead / (0.25 * k)) + 0.5)                       # the right foot behind: it bears the weight
            tip = Vector((fr.x, fr.y, 0)) + fwd * 0.1 * k - right * 0.3 * k   # the cane (left hand) goes forward with the bad right leg
            ramp = _win(lt, 0.0, dur, 0.5, 0.5)
            tgt = tip + Vector((0, 0, cane_l + 0.02 * k * (1 - stance)))
            _hand_to(arm, 'L', tgt, ramp, tgt - up * 0.4 * k - right * 0.35 * k - fwd * 0.2 * k)
            people.hand_shape(arm, 'L', 'fist', 0.8)
            people.shift_root(arm, (0, 0, -0.022 * k * stance * ramp))
            for b_, a in zip(SPINE, (0.04, 0.03, 0.02)): people.bend(arm, b_, fwd, a * stance * ramp)
            _look(arm, pel + fwd * 2.0 * S + up * 0.3 * S, 0.25)
        else:
            stand_cane(_smooth(lt / 0.6) if Q.segs[i - 1]['tag'].startswith('to_') else 1.0)
        if tag in ('write1', 'write2', 'circle'):
            # the left hand writes along a line (or circles one), the head down to it
            line = {'write1': 2, 'write2': 3, 'circle': 1}[tag]
            w = _win(lt, 0.6, dur - 0.6, 0.6, 0.6)
            if tag == 'circle':
                a = (lt - 0.6) / max(dur - 1.2, 0.1) * 2 * math.pi * 2
                c, u, v, n = _board(); p = _board_pt(line, -0.15) + u * (math.cos(a) * 0.2 * S) + v * (math.sin(a) * 0.06 * S)
            else:
                prog = min(max((lt - 0.6) / max(dur - 1.2, 0.1), 0.0), 1.0); x = -0.42 + 0.75 * prog
                p = _board_pt(line, x) + _board()[2] * (0.012 * S * math.sin(lt * 23.0))
            n = _board()[3]
            _hand_to(arm, 'R', p, w, p - up * 0.5 * k - n * 0.3 * k + right * 0.3 * k, palm=-n, pw=0.6)
            people.hand_shape(arm, 'R', 'fist', 0.7 * w)
            _look(arm, p, 0.75 * w + 0.3)
        elif tag in ('listen1', 'listen2', 'rep1', 'rep2'):
            talker = next((team[key] for key in team if T[key][0] <= tt <= T[key][1]), None)
            _look(arm, seats[talker] if talker else seats['cameron'], 0.7, twist=0.25)
        elif tag == 'look':
            _look(arm, _cuddy_at(tt), 0.8, twist=0.4)
        elif tag in ('listen3', 'h_talk', 'listen4'):
            _look(arm, P(*CM[0], 1.6), 0.7)
        _record(who, arm, f)
    acts['scene'] = people.sequence(arm, base, f'{who}_scene', Q.segs, overlay=overlay)
    for a, _, _ in C.values(): bpy.data.actions.remove(a)
    for a in (still, idle, talk, talk2): bpy.data.actions.remove(a[0])


# ---------------------------------------------------------------- Cuddy
def _cross_arms(arm, k, w):
    """Arms folded: each hand to the other arm's elbow, the forearms across the waist."""
    if w <= 0: return
    pel, fwd, right, up = _live(arm)
    for side, s in (('L', -1), ('R', 1)):
        tgt = pel + fwd * 0.17 * k - right * (0.1 * s) * k + up * (0.36 + (0.03 if side == 'R' else 0.0)) * k
        _hand_to(arm, side, tgt, w, tgt - up * 0.3 * k + right * (0.4 * s) * k - fwd * 0.1 * k, palm=-fwd + right * (0.6 * s), pw=0.6)
        people.hand_shape(arm, side, 'fist', 0.3 * w)


def _cuddy_acts(m, acts, full):
    arm, base, frames, k = m['arm'], m['base'], m['frames'], m['k']; FPS = people.FPS; T = TL; who = 'cuddy'
    room = P(-1.6, -0.9, 1.2)
    def wait(f, t): _cross_arms(arm, k, 1.0); _look(arm, room, 0.5)
    acts['wait'] = people.custom_act(arm, base, frames, f'{who}_wait', wait, _all(arm, True))
    if not full: return
    C = _clips(arm, who, {'walk': ('f_walk_neutral_01', dict(inplace=True, cycles=10))})
    idle = _long(arm, who, 'f_idle_waiting_01', 'idle'); still = _long(arm, who, 'f_idle_neutral_02', 'still')
    angry = _long(arm, who, 'f_gestic_talk_angry_01', 'angry', inplace=True); angry2 = _long(arm, who, 'f_gestic_talk_angry_02', 'angry2', inplace=True)
    walk, vs = (C['walk'][0], C['walk'][1]), C['walk'][2]
    Q = Seq()
    _idle(Q, 'wait1', T['cu_to_glass'][0], idle, *_m(CU), arm=arm)
    Q.walk_to(arm, 'to_glass', walk, vs, _mr(ROUTE_CK), T['cu_to_glass'][1])
    _idle(Q, 'knock', T['knock'][1], still, *_m(CK), arm=arm)
    _idle(Q, 'beckon', T['beckon'][1], still, *_m(CK), arm=arm)
    _idle(Q, 'watch', T['cu_meet'][0], still, *_m(CK), arm=arm)
    Q.walk_to(arm, 'to_meet', walk, vs, _mr(ROUTE_CM), T['cu_meet'][1])
    _idle(Q, 'wait2', T['cu_talk1'][0], idle, *_m(CM), arm=arm)
    f0 = angry[1][0] + int(Q.t() * FPS); Q.pad('talk1', T['cu_talk1'][1], src=angry[0], f0=f0, at=_at(arm, angry[0], f0, *_m(CM)), blend=0.8)
    _idle(Q, 'listen', T['cu_talk2'][0], idle, *_m(CM), arm=arm)
    f0 = angry2[1][0] + int(Q.t() * FPS); Q.pad('talk2', T['cu_talk2'][1], src=angry2[0], f0=f0, at=_at(arm, angry2[0], f0, *_m(CM)), blend=0.8)
    _idle(Q, 'watch2', T['cu_home'][0], idle, *_m(CM), arm=arm)
    Q.walk_to(arm, 'to_home', walk, vs, _mr(ROUTE_CH), T['cu_home'][1])
    _idle(Q, 'wait3', T['end'] - 1.2, idle, *_m(CU), arm=arm)
    Q.pad('end', T['end'], src=base, f0=frames[0], at=Matrix.Identity(4), blend=1.0)
    Q.log(who)
    crossed = ('wait1', 'wait2', 'listen', 'watch2', 'wait3', 'end', 'watch')

    def overlay(tt, i, lt):
        tag = Q.segs[i]['tag']; f = int(round(tt * FPS)); dur = Q.segs[i]['dur']
        pel, fwd, right, up = _live(arm); hh = _rec('house', f)
        if tag in crossed:
            prev = Q.segs[i - 1]['tag'] if i else tag; nxt = Q.segs[i + 1]['tag'] if i + 1 < len(Q.segs) else None
            w_in = _smooth(lt / 0.8) if prev not in crossed else 1.0
            w_out = 1.0 - _smooth((lt - (dur - 0.6)) / 0.6) if nxt is not None and nxt not in crossed else 1.0
            _cross_arms(arm, k, w_in * w_out)
            _look(arm, hh if tag in ('wait2', 'listen', 'watch2', 'watch') else room, 0.65, twist=0.2)
        elif tag == 'knock':
            # three raps on the glass with her knuckles
            g = P(R.PART_X + 0.08, CK[0][1] - 0.05, 1.4); rap = max(0.0, math.sin(lt * 9.0)) ** 2
            w = _win(lt, 0.0, dur, 0.4, 0.4)
            tgt = g + Vector((0.035 * S * rap, 0, 0))
            _hand_to(arm, 'R', tgt, w, tgt - up * 0.4 * k + right * 0.3 * k, palm=-fwd, pw=0.5)
            people.hand_shape(arm, 'R', 'fist', w)
            _look(arm, hh, 0.7)
        elif tag == 'beckon':
            # the hand up, palm in, two fingers' worth of 'come here'
            w = _win(lt, 0.0, dur, 0.3, 0.5); fl = max(0.0, math.sin(lt * 8.0))
            tgt = pel + fwd * 0.34 * k + right * 0.16 * k + up * 0.58 * k
            _hand_to(arm, 'R', tgt, w, tgt - up * 0.4 * k + right * 0.3 * k, palm=-fwd + up * 0.3, pw=0.6)
            people.hand_shape(arm, 'R', 'fist', w * (0.2 + 0.6 * fl))
            _look(arm, hh, 0.75)
        elif tag in ('talk1', 'talk2'):
            # at him: the finger pointed in the middle of it
            if tag == 'talk1':
                pw_ = _win(lt, 3.0, 6.0, 0.4, 0.5)
                if pw_ > 0: people.point_at(arm, 'R', hh - Vector((0, 0, 0.25 * S)), pw_, reach=0.4 * k, shape='point', drop=0.2, out=0.15)
            _look(arm, hh, 0.85)
        elif tag.startswith('to_'):
            _look(arm, hh if tag == 'to_meet' else pel + fwd * 2.0 * S + up * 0.5 * S, 0.4)
        _record(who, arm, f)
    acts['scene'] = people.sequence(arm, base, f'{who}_scene', Q.segs, overlay=overlay)
    for a, _, _ in C.values(): bpy.data.actions.remove(a)
    for a in (idle, still, angry, angry2): bpy.data.actions.remove(a[0])


# ---------------------------------------------------------------- the team, seated
def _lift(arm, k):
    """How far a chair clip's pelvis must move to sit on a Navy chair (its seat lower than the clip's 0.52 m)."""
    return (R.SEAT_H * S + 0.085 * k) - _P(arm, 'Bip01 Pelvis').z


def _sitter_acts(m, acts, full):
    """A seated member of the team: hands on the glass, the head following House (and whoever is talking); their own
    pitch in turn (a hand lifted off the table and turned in the air, a lean in); while House is gone, a word with the
    next chair."""
    arm, base, frames, k = m['arm'], m['base'], m['frames'], m['k']; FPS = people.FPS; T = TL; who = m['c']['who']
    people.pose_at(arm, base, frames[0]); lift = {'z': _lift(arm, k)}
    (sx, sy), sf = HOME[who]; seat = P(sx, sy); f_ = Vector((*sf, 0)).normalized()
    neighbour = {'foreman': 'chase', 'cameron': 'chase', 'chase': 'foreman'}[who]
    mine = {'foreman': 'f_talk', 'cameron': 'c_talk', 'chase': 'ch_talk'}[who]
    tz = R.TABLE_H * S
    (tc, tl, tw) = R.TABLE
    def hands(w, talk=0.0, tt=0.0):
        """Forearms on the glass where it is within reach before them (turned away from it, the hands in the lap); the
        talking hand lifted and turning."""
        pel, fwd, right, up = _live(arm)
        for side, s in (('L', -1), ('R', 1)):
            want = pel + fwd * 0.3 * k + right * (0.13 * s) * k
            tx = min(max(want.x / S, tc.x - tl / 2 + 0.05), tc.x + tl / 2 - 0.05); ty = min(max(want.y / S, tc.y - tw / 2 + 0.05), tc.y + tw / 2 - 0.05)
            on = Vector((tx * S, ty * S, tz + 0.012 * S))
            reach = (Vector((on.x - pel.x, on.y - pel.y, 0))).length
            tgt = on if reach < 0.4 * k else pel + fwd * 0.24 * k + right * (0.1 * s) * k + up * 0.1 * k
            if side == 'R' and talk > 0:
                g = pel + fwd * 0.38 * k + right * 0.14 * k + up * (0.46 + 0.05 * math.sin(tt * 2.7)) * k + fwd * 0.04 * k * math.sin(tt * 1.9)
                tgt = tgt.lerp(g, talk)
            _hand_to(arm, side, tgt, w, tgt - up * 0.35 * k + right * (0.4 * s) * k - fwd * 0.2 * k, palm=-up if not (side == 'R' and talk > 0.5) else up * 0.4 - fwd * 0.6, pw=0.5)
            people.hand_shape(arm, side, 'fist', 0.25 * w)
    def wait(f, t):
        people.shift_root(arm, (0, 0, lift['z'])); hands(1.0); _look(arm, P(*HB[0], 1.6), 0.55)
    acts['wait'] = people.custom_act(arm, base, frames, f'{who}_wait', wait, _all(arm, True))
    if not full: return
    sx_ = 'f' if who in FEMALE else 'm'
    seat_c = _long(arm, who, f'{sx_}_sit_chair_breathe_01', 'seat')
    Q = Seq()
    Q.pad('start', 0.6, src=base, f0=frames[0], at=Matrix.Identity(4))
    f0 = seat_c[1][0] + int(Q.t() * FPS); Q.pad('seated', T['end'] - 1.4, src=seat_c[0], f0=f0, at=_at(arm, seat_c[0], f0, (sx * S, sy * S), sf))
    Q.pad('end', T['end'], src=base, f0=frames[0], at=Matrix.Identity(4), blend=1.2)
    Q.log(who)

    def overlay(tt, i, lt):
        f = int(round(tt * FPS))
        people.shift_root(arm, (0, 0, lift['z']))
        pel, fwd, right, up = _live(arm)
        a, b = T[mine]; talk = _win(tt, a + 0.3, b - 0.3, 0.7, 0.8)
        chat = _win(tt, *T['team_chat'], 1.0, 1.0) * (1.0 if who != 'chase' else 0.0) * (0.5 + 0.5 * math.sin(tt * 0.9 + (0 if who == 'foreman' else 2.4)) > 0.3)
        hands(1.0, talk, tt)
        if talk > 0:                                                            # leaning in to make the point
            for b_, ang in zip(SPINE, (0.04, 0.03, 0.02)): people.bend(arm, b_, right, -ang * talk)
        hh = _rec('house', f)
        others = [w for w, key in (('foreman', 'f_talk'), ('cameron', 'c_talk'), ('chase', 'ch_talk')) if w != who and T[key][0] <= tt <= T[key][1]]
        if T['to_office'][0] + 4.0 < tt < T['to_back'][1] - 4.0:
            at_ = _rec(neighbour, f) if chat > 0.5 else (_cuddy_at(tt) if T['cu_talk1'][0] < tt < T['cu_talk2'][1] else hh)
        elif others and talk <= 0: at_ = _rec(others[0], f)
        else: at_ = hh
        _look(arm, at_, 0.7, twist=0.3)
        _record(who, arm, f)
    acts['scene'] = people.sequence(arm, base, f'{who}_scene', Q.segs, overlay=overlay)
    bpy.data.actions.remove(seat_c[0])


# ---------------------------------------------------------------- bake and export
def bake(sc, objs, phantoms, seated, args):
    """The room's light baked into atlases (the people out of it); then room.glb, the people and room.json."""
    os.makedirs(WEB, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    for c, arm, mesh in seated: mesh.hide_render = True
    export, atlases = stages.bake(objs, R.RH * S, OUT, int(args.get('size', 2048)), int(args.get('samples', 320)))
    for c, arm, mesh in seated: mesh.hide_render = False
    cine.export_glb(export, os.path.join(WEB, 'room.glb'))
    meta = stages.room_meta(R.RH * S, atlases); meta.update(_capture_meta()); meta['live'] = _live_meta()
    meta['people'] = _export_people(seated)
    stages.write_meta(WEB, meta)


def _export_people(seated):
    out = os.path.join(WEB, 'people'); os.makedirs(out, exist_ok=True); metas = []
    for c, arm, mesh in seated:
        people.export_person(arm, mesh, c['acts'], os.path.join(out, f"{c['who']}.glb"), roam=c.get('roam', ()))
        metas.append(person_meta(c))
    return metas


def _capture_meta():
    """How to light the people as the bake lit the room (three.js: y up, z = -Blender y): every light as an emitter,
    the windows as bright panels; captured over the table, by the board and in the office."""
    em = []
    for l in RIG['lights']:
        if l.type != 'LIGHT' or l.data.type == 'SUN': continue
        r = 0.25 if l.data.type in ('SPOT', 'POINT') else 0.6; e = l.data.energy
        em.append({'x': round(l.location.x, 3), 'y': round(l.location.z, 3), 'z': round(-l.location.y, 3), 'r': r,
                   'L': round(e / (4 * math.pi * r ** 2) / 60 * 3.0, 2), 'color': [round(v, 3) for v in l.data.color]})
    wins = []
    for (a, b) in (R.WIN_CONF, R.WIN_OFF):
        wins.append({'x': round((a + b) / 2 * S, 3), 'y': round((R.WIN_SILL + R.WIN_HEAD) / 2 * S, 3), 'z': round(-(R.BACK - 0.1) * S, 3), 'w': round((b - a) * S, 3),
                     'h': round((R.WIN_HEAD - R.WIN_SILL) * S, 3), 'L': 2.2, 'color': [1.0, 0.98, 0.94], 'ry': 0.0})
    at = [[round(v, 3) for v in (p.x, p.z, -p.y)] for p in (P(-1.6, -1.2, 1.2), P(-3.4, 0.2, 1.3), P(3.6, -1.0, 1.3))]
    return {'capture': {'ceiling': [0.62, 0.62, 0.6], 'walls': [0.5, 0.53, 0.46], 'emitters': em, 'windows': wins, 'at': at}}


def _live_meta():
    return {'board': {'who': 'house', 'act': 'scene', 'write1': list(TL['write1']), 'circle': list(TL['circle']), 'write2': list(TL['write2'])}}


def person_meta(c):
    work, lo, hi = c['work']
    acts = [{'name': work, 'loop': True, 'min': lo, 'max': hi}]
    for k_, (clip, w) in c['idles'].items():
        if k_ not in c['acts']: continue
        a = {'name': k_, 'w': w}
        if k_ in c.get('cue', {}): a['cue'] = c['cue'][k_]
        if FIRST.get(c['who']) == k_: a['first'] = True; a['at'] = 0.0
        acts.append(a)
    for k_ in c['acts']:
        if k_ != work and not any(a['name'] == k_ for a in acts): acts.append({'name': k_, 'w': 0})
    return {'who': c['who'], 'file': f"{c['who']}.glb", 'acts': acts}


def people_stage(sc, cams, seated, args):
    stages.update_meta(WEB, people=_export_people(seated), live=_live_meta(), **_capture_meta())
    for c, arm, mesh in seated: people.pose_at(arm, c['acts'][c['work'][0]], int(c['acts'][c['work'][0]].frame_range[0]) + 30)
    for which in str(args.get('cams', 'case,close')).split(','):
        preview(sc, cams, which, int(args.get('samples', 64)), os.path.join(OUT, f'people_{which}.png'), size=(1200, 800))
