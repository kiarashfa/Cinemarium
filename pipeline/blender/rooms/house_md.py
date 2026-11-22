# House M.D. · the Department of Diagnostic Medicine, Princeton-Plainsboro Teaching Hospital, in the third season: the
# conference room on the left and House's office on the right, side by side, their back wall a run of windows onto
# the balcony, hung with white vertical blinds glowing with the day. The conference room: the long glass table on its
# steel frame with the white Navy chairs, files, laptops and coffee cups; the whiteboard on its chrome easel facing it
# from the left; the kitchenette on the left wall (the coffee maker, the mugs) and the x-ray light box; black open
# shelving full of textbooks before the windows; in the back right corner the glass computer desk along the partition
# under three framed prints, a bookcase beside it. The partition: glass hung with blinds at the front, the door, then
# sage wall to the back. House's office: the glass desk with the red and white ball, his black chair, the window with a
# glass side table and the globe, sapele panelling beyond it, the brown leather chair, a pleated paper floor lamp, two
# guest chairs, the white Eames lounge and its ottoman by the front.
#
# Built at its true size in a module 1 / SCALE times the size, then shrunk by SCALE (0.7) with the people.
import math, os, random
import bpy, bmesh
from mathutils import Vector, Matrix
import cine
from cine import box, cyl, material, lathe
from rooms.seinfeld import tube, circle

SCALE = 0.7
W, D, H = 9.6 / SCALE, 7.6 / SCALE, 3.0 / SCALE   # the module, at the suite's true size
T = 0.14 / SCALE                                  # the module's walls
LEFT, BACK, RIGHT, FRONT = -W / 2 + T, D / 2 - T, W / 2 - T, -D / 2 + T
RH = 3.05                                         # the ceiling, the cut (true metres)
KH = 0.22 / SCALE                                 # the cut-away's kerb
TEX = os.path.join(cine.OUT, 'textures', 'house-md')
tx = lambda n: os.path.join(TEX, n)
PH = os.path.join(cine.CACHE, 'polyhaven')
SK = os.path.join(cine.CACHE, 'sketchfab')

# ---- the plan (true metres)
PART_X = 2.3                                      # the partition between the conference room (left) and the office
PART_T = 0.14
PART_DOOR = (-2.45, -1.45)                        # the door in it (y): near the front
PART_SOLID = 2.55                                 # the partition is glass from the front to here, sage wall behind
GLASS_HEAD = 2.45                                 # the glass's head: sage over it
WIN_SILL, WIN_HEAD = 0.5, 2.78                    # the back wall's windows
WIN_CONF = (-3.95, PART_X - 0.3)                  # the conference room's run of windows (x): the kitchenette's corner is solid
WIN_OFF = (PART_X + 0.25, 4.25)                   # the office's window (x); sapele beyond it
SAPELE = (4.32, RIGHT)
TABLE = (Vector((-1.6, -1.5)), 3.2, 1.15)        # the conference table: centre, length (x), width (y)
TABLE_H = 0.745
SEAT_H = 0.46                                     # the Navy chairs' seats
_tc = TABLE[0]
CHAIRS = {                                        # name -> (where the seat's middle stands, which way it faces)
    'b0': ((_tc.x - 1.0, _tc.y + 0.82), (0, -1)), 'b1': ((_tc.x, _tc.y + 0.82), (0, -1)),
    'b2': ((_tc.x + 1.1, _tc.y + 0.92), (-0.8, -0.6)),          # Foreman: the far side's last chair, turned toward the board
    'f0': ((_tc.x - 1.0, _tc.y - 0.82), (0, 1)), 'f1': ((_tc.x, _tc.y - 0.82), (0, 1)),
    'f2': ((_tc.x + 1.15, _tc.y - 0.88), (-0.45, 0.89)),        # Cameron: the near side's last chair, turned toward the board
    'l': ((_tc.x - 1.94, _tc.y), (1, 0)), 'r': ((_tc.x + 1.94, _tc.y), (-0.95, 0.3))}   # Chase at the end, toward the board
CHAIR_SKEW = {'f0': (0.1, -0.16, 0.22), 'f1': (-0.04, -0.08, -0.1), 'b1': (0.05, 0.12, -0.15), 'l': (-0.12, 0.05, 0.3)}   # dx, dy, turn
BOARD = (Vector((-3.75, 1.3)), Vector((0.72, -0.69)).normalized())   # the easel's foot centre, the board's facing: north-west of the table, facing it
BOARD_W, BOARD_H, BOARD_Z = 1.22, 0.92, 0.98      # its size and the bottom edge's height
LIBRARY = [((-4.05, -2.95), 1.12, 3), ((-2.95, -1.85), 1.9, 6), ((-1.85, -0.75), 1.9, 6), ((-0.75, 0.35), 1.12, 3)]   # the grey bookcases along the left wall: (y0, y1), height, shelves: low, tall, tall, low
SHELF_D = 0.38
RETURN = (PART_X - PART_T / 2 - 0.68, 3.35, BACK - 0.05)   # the computer's narrow glass return along the partition: x0, y0, y1
MAIN_DESK = (0.45, 2.6, 3.35)                     # the main glass desk out from the partition across the return's end: x0, y0, y1
DIVIDER = (-1.4, 2.75, BACK - 0.08)               # the free-standing shelving at right angles to the windows: x, y0, y1
SIDEBOARD = (-3.6, -2.3)                          # the low sideboard under the windows (x)
CUBES = (-4.75, -3.6)                             # the cube bookcase at the left wall's front (y)
XRAY = (1.45, 1.62)                               # the light box on the left wall: y, centre z
KIT_X, KIT_Y = -4.3, 2.75                         # the kitchenette's L in the back left corner: the back run's end (x), the left run's start (y)
CHAIR_RZ, PRINTER_RZ, HOOD_RZ, MICRO_RZ, COFFEE_RZ, WASSILY_RZ = 90.0, 0.0, 0.0, 0.0, 0.0, 0.0   # imported models' turns (degrees)
PENDANT = (Vector((_tc.x, _tc.y)), 2.3)           # the saucer over the table: where, its bottom's height
DESK = (Vector((4.5, 1.55)), 1.7, 0.8)            # House's desk: centre, length (x), depth (y)
DESK_H = 0.74
DESK_CHAIR = Vector((4.5, 2.32))
GUESTS = [Vector((3.95, 0.5)), Vector((5.05, 0.5))]
SIDE_TABLE = (Vector((3.25, BACK - 0.42)), 1.4, 0.44)
BROWN_CHAIR = (Vector((5.85, 3.85)), Vector((-0.6, -0.8)).normalized())
EAMES = (Vector((5.55, -3.0)), Vector((-0.55, 0.83)).normalized())
PAPER_LAMP = Vector((6.25, 2.85))
BALL = Vector((4.95, 1.45))


# ---------------------------------------------------------------- materials
def _printed(name, image, rough=0.5, emit=0.0):
    """A printed face on 0..1 UVs (a print, the view outside); `emit` makes it glow by its own colour."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); nt = m.node_tree; p = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = cine.image(image, True)
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'; nt.links.new(uv.outputs['UV'], t.inputs['Vector'])
    nt.links.new(t.outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = rough
    if emit: nt.links.new(t.outputs['Color'], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = emit
    return m


def mats():
    M = {}
    M['carpet'] = material('hm_carpet', rough=0.95, maps={'color': tx('carpet_color.jpg'), 'normal': tx('carpet_normal.jpg'), 'rough': tx('carpet_rough.jpg')}, scale=1.2, normal_strength=0.6)
    M['panel'] = material('hm_sapele', rough=0.42, maps={'color': tx('panel_color.jpg'), 'normal': tx('panel_normal.jpg')}, scale=1.6, normal_strength=0.3, coat=0.25, coat_rough=0.2)
    M['sage'] = material('hm_sage', rough=0.85, maps={'color': tx('sage_color.jpg'), 'normal': tx('paint_normal.jpg')}, scale=2.0, normal_strength=0.3)
    M['white'] = material('hm_white', rough=0.85, maps={'color': tx('white_color.jpg'), 'normal': tx('paint_normal.jpg')}, scale=2.0, normal_strength=0.3)
    M['kerb'] = material('hm_kerb', (0.05, 0.05, 0.052), rough=0.8)
    M['section'] = material('section', (0.03, 0.03, 0.03), rough=0.92)
    M['phantom'] = material('hm_phantom', (0.62, 0.62, 0.6), rough=0.9)
    M['ph_ceiling'] = material('hm_ph_ceiling', (0.78, 0.78, 0.76), rough=0.9)
    M['alu'] = material('hm_aluminium', (0.72, 0.72, 0.73), rough=0.32, metal=1.0)
    M['chrome'] = material('hm_chrome', (0.82, 0.82, 0.84), rough=0.1, metal=1.0)
    M['steel'] = material('hm_steel', (0.6, 0.6, 0.61), rough=0.38, metal=1.0)
    M['navy'] = material('hm_navy_alu', (0.78, 0.78, 0.79), rough=0.42, metal=1.0)
    M['iron'] = material('hm_black_iron', (0.025, 0.025, 0.027), rough=0.45, metal=0.5)
    M['black'] = material('hm_black', (0.015, 0.015, 0.016), rough=0.5)
    M['skirting'] = material('hm_skirting', (0.03, 0.028, 0.026), rough=0.5)
    M['glass_edge'] = material('hm_glass_edge', (0.3, 0.46, 0.44), rough=0.05, coat=1.0)
    M['blind'] = material('hm_blind', (0.9, 0.89, 0.86), rough=0.8, emission=(1.0, 0.98, 0.94), emission_strength=0.35)
    M['outside'] = _printed('hm_outside', tx('outside.jpg'), rough=0.9, emit=1.6)
    M['outside'].use_backface_culling = True
    M['spines'] = material('hm_spines', rough=0.6, maps={'color': tx('spines_color.jpg')}, scale=1.0)
    M['paper'] = material('hm_paper', (0.88, 0.87, 0.83), rough=0.8)
    M['manila'] = material('hm_manila', (0.78, 0.66, 0.42), rough=0.75)
    M['film'] = material('hm_ct_film', (0.06, 0.08, 0.1), rough=0.15, coat=0.6)
    M['cabinet'] = material('hm_cabinet', (0.86, 0.86, 0.84), rough=0.4, coat=0.3)
    M['counter'] = material('hm_counter', (0.2, 0.2, 0.21), rough=0.3, coat=0.4)
    M['mug_red'] = material('hm_mug_red', (0.5, 0.04, 0.04), rough=0.2, coat=0.6)
    M['mug_white'] = material('hm_mug_white', (0.86, 0.86, 0.84), rough=0.2, coat=0.6)
    M['cup'] = material('hm_cup', (0.86, 0.84, 0.78), rough=0.5)
    M['lid'] = material('hm_cup_lid', (0.1, 0.1, 0.1), rough=0.4)
    M['sleeve'] = material('hm_cup_sleeve', (0.48, 0.34, 0.2), rough=0.8)
    M['laptop'] = material('hm_laptop', (0.08, 0.08, 0.085), rough=0.35)
    M['silver'] = material('hm_laptop_silver', (0.6, 0.6, 0.62), rough=0.3, metal=0.8)
    M['screen'] = material('hm_laptop_screen', (0.18, 0.3, 0.42), rough=0.2, emission=(0.4, 0.62, 0.85), emission_strength=1.2)
    M['board'] = material('hm_board', rough=0.15, maps={'color': tx('board_color.jpg')}, scale=1.0, coat=0.8, coat_rough=0.05)
    M['ball'] = material('hm_ball', rough=0.85, maps={'color': tx('ball_color.jpg')}, scale=1.0, sheen=0.4, sheen_tint=(0.5, 0.5, 0.5))
    M['saucer'] = material('hm_saucer', (0.94, 0.93, 0.9), rough=0.7, emission=(1.0, 0.88, 0.7), emission_strength=2.2)
    M['paper_lamp'] = material('hm_paper_lamp', (0.94, 0.92, 0.86), rough=0.85, emission=(1.0, 0.86, 0.66), emission_strength=1.6)
    M['ply'] = material('hm_ply_yellow', (0.62, 0.42, 0.08), rough=0.45, coat=0.4)
    M['mesh'] = material('hm_mesh_chair', (0.02, 0.02, 0.022), rough=0.7)
    M['walnut'] = material('hm_walnut', (0.12, 0.06, 0.03), rough=0.4, coat=0.5)
    M['globe'] = material('hm_globe', (0.55, 0.48, 0.3), rough=0.4, coat=0.5)
    M['brass'] = material('hm_brass', (0.72, 0.52, 0.22), rough=0.25, metal=1.0)
    M['frame'] = material('hm_frame', (0.03, 0.03, 0.03), rough=0.4)
    for k in ('anatomy', 'skeleton', 'plates'): M[f'print_{k}'] = _printed(f'hm_print_{k}', tx(f'print_{k}.jpg'))
    M['white_leather'] = material('hm_white_leather', (0.84, 0.82, 0.78), rough=0.45, coat=0.2)
    M['plastic'] = material('hm_plastic', (0.04, 0.04, 0.045), rough=0.4)
    M['monitor'] = material('hm_monitor_screen', (0.1, 0.2, 0.32), rough=0.2, emission=(0.35, 0.55, 0.8), emission_strength=1.4)
    M['grey_case'] = material('hm_grey_case', (0.36, 0.37, 0.38), rough=0.5, metal=0.4)
    M['bone'] = material('hm_bone', (0.82, 0.78, 0.68), rough=0.5)
    M['photos'] = _printed('hm_photos_bw', tx('photos_bw.jpg'), rough=0.3)
    M['clock'] = _printed('hm_clock_face', tx('clock_face.jpg'), rough=0.3)
    return M


# ---------------------------------------------------------------- helpers
def frame_at(at, facing):
    """A local frame on the floor at `at`, its -y along `facing` (a chair's, a desk's front)."""
    a = math.atan2(facing[1], facing[0]) - math.atan2(-1.0, 0.0)
    return Matrix.Translation((at[0], at[1], 0)) @ Matrix.Rotation(a, 4, 'Z')


def _place_all(objs, F):
    bpy.context.view_layer.update()
    for o in objs: cine.place(o, F)
    return objs


def panel(name, w, h, c, facing, mat, col, lm='furn'):
    """A flat face `w` by `h` centred at c, facing `facing`, 0..1 UVs (u across, v up)."""
    f = Vector(facing).normalized()
    up = Vector((0, 0, 1)) if abs(f.z) < 0.9 else Vector((0, 1, 0))
    u = up.cross(f).normalized(); v = f.cross(u).normalized()
    c = Vector(c); bm = bmesh.new()
    vs = [bm.verts.new(c + u * (sx * w / 2) + v * (sy * h / 2)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    fc = bm.faces.new(vs); uvl = bm.loops.layers.uv.new('UVMap')
    for l, (a, b) in zip(fc.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uvl].uv = (a, b)
    ob = cine._mesh_obj(name, bm, mat, col, smooth=False)
    if lm: ob['lm'] = lm
    return ob


def _bounds(ms):
    bpy.context.view_layer.update()
    lo = Vector((1e9,) * 3); hi = -lo
    for o in ms:
        for cn in o.bound_box:
            p = o.matrix_world @ Vector(cn); lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
    return lo, hi


def _move(ms, M_):
    for o in ms:
        if o.parent is None or o.parent.type != 'MESH': o.matrix_world = M_ @ o.matrix_world
    bpy.context.view_layer.update()


def _import(name, path, col, at, size, axis='x', ground=True, ratio=None, rz=0.0, lm='furn'):
    """An imported model scaled to `size` along `axis`, its base on the floor (or at at.z), turned `rz` about z."""
    from rooms.the_godfather import _fit
    if not os.path.exists(path): cine.log('missing', path); return []
    _, ms = cine.import_gltf(path, collection=col)
    _fit(ms, at, size, axis=axis, ground=ground, ratio=ratio)
    _move(ms, Matrix.Translation(at) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Translation(-Vector(at)))
    for o in ms:
        if lm: o['lm'] = lm
        o.name = f'{name}_{o.name}'
    return ms


def _wall_y(name, x0, x1, y0, y1, holes, mat, col, h=RH, z0=0.0):
    """A wall along x (x0..x1) between y0 and y1, cut by openings (u0, u1, z0, z1) along x."""
    t = y1 - y0; yc = (y0 + y1) / 2; out = []
    xs = sorted({x0, x1} | {o[0] for o in holes} | {o[1] for o in holes}); k = 0
    for a, b in zip(xs, xs[1:]):
        hs = [o for o in holes if o[0] <= a + 1e-6 and o[1] >= b - 1e-6]
        spans = [(z0, h)] if not hs else [(z0, hs[0][2]), (hs[0][3], h)]
        for za, zb in spans:
            if zb - za < 1e-3: continue
            o = box(f'{name}_{k}', (b - a, t, zb - za), ((a + b) / 2, yc, (za + zb) / 2), mat, bev=0, collection=col, lm='arch'); k += 1
            cine.world_uv(o, 1.0); out.append(o)
    return out


def _mullion(name, a, b, M, col, s=0.05, d=0.1, mat=None):
    """A square aluminium section from a to b (along x, y or z)."""
    a, b = Vector(a), Vector(b); c = (a + b) / 2; L = (b - a).length; ax = (b - a).normalized()
    if abs(ax.z) > 0.5: size = (s, d, L) if abs(a.x - b.x) < 1e-6 and True else (s, d, L)
    elif abs(ax.x) > 0.5: size = (L, d, s)
    else: size = (d, L, s)
    return box(name, size, c, mat or M['alu'], bev=0.004, collection=col, lm='furn')


def _books(name, x0, x1, y_back, z, hmax, depth, M, col, rnd):
    """A row of books on a shelf from x0 to x1, their spines to the front (-y), a lean, a gap, a lying stack here and
    there; each spine a window of the spines atlas (4 rows; u 0..1 is 0.9 m of books)."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); x = x0
    def book(M_, t, hb):
        r = bmesh.ops.create_cube(bm, size=1.0, matrix=M_)
        row = rnd.randrange(4); u0 = rnd.uniform(0, 1 - t / 0.9); u1 = u0 + t / 0.9
        v0 = 1 - (row + 1) * 0.25; v1 = v0 + 0.25 * min(1.0, hb / 0.28)
        for f in {f for v in r['verts'] for f in v.link_faces}:
            for l in f.loops:
                lc = M_.inverted() @ l.vert.co
                l[uvl].uv = (u0 + (lc.x + 0.5) * (u1 - u0), v0 + (lc.z + 0.5) * (v1 - v0))
    while x < x1 - 0.025:
        t = rnd.uniform(0.022, 0.06); hb = rnd.uniform(0.18, hmax); db = min(depth, rnd.uniform(0.15, 0.26))
        r = rnd.random()
        if r < 0.05: x += rnd.uniform(0.05, 0.12); continue
        if r < 0.1 and x < x1 - 0.3:                                          # a stack lying flat
            zz = z
            for k in range(rnd.randint(2, 5)):
                th = rnd.uniform(0.03, 0.05); lw = rnd.uniform(0.2, 0.26)
                book(Matrix.Translation((x + 0.13, y_back - 0.12, zz + th / 2)) @ Matrix.Rotation(math.pi / 2, 4, 'Y') @ Matrix.Diagonal((th, 0.2, lw, 1)), th, lw)
                zz += th
            x += 0.28; continue
        lean = 0.0 if rnd.random() > 0.08 else rnd.uniform(-0.12, 0.12)
        book(Matrix.Translation((x + t / 2, y_back - db / 2, z + hb / 2)) @ Matrix.Rotation(lean, 4, 'Y') @ Matrix.Diagonal((t, db, hb, 1)), t, hb)
        x += t + 0.0015
    ob = cine._mesh_obj(name, bm, M['spines'], col, smooth=False); ob['lm'] = 'furn'
    return ob


def shelf_unit(name, M, col, F, w, d, h, rnd, levels=5, fill=0.85, mat=None, closed_back=False):
    """Open shelving in a local frame (x across, its back at y 0, its front at y -d): a black square-tube frame, the
    shelves, books along most of them, binders and boxes on some. Placed by F."""
    mat = mat or M['iron']; out = []
    for sx in (-w / 2 + 0.015, w / 2 - 0.015):
        for sy in (-0.015, -d + 0.015):
            out.append(box(f'{name}_post{sx:.2f}{sy:.2f}', (0.03, 0.03, h), (sx, sy, h / 2), mat, bev=0.002, collection=col, lm='furn'))
    zs = [0.04 + j * (h - 0.06) / levels for j in range(levels + 1)]
    for j, z in enumerate(zs):
        out.append(box(f'{name}_shelf{j}', (w - 0.02, d - 0.02, 0.018), (0, -d / 2, z), mat, bev=0.002, collection=col, lm='furn'))
        if 0 < j < levels: out.append(box(f'{name}_rail{j}', (w, 0.015, 0.03), (0, -0.01, z + 0.15), mat, bev=0.0015, collection=col, lm='furn'))
    if closed_back: out.append(box(f'{name}_back', (w, 0.012, h), (0, -0.006, h / 2), mat, bev=0, collection=col, lm='furn'))
    for j in range(levels):
        z = zs[j] + 0.009; hmax = min(0.3, zs[j + 1] - zs[j] - 0.05)
        if rnd.random() < 0.2 and j > 0:                                        # binders and boxes
            x = -w / 2 + 0.04
            while x < w / 2 - 0.1:
                if rnd.random() < 0.55:
                    out.append(box(f'{name}_binder{j}_{x:.2f}', (0.065, 0.27, hmax * 0.95), (x + 0.033, -0.16, z + hmax * 0.475), rnd.choice((M['manila'], M['black'], M['mug_red'], M['cabinet'])), bev=0.003, collection=col, lm='furn')); x += 0.068
                else:
                    out.append(box(f'{name}_box{j}_{x:.2f}', (0.3, 0.28, hmax * 0.6), (x + 0.15, -0.16, z + hmax * 0.3), M['paper'], bev=0.004, collection=col, lm='furn')); x += 0.31
        else:
            x0 = -w / 2 + 0.03; x1 = x0 + (w - 0.06) * (fill if rnd.random() < 0.6 else rnd.uniform(0.5, 1.0))
            out.append(_books(f'{name}_books{j}', x0, x1, -0.02, z, hmax, d - 0.05, M, col, rnd))
    return _place_all(out, F)


# ---------------------------------------------------------------- the shell
def shell(M, arch, phantom):
    """The carpet; the back wall: sage, its windows (a long run in the conference room, one in the office), the office's
    sapele boards beyond its window; the left wall (sage); the partition: sage from the door to the back; the view
    outside in the back wall's depth; kerbs; the phantoms: the ceiling, the cut-away front and right."""
    box('subfloor', (W, D, 0.02), (0, 0, -0.035), M['kerb'], bev=0, collection=arch, lm='arch')
    fl = box('floor_suite', (RIGHT - LEFT, BACK - FRONT, 0.03), ((LEFT + RIGHT) / 2, (FRONT + BACK) / 2, -0.015), M['carpet'], bev=0, collection=arch, lm='arch')
    cine.world_uv(fl, 1.0)
    holes = [(WIN_CONF[0], WIN_CONF[1], WIN_SILL, WIN_HEAD), (WIN_OFF[0], WIN_OFF[1], WIN_SILL, WIN_HEAD)]
    _wall_y('back_wall', -W / 2, W / 2, BACK, D / 2, holes, M['sage'], arch)
    # the view outside: a lit print in the wall's depth behind the glass
    for k, (a, b) in enumerate((WIN_CONF, WIN_OFF)):
        o = panel(f'back_outside{k}', b - a, WIN_HEAD - WIN_SILL, ((a + b) / 2, D / 2 - 0.03, (WIN_SILL + WIN_HEAD) / 2), (0, -1, 0), M['outside'], arch, lm=None)
        # closed behind: from the case's back the opening shows a dark cut, not the print's back
        box(f'back_closer{k}', (b - a, 0.012, WIN_HEAD - WIN_SILL), ((a + b) / 2, D / 2 - 0.008, (WIN_SILL + WIN_HEAD) / 2), M['section'], bev=0, collection=arch)
    # the office's sapele beyond its window: boards in four rows over the skirting
    rows = 4; rh = (2.62 - 0.1) / rows
    for r in range(rows):
        z0 = 0.1 + r * rh
        o = box(f'back_board{r}', (SAPELE[1] - SAPELE[0] - 0.012, 0.025, rh - 0.012), ((SAPELE[0] + SAPELE[1]) / 2, BACK - 0.0125, z0 + rh / 2), M['panel'], bev=0.002, collection=arch, lm='arch')
        cine.world_uv(o, 1.0)
    box('back_reveal', (SAPELE[1] - SAPELE[0], 0.03, 0.02), ((SAPELE[0] + SAPELE[1]) / 2, BACK - 0.016, 2.63), M['steel'], bev=0, collection=arch, lm='arch')
    # skirtings
    for k, (a, b) in enumerate(((LEFT, PART_X - PART_T / 2), (PART_X + PART_T / 2, RIGHT))):
        box(f'back_skirting{k}', (b - a, 0.02, 0.1), ((a + b) / 2, BACK - 0.01, 0.05), M['skirting'], bev=0, collection=arch, lm='arch')
    box('left_skirting', (0.02, BACK - FRONT, 0.1), (LEFT + 0.01, (FRONT + BACK) / 2, 0.05), M['skirting'], bev=0, collection=arch, lm='arch')
    w = box('left_wall', (T, D - T, RH), (-W / 2 + T / 2, -T / 2, RH / 2), M['sage'], bev=0, collection=arch, lm='arch'); cine.world_uv(w, 1.0)
    # the partition: sage wall from PART_SOLID to the back, full height; in front of it glass (frames in `windows`)
    # under a sage header
    y0 = PART_SOLID
    w = box('part_wall', (PART_T, BACK - y0, RH), (PART_X, (y0 + BACK) / 2, RH / 2), M['sage'], bev=0, collection=arch, lm='arch'); cine.world_uv(w, 1.0)
    w = box('part_head', (PART_T, PART_SOLID - FRONT, RH - GLASS_HEAD), (PART_X, (FRONT + PART_SOLID) / 2, (RH + GLASS_HEAD) / 2), M['sage'], bev=0, collection=arch, lm='arch'); cine.world_uv(w, 1.0)
    for k, x in enumerate((PART_X - PART_T / 2 - 0.01, PART_X + PART_T / 2 + 0.01)):
        box(f'part_skirting{k}', (0.02, BACK - y0, 0.1), (x, (y0 + BACK) / 2, 0.05), M['skirting'], bev=0, collection=arch, lm='arch')
    # kerbs and phantoms
    box('kerb_front', (W, T, KH), (0, -D / 2 + T / 2, KH / 2), M['kerb'], bev=0.002, collection=arch, lm='arch')
    box('kerb_right', (T, D - 2 * T, KH), (W / 2 - T / 2, 0, KH / 2), M['kerb'], bev=0.002, collection=arch, lm='arch')
    ph = lambda name, size, loc, mat=M['phantom']: box(name, size, loc, mat, bev=0, collection=phantom, bake_only=1)
    ph('ph_ceiling', (W, D, 0.2), (0, 0, RH + 0.1), M['ph_ceiling'])
    ph('ph_front', (W, 0.2, RH - KH), (0, FRONT - 0.3, KH + (RH - KH) / 2))
    ph('ph_right', (0.2, D, RH - KH), (RIGHT + 0.3, 0, KH + (RH - KH) / 2))


# ---------------------------------------------------------------- windows, blinds, the partition's glass
def _blinds_along_x(name, x0, x1, y, z0, z1, ang, M, col):
    """White fabric vertical blinds hung along x at y: 9 cm slats turned `ang` from the wall's plane, on a head rail."""
    bm = bmesh.new(); x = x0 + 0.05
    while x < x1 - 0.04:
        M_ = Matrix.Translation((x, y, (z0 + z1) / 2)) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Diagonal((0.089, 0.002, z1 - z0, 1))
        bmesh.ops.create_cube(bm, size=1.0, matrix=M_); x += 0.083
    o = cine._mesh_obj(name, bm, M['blind'], col, smooth=False); o['lm'] = 'furn'
    rail = box(f'{name}_rail', (x1 - x0, 0.06, 0.05), ((x0 + x1) / 2, y, z1 + 0.03), M['white'], bev=0.003, collection=col, lm='furn')
    return [o, rail]


def windows(M, col):
    """The back wall's windows: aluminium frames with mullions, a sill; the blinds before them, turned near shut so the
    day glows through them in bars. The partition's front: glass in an aluminium frame (its pane left out: it would
    vanish in the case), hung with white blinds on the conference room's side; the door's frame."""
    out = []; yw = BACK + 0.04
    for k, (a, b) in enumerate((WIN_CONF, WIN_OFF)):
        out.append(box(f'win{k}_sill', (b - a + 0.1, 0.22, 0.04), ((a + b) / 2, BACK - 0.06, WIN_SILL), M['white'], bev=0.004, collection=col, lm='furn'))
        n = max(1, round((b - a) / 1.45))
        for j in range(n + 1):
            x = a + (b - a) * j / n
            out.append(_mullion(f'win{k}_mull{j}', (x, yw, WIN_SILL), (x, yw, WIN_HEAD), M, col, s=0.06, d=0.08))
        out.append(_mullion(f'win{k}_head', (a, yw, WIN_HEAD - 0.03), (b, yw, WIN_HEAD - 0.03), M, col, s=0.06, d=0.08))
        out.append(_mullion(f'win{k}_base', (a, yw, WIN_SILL + 0.03), (b, yw, WIN_SILL + 0.03), M, col, s=0.06, d=0.08))
        out += _blinds_along_x(f'win{k}_blinds', a - 0.08, b + 0.08, BACK - 0.16, 0.08, WIN_HEAD + 0.12, math.radians(18), M, col)
    # the partition's glass: a base rail and a head under the sage header, mullions, the door near the front (its glass
    # leaf slid open toward the front, along the office's side); no blinds: the office shows through
    x = PART_X; a, b = PART_DOOR
    for y0, y1 in ((FRONT, a), (b, PART_SOLID)):
        out.append(_mullion(f'part_glass_base{y0:.1f}', (x, y0, 0.03), (x, y1, 0.03), M, col, s=0.06, d=0.1))
    out.append(_mullion('part_glass_head', (x, FRONT, GLASS_HEAD - 0.03), (x, PART_SOLID, GLASS_HEAD - 0.03), M, col, s=0.06, d=0.1))
    for j, y in enumerate((FRONT + 0.02, -3.85, a, b, -0.05, 1.25, PART_SOLID - 0.03)):
        out.append(_mullion(f'part_glass_mull{j}', (x, y, 0.0), (x, y, GLASS_HEAD), M, col, s=0.06 if j in (2, 3) else 0.045, d=0.1))
    for z in (0.04, 2.14):
        out.append(_mullion(f'door_leaf_rail{z:.1f}', (x + 0.1, a - 0.95, z), (x + 0.1, a + 0.02, z), M, col, s=0.04, d=0.04))
    for y in (a - 0.93, a):
        out.append(_mullion(f'door_leaf_stile{y:.2f}', (x + 0.1, y, 0.04), (x + 0.1, y, 2.14), M, col, s=0.04, d=0.04))
    out.append(cyl('door_pull', 0.012, 0.7, (x + 0.15, a - 0.08, 1.05), M['chrome'], seg=10, collection=col, lm='furn'))
    return out


# ---------------------------------------------------------------- the conference room
def navy_chair(name, M, col, at, facing, src=None):
    """One of the aluminium Navy chairs (the model by oyez), its seat's middle at `at`, facing `facing`; the first call
    imports and readies it, the rest copy it (`src`)."""
    if src is None:
        ms = _import('navychair', os.path.join(SK, 'navy_chair_oyez.glb'), col, (0, 0, 0), 0.86, axis='z', ratio=0.06)
        for o in ms:
            for sl in o.material_slots: sl.material = M['navy']
        lo, hi = _bounds(ms); top = []
        for o in ms:
            for v in o.data.vertices:
                p = o.matrix_world @ v.co
                if p.z > lo.z + 0.8 * (hi.z - lo.z): top.append(p)
        back = sum(top, Vector()) / max(len(top), 1); c = (lo + hi) / 2
        a = math.atan2(back.y - c.y, back.x - c.x) - math.pi / 2                 # its back should sit at +y
        _move(ms, Matrix.Rotation(-a, 4, 'Z') @ Matrix.Translation((-c.x, -c.y, 0)))
        if len(ms) > 1:
            bpy.ops.object.select_all(action='DESELECT')
            for o in ms: o.select_set(True)
            bpy.context.view_layer.objects.active = ms[0]; bpy.ops.object.join(); ms = [bpy.context.view_layer.objects.active]
        src = ms[0]; src.name = 'navychair_src'
        cine.bake_ready([src])
        for c_ in list(src.users_collection): c_.objects.unlink(src)
    o = bpy.data.objects.new(name, src.data.copy()); cine.link(o, col); o['lm'] = 'furn'
    o.matrix_world = frame_at(at, facing)
    return o, src


def conference(M, col):
    out = []
    # the table: a thick clear glass top (only its green edge drawn: a pane would vanish in the case) on a brushed
    # steel frame, two trestles of square tube and a beam
    (c, L, Wd) = TABLE; z = TABLE_H; e = 0.019
    for nm, size, loc in (('edge_f', (L, 0.008, e), (c.x, c.y - Wd / 2, z - e / 2)), ('edge_b', (L, 0.008, e), (c.x, c.y + Wd / 2, z - e / 2)),
                          ('edge_l', (0.008, Wd, e), (c.x - L / 2, c.y, z - e / 2)), ('edge_r', (0.008, Wd, e), (c.x + L / 2, c.y, z - e / 2))):
        out.append(box(f'table_{nm}', size, loc, M['glass_edge'], bev=0.001, collection=col, lm='furn'))
    for sx in (-1, 1):
        xl = c.x + sx * (L / 2 - 0.35)
        for sy in (-1, 1):
            out.append(box(f'table_leg{sx}{sy}', (0.05, 0.05, z - e - 0.02), (xl, c.y + sy * (Wd / 2 - 0.12), (z - e - 0.02) / 2), M['steel'], bev=0.004, collection=col, lm='furn'))
        out.append(box(f'table_rail{sx}', (0.05, Wd - 0.2, 0.05), (xl, c.y, z - e - 0.045), M['steel'], bev=0.004, collection=col, lm='furn'))
        out.append(box(f'table_foot{sx}', (0.05, Wd - 0.2, 0.03), (xl, c.y, 0.015), M['steel'], bev=0.004, collection=col, lm='furn'))
    out.append(box('table_beam', (L - 0.7, 0.05, 0.05), (c.x, c.y, z - e - 0.045), M['steel'], bev=0.004, collection=col, lm='furn'))
    src = None
    for nm, (at, f) in CHAIRS.items():
        dx, dy, rz = CHAIR_SKEW.get(nm, (0, 0, 0))
        o, src = navy_chair(f'chair_{nm}', M, col, (at[0] + dx, at[1] + dy), Matrix.Rotation(rz, 2) @ Vector(f), src); out.append(o)
    out += table_top(M, col)
    out += shelving(M, col)
    out += computer_corner(M, col, src)
    out += xray(M, col)
    out += kitchen(M, col)
    out += easel(M, col)
    out += pendant(M, col)
    out += extras(M, col)
    out += sideboard(M, col)
    return out


def _cup(name, M, col, p, kind='paper'):
    """A coffee cup at p: a takeaway paper cup with its lid and sleeve, or a mug (red, white)."""
    out = []
    if kind == 'paper':
        out.append(lathe(f'{name}_cup', [(0.0, 0.0), (0.028, 0.0), (0.04, 0.115), (0.0, 0.115)], M['cup'], loc=p, seg=18, collection=col, lm='furn'))
        out.append(lathe(f'{name}_lid', [(0.0, 0.112), (0.042, 0.112), (0.042, 0.124), (0.03, 0.13), (0.0, 0.13)], M['lid'], loc=p, seg=18, collection=col, lm='furn'))
        out.append(lathe(f'{name}_sleeve', [(0.031, 0.03), (0.037, 0.08)], M['sleeve'], loc=p, seg=18, collection=col, lm='furn'))
    else:
        m = M['mug_red'] if kind == 'red' else M['mug_white']
        out.append(lathe(f'{name}_mug', [(0.0, 0.002), (0.038, 0.0), (0.041, 0.095), (0.036, 0.095), (0.034, 0.01), (0.0, 0.01)], m, loc=p, seg=18, collection=col, lm='furn'))
        out.append(tube(f'{name}_handle', circle(Vector(p) + Vector((0.048, 0, 0.05)), 0.024, (1, 0, 0), (0, 0, 1), n=14, a0=-1.6, a1=1.6), 0.006, m, col, seg=6, lm='furn'))
    return out


def _laptop(name, M, col, F, mat):
    out = [box(f'{name}_base', (0.33, 0.235, 0.022), (0, 0.0, 0.011), mat, bev=0.002, collection=col, lm='furn'),
           box(f'{name}_lid', (0.33, 0.01, 0.23), (0, -0.115, 0.13), mat, rot=(-0.3, 0, 0), bev=0.002, collection=col, lm='furn'),
           panel(f'{name}_screen', 0.29, 0.19, (0, -0.108, 0.135), (0, math.cos(0.3), math.sin(0.3)), M['screen'], col)]
    return _place_all(out, F)


def table_top(M, col):
    """What lies on the table: the patient's files (manila folders, some open), loose sheets, two laptops, coffee cups
    and a red mug, a pen pot."""
    out = []; (c, L, Wd) = TABLE; z = TABLE_H; rnd = random.Random(306)
    for k, (dx, dy, r) in enumerate([(-1.05, 0.25, 0.2), (-0.15, 0.3, -0.3), (0.95, 0.22, 0.12), (-0.6, -0.28, -0.1), (0.55, -0.3, 0.4), (1.25, -0.25, -0.2)]):
        p = (c.x + dx, c.y + dy, z + 0.003 + 0.002 * (k % 2))
        out.append(box(f'file{k}', (0.31, 0.24, 0.005), p, M['manila'], rot=(0, 0, r), bev=0.001, collection=col, lm='furn'))
        if k % 2 == 0:
            out.append(box(f'file{k}_sheet', (0.21, 0.28, 0.002), (p[0] + 0.03, p[1] + 0.02, p[2] + 0.004), M['paper'], rot=(0, 0, r + 0.1), bev=0, collection=col, lm='furn'))
    for k in range(5):
        out.append(box(f'sheet{k}', (0.21, 0.297, 0.0015), (c.x + rnd.uniform(-1.3, 1.3), c.y + rnd.uniform(-0.35, 0.35), z + 0.008), M['paper'], rot=(0, 0, rnd.uniform(-0.6, 0.6)), bev=0, collection=col, lm='furn'))
    for k, (dx, dy, face) in enumerate(((0.45, 0.32, (0, -1)), (-0.55, 0.32, (0, -1)))):       # before the two on the far side
        out += _laptop(f'laptop{k}', M, col, Matrix.Translation((c.x + dx, c.y + dy, z)) @ frame_at((0, 0), (-face[0], -face[1])), M['silver'])
    for k, (dx, dy, kind) in enumerate(((-0.95, 0.42, 'paper'), (0.05, 0.4, 'paper'), (1.3, 0.38, 'white'), (-0.35, -0.42, 'paper'), (0.75, -0.4, 'red'), (1.45, 0.05, 'paper'))):
        out += _cup(f'cup{k}', M, col, (c.x + dx, c.y + dy, z), kind)
    out.append(lathe('penpot', [(0.0, 0.0), (0.035, 0.0), (0.035, 0.1), (0.0, 0.1)], M['steel'], loc=(c.x - 0.2, c.y + 0.05, z), seg=16, collection=col, lm='furn'))
    # notepads, a clipboard, a binder, pens and pencils (Poly Haven), an open textbook, a stack of journals
    out += _import('notepads', os.path.join(PH, 'office_notepads', 'office_notepads_1k.gltf'), col, Vector((c.x + 0.35, c.y - 0.3, z)), 0.3, axis='x', rz=0.5)
    out += _import('clipboard', os.path.join(PH, 'clipboard', 'clipboard_1k.gltf'), col, Vector((c.x - 1.35, c.y - 0.25, z)), 0.32, axis='y', ratio=0.2, rz=-0.3)
    out += _import('binder', os.path.join(PH, 'binder_notebook', 'binder_notebook_1k.gltf'), col, Vector((c.x + 1.15, c.y + 0.3, z)), 0.3, axis='y', ratio=0.15, rz=0.2)
    out += _import('stationery', os.path.join(PH, 'stationery_supplies', 'stationery_supplies_1k.gltf'), col, Vector((c.x - 0.75, c.y + 0.05, z)), 0.22, axis='x', rz=1.2)
    for k, (dx, dy, r) in enumerate(((-0.35, 0.05, 0.3), (0.95, -0.1, -0.4))):
        for sgn in (-1, 1):
            out.append(box(f'openbook{k}{sgn}', (0.19, 0.25, 0.018), (c.x + dx + sgn * 0.095 * math.cos(r), c.y + dy + sgn * 0.095 * math.sin(r), z + 0.009), M['paper'], rot=(0, sgn * 0.06, r), bev=0.002, collection=col, lm='furn'))
    for k in range(4):
        out.append(box(f'journal{k}', (0.21, 0.28, 0.012), (c.x + 1.45, c.y - 0.3, z + 0.006 + 0.013 * k), (M['cabinet'], M['mug_red'], M['manila'], M['paper'])[k], rot=(0, 0, 0.1 * k), bev=0.002, collection=col, lm='furn'))
    for k in range(4):
        out.append(cyl(f'pen{k}', 0.004, 0.14, (c.x - 0.2 + 0.01 * (k - 1.5), c.y + 0.05 + 0.008 * (k % 2), z + 0.1), M['black'] if k % 2 else M['mug_red'], rot=(0.15 * (k - 1.5), 0.1 * (k % 2), 0), seg=6, collection=col, lm='furn'))
    return out


def xray(M, col):
    """The x-ray light box on the left wall (re1monsen's viewer), lit: two chest films on it."""
    y, zc = XRAY; at = Vector((LEFT + 0.06, y, zc))
    out = _import('xray', os.path.join(SK, 'xray_viewer_re1monsen.glb'), col, at, 1.3, axis='x', ground=False)
    if not out: return out
    lo, hi = _bounds(out)
    # it comes thin along y (facing the room along -y): turn it to face +x, flat on the left wall
    if (hi.y - lo.y) < (hi.x - lo.x):
        _move(out, Matrix.Translation(at) @ Matrix.Rotation(-math.pi / 2, 4, 'Z') @ Matrix.Translation(-at))
    lo, hi = _bounds(out)
    _move(out, Matrix.Translation(((LEFT + 0.005) - lo.x, y - (lo.y + hi.y) / 2, 0)))
    return out


def panel_uv(name, w, h, c, facing, mat, col, uv=(0, 0, 1, 1), lm='furn'):
    """A flat face like `panel`, its UVs a window (u0, v0, u1, v1) of the image (one print of an atlas)."""
    ob = panel(name, w, h, c, facing, mat, col, lm=lm)
    u0, v0, u1, v1 = uv
    for l in ob.data.uv_layers['UVMap'].data:
        a, b = l.uv; l.uv = (u0 + a * (u1 - u0), v0 + b * (v1 - v0))
    return ob


def grey_case(name, M, col, y0, y1, h, rnd, shelves):
    """One of the grey metal bookcases on castors (the show's): sheet steel sides, top and back, a plinth, shelves of
    textbooks; built in a local frame (x along the wall, its back at y 0, its front at -d) and set against the left wall
    between y0 and y1, facing the room. Returns its parts and its top's height."""
    out = []; d = SHELF_D; w = y1 - y0; z0 = 0.09; t = 0.022; G = M['grey_case']
    out.append(box(f'{name}_side_l', (t, d, h), (-w / 2 + t / 2, -d / 2, z0 + h / 2), G, bev=0.003, collection=col, lm='furn'))
    out.append(box(f'{name}_side_r', (t, d, h), (w / 2 - t / 2, -d / 2, z0 + h / 2), G, bev=0.003, collection=col, lm='furn'))
    out.append(box(f'{name}_top', (w, d, t), (0, -d / 2, z0 + h - t / 2), G, bev=0.003, collection=col, lm='furn'))
    out.append(box(f'{name}_back', (w - 2 * t, 0.012, h), (0, -0.006, z0 + h / 2), G, bev=0, collection=col, lm='furn'))
    out.append(box(f'{name}_plinth', (w, d - 0.04, 0.05), (0, -d / 2, z0 + 0.025), M['black'], bev=0.002, collection=col, lm='furn'))
    zs = [z0 + 0.05 + j * (h - 0.05 - t) / shelves for j in range(shelves + 1)]
    for j, z in enumerate(zs[:-1]):
        out.append(box(f'{name}_shelf{j}', (w - 2 * t, d - 0.03, 0.02), (0, -d / 2 + 0.01, z + 0.01), G, bev=0.002, collection=col, lm='furn'))
        hmax = min(0.3, zs[j + 1] - z - 0.04); x0 = -w / 2 + t + 0.01
        out.append(_books(f'{name}_books{j}', x0, x0 + (w - 2 * t - 0.02) * rnd.uniform(0.75, 1.0), -0.015, z + 0.02, hmax, d - 0.05, M, col, rnd))
    for sx in (-w / 2 + 0.06, w / 2 - 0.06):
        for sy in (-0.06, -d + 0.06):
            out.append(cyl(f'{name}_castor{sx:.2f}{sy:.2f}', 0.035, 0.03, (sx, sy, 0.04), M['black'], rot=(math.pi / 2, 0, 0), seg=12, collection=col, lm='furn'))
    return _place_all(out, frame_at((LEFT + 0.02, (y0 + y1) / 2), (1, 0))), z0 + h


def shelving(M, col):
    """The library along the left wall, facing the table: the show's grey metal bookcases on castors, two tall ones
    between two low ones, full of textbooks; on the low ones' tops journals, a skull, boxes."""
    out = []; rnd = random.Random(42); x = LEFT + 0.02 + SHELF_D / 2
    for k, ((y0, y1), h, n) in enumerate(LIBRARY):
        parts, top = grey_case(f'gcase{k}', M, col, y0, y1, h, rnd, n); out += parts
        if h < 1.2:                                                              # the low ones: things on top
            yc = (y0 + y1) / 2
            for j in range(4):
                out.append(box(f'gcase{k}_journal{j}', (0.32, 0.24, 0.02), (x, yc - 0.2, top + 0.01 + 0.021 * j), (M['paper'], M['mug_red'], M['cabinet'], M['manila'])[j], rot=(0, 0, 0.08 * j), bev=0.002, collection=col, lm='furn'))
            if k == 0:
                sk = lathe('gcase_skull', [(0.0, 0.0), (0.05, 0.0), (0.07, 0.05), (0.075, 0.1), (0.06, 0.15), (0.0, 0.17)], M['bone'], loc=(x, yc + 0.2, top), seg=16, collection=col, lm='furn')
                sk.scale = (1.25, 1.0, 1.0); out.append(sk)
            else:
                out.append(box(f'gcase{k}_box', (0.3, 0.36, 0.2), (x, yc + 0.18, top + 0.1), M['paper'], bev=0.004, collection=col, lm='furn'))
        else:
            out.append(box(f'gcase{k}_topbox', (0.3, 0.4, 0.18), (x, (y0 + y1) / 2, top + 0.09), M['paper'], bev=0.004, collection=col, lm='furn'))
    return out


def cubes(M, col):
    """The cube bookcase at the front of the left wall: grey, three cubbies across and four high, books, magazine
    files, binders, a box; built along x and turned to face the room."""
    y0, y1 = CUBES; L = y1 - y0; d = 0.36; h = 1.5; n, m = 3, 4; t = 0.022; out = []; rnd = random.Random(17)
    G = M['grey_case']
    for i in range(n + 1):
        x = -L / 2 + i * (L - t) / n + t / 2
        out.append(box(f'cubes_v{i}', (t, d, h), (x, -d / 2, h / 2), G, bev=0.002, collection=col, lm='furn'))
    for j in range(m + 1):
        z = j * (h - t) / m + t / 2
        out.append(box(f'cubes_h{j}', (L, d, t), (0, -d / 2, z), G, bev=0.002, collection=col, lm='furn'))
    out.append(box('cubes_back', (L, 0.01, h), (0, -0.005, h / 2), G, bev=0, collection=col, lm='furn'))
    cw = (L - t) / n; ch = (h - t) / m
    for i in range(n):
        for j in range(m):
            x0 = -L / 2 + t + i * cw; z0 = t + j * ch; r = rnd.random()
            if r < 0.55:
                out.append(_books(f'cubes_books{i}{j}', x0 + 0.01, x0 + cw - 0.03, -0.012, z0, min(0.3, ch - 0.04), d - 0.04, M, col, rnd))
            elif r < 0.8:
                for k in range(3):
                    out.append(box(f'cubes_bind{i}{j}{k}', (0.07, 0.28, ch * 0.8), (x0 + 0.06 + k * 0.075, -0.17, z0 + ch * 0.4), (M['manila'], M['black'], M['cabinet'])[k], bev=0.003, collection=col, lm='furn'))
            elif r < 0.92:
                out.append(box(f'cubes_box{i}{j}', (cw - 0.06, 0.3, ch * 0.7), (x0 + cw / 2 - 0.01, -0.17, z0 + ch * 0.35), M['paper'], bev=0.005, collection=col, lm='furn'))
    out = _place_all(out, frame_at((LEFT, (y0 + y1) / 2), (1, 0)))
    return out


def _glass_top(name, M, col, x0, x1, y0, y1, z=0.74, legs=True):
    """A glass desk top (its green edge drawn: a pane would vanish in the case) on four chrome legs."""
    out = []; e = 0.015
    for nm, size, loc in (('f', (x1 - x0, 0.008, e), ((x0 + x1) / 2, y0, z - e / 2)), ('b', (x1 - x0, 0.008, e), ((x0 + x1) / 2, y1, z - e / 2)),
                          ('l', (0.008, y1 - y0, e), (x0, (y0 + y1) / 2, z - e / 2)), ('r', (0.008, y1 - y0, e), (x1, (y0 + y1) / 2, z - e / 2))):
        out.append(box(f'{name}_edge_{nm}', size, loc, M['glass_edge'], bev=0.001, collection=col, lm='furn'))
    if legs:
        for sx in (x0 + 0.05, x1 - 0.05):
            for sy in (y0 + 0.05, y1 - 0.05):
                out.append(cyl(f'{name}_leg{sx:.2f}{sy:.2f}', 0.016, z - e, (sx, sy, (z - e) / 2), M['chrome'], seg=12, collection=col, lm='furn'))
    return out


def computer_corner(M, col, chair_src):
    """The back right corner: a narrow glass return along the partition's sage stretch with the
    computer near the back (the monitor facing its chair, keyboard, mouse, the desk lamp), two framed black-and-white
    photographs over it; the main glass desk across its front end, out from the partition (papers, files, CT films, a
    laptop, a phone, a mug), two Navy chairs before it; the free-standing black shelving at right angles to the windows
    (open both sides: books, binders, boxes, a plant on top); the chrome coat rack by the glass near the door."""
    out = []; z = 0.74; xw = PART_X - PART_T / 2
    (rx0, ry0, ry1), (dx0, dy0, dy1) = RETURN, MAIN_DESK
    out += _glass_top('creturn', M, col, rx0, xw - 0.02, ry0, ry1)
    out += _glass_top('cdesk', M, col, dx0, xw - 0.02, dy0, dy1)
    # the computer on the return, near the back: the monitor faces the chair (-x)
    my = ry1 - 0.75
    F = Matrix.Translation((xw - 0.22, my, z)) @ frame_at((0, 0), (-1, 0))
    parts = [box('cmon_foot', (0.24, 0.18, 0.012), (0, 0.03, 0.006), M['plastic'], bev=0.002, collection=col, lm='furn'),
             box('cmon_neck', (0.05, 0.03, 0.28), (0, 0.05, 0.15), M['plastic'], bev=0.002, collection=col, lm='furn'),
             box('cmon_body', (0.52, 0.05, 0.35), (0, 0.02, 0.39), M['plastic'], bev=0.004, collection=col, lm='furn'),
             panel('cmon_screen', 0.48, 0.3, (0, -0.006, 0.395), (0, -1, 0), M['monitor'], col)]
    out += _place_all(parts, F)
    out.append(box('ckeyboard', (0.15, 0.44, 0.02), (rx0 + 0.16, my, z + 0.01), M['plastic'], bev=0.003, collection=col, lm='furn'))
    out.append(box('cmouse', (0.1, 0.06, 0.03), (rx0 + 0.16, my - 0.32, z + 0.015), M['plastic'], bev=0.01, collection=col, lm='furn'))
    out.append(box('ctower', (0.2, 0.45, 0.45), (xw - 0.2, my + 0.1, 0.225), M['plastic'], bev=0.006, collection=col, lm='furn'))
    out += _import('clamp', os.path.join(PH, 'desk_lamp_arm_01', 'desk_lamp_arm_01_1k.gltf'), col, Vector((xw - 0.15, ry1 - 0.2, z)), 0.45, axis='z', ratio=0.12, rz=math.radians(-110))
    out += _cup('cmug', M, col, (rx0 + 0.15, ry0 + 0.4, z), 'white')
    for k in range(3):
        out.append(box(f'crpaper{k}', (0.21, 0.297, 0.002), (rx0 + 0.3, ry0 + 0.55 + 0.03 * k, z + 0.002 + 0.002 * k), M['paper'], rot=(0, 0, 0.3 - 0.2 * k), bev=0, collection=col, lm='furn'))
    out += _import('cchair', os.path.join(SK, 'mesh_chair_guillaumecrz.glb'), col, Vector((rx0 - 0.5, my, 0.0)), 1.08, axis='z', ratio=0.025, rz=math.radians(CHAIR_RZ - 90))
    # the two photographs on the partition over the return
    for k, y in enumerate((ry1 - 0.55, ry1 - 1.3)):
        out.append(box(f'cphoto{k}_frame', (0.025, 0.5, 0.4), (xw - 0.0125, y, 1.66), M['frame'], bev=0.003, collection=col, lm='furn'))
        out.append(panel_uv(f'cphoto{k}', 0.44, 0.34, (xw - 0.027, y, 1.66), (-1, 0, 0), M['photos'], col, uv=(k * 0.5, 0.5, k * 0.5 + 0.5, 1.0)))
    # on the main desk: files, sheets, CT films, a laptop, the phone, a pen pot, a coffee cup
    cx = (dx0 + xw) / 2; cy = (dy0 + dy1) / 2
    for k in range(3):
        out.append(box(f'cdfile{k}', (0.31, 0.24, 0.005), (dx0 + 0.3 + 0.05 * k, cy - 0.05 + 0.04 * k, z + 0.003 + 0.005 * k), M['manila'], rot=(0, 0, 0.25 - 0.2 * k), bev=0.001, collection=col, lm='furn'))
    for k in range(2):
        out.append(box(f'cdfilm{k}', (0.43, 0.36, 0.002), (cx + 0.1 + 0.06 * k, cy + 0.05, z + 0.002 + 0.002 * k), M['film'], rot=(0, 0, 0.15 - 0.25 * k), bev=0, collection=col, lm='furn'))
    out += _laptop('cdlaptop', M, col, Matrix.Translation((xw - 0.45, cy - 0.05, z)) @ frame_at((0, 0), (0, 1)), M['silver'])
    out += _import('cphone', os.path.join(SK, 'office_phone_maxdragon.glb'), col, Vector((dx0 + 0.25, dy1 - 0.15, z)), 0.2, axis='x', rz=math.radians(15))
    out.append(lathe('cpenpot', [(0.0, 0.0), (0.035, 0.0), (0.035, 0.1), (0.0, 0.1)], M['steel'], loc=(dx0 + 0.55, dy1 - 0.12, z), seg=16, collection=col, lm='furn'))
    out += _cup('cdcup', M, col, (cx - 0.1, dy0 + 0.15, z), 'paper')
    for k, x in enumerate((dx0 + 0.5, xw - 0.6)):
        o, _ = navy_chair(f'chair_desk{k}', M, col, (x, dy0 - 0.45), Vector((0.1 * (k - 0.5), 1.0)).normalized(), chair_src); out.append(o)
    # the free-standing shelving: two open units end to end at right angles to the windows, open both sides
    sx, sy0, sy1 = DIVIDER; rnd = random.Random(23); n = 2; L = (sy1 - sy0) / n
    for k in range(n):
        yc = sy0 + L * (k + 0.5)
        out += shelf_unit(f'divider{k}', M, col, frame_at((sx + 0.22, yc), (-1, 0)), L - 0.02, 0.44, 1.95, rnd, levels=5, fill=0.8)
    out += _import('divider_plant', os.path.join(PH, 'potted_plant_04', 'potted_plant_04_1k.gltf'), col, Vector((sx, sy1 - 0.4, 1.95)), 0.32, axis='z', ratio=0.3)
    out.append(box('divider_box', (0.32, 0.36, 0.2), (sx, sy0 + 0.6, 1.95 + 0.1), M['paper'], bev=0.004, collection=col, lm='furn'))
    rack = _import('coatrack', os.path.join(SK, 'coat_rack_whostea.glb'), col, Vector((xw - 0.35, -1.0, 0.0)), 1.78, axis='z', ratio=0.4)
    for o in rack:
        for sl in o.material_slots: sl.material = M['chrome']
    out += rack
    return out


def sideboard(M, col):
    """Under the windows between the kitchenette and the shelving: a low white sideboard on steel legs (sliding doors),
    journals, binders, a fruit bowl, a radio, a plant on it; the drum floor lamp beside it."""
    out = []; x0, x1 = SIDEBOARD; d = 0.45; yb = BACK - 0.28; h = 0.62
    out.append(box('sideboard_body', (x1 - x0, d, 0.46), ((x0 + x1) / 2, yb - d / 2, 0.16 + 0.23), M['cabinet'], bev=0.004, collection=col, lm='furn'))
    for sx in (x0 + 0.06, x1 - 0.06):
        for sy in (yb - 0.06, yb - d + 0.06):
            out.append(box(f'sideboard_leg{sx:.1f}{sy:.1f}', (0.025, 0.025, 0.16), (sx, sy, 0.08), M['steel'], bev=0.002, collection=col, lm='furn'))
    for k in range(2):
        out.append(box(f'sideboard_pull{k}', (0.02, 0.012, 0.16), ((x0 + x1) / 2 + (k - 0.5) * 0.3, yb - d - 0.004, 0.42), M['steel'], bev=0.002, collection=col, lm='furn'))
    for k in range(5):
        out.append(box(f'sideboard_journal{k}', (0.24, 0.32, 0.018), (x0 + 0.3, yb - d / 2, h + 0.009 + 0.019 * k), (M['paper'], M['mug_red'], M['manila'], M['cabinet'], M['paper'])[k], rot=(0, 0, 0.06 * k), bev=0.002, collection=col, lm='furn'))
    for k in range(5):
        out.append(box(f'sideboard_binder{k}', (0.065, 0.28, 0.31), (x0 + 0.65 + k * 0.07, yb - d / 2, h + 0.155), (M['black'], M['manila'], M['black'], M['mug_red'], M['cabinet'])[k], bev=0.003, collection=col, lm='furn'))
    bw = lathe('sideboard_bowl', [(0.0, 0.0), (0.06, 0.0), (0.15, 0.07), (0.14, 0.075), (0.0, 0.02)], M['steel'], loc=(x1 - 0.55, yb - d / 2, h), seg=24, collection=col, lm='furn'); out.append(bw)
    rnd = random.Random(4)
    for k in range(6):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=0.038)
        o = cine._mesh_obj(f'sideboard_fruit{k}', bm, (M['mug_red'], M['ply'], M['leaf'] if 'leaf' in M else M['ply'])[k % 3], col)
        o.location = (x1 - 0.55 + rnd.uniform(-0.07, 0.07), yb - d / 2 + rnd.uniform(-0.07, 0.07), h + 0.05 + 0.03 * (k // 3)); o['lm'] = 'furn'; out.append(o)
    out.append(box('sideboard_radio', (0.28, 0.12, 0.16), (x1 - 0.2, yb - d / 2, h + 0.08), M['black'], bev=0.01, collection=col, lm='furn'))
    out += _import('sideboard_plant', os.path.join(PH, 'potted_plant_04', 'potted_plant_04_1k.gltf'), col, Vector((x0 + 0.95, yb - d / 2, h)), 0.3, axis='z', ratio=0.3)
    out += _import('drumlamp', os.path.join(SK, 'drum_lamp_alpaca.glb'), col, Vector((x1 + 0.35, BACK - 0.55, 0.0)), 1.65, axis='z', ratio=0.12)
    return out


def kitchen(M, col):
    """The kitchenette in the back left corner: an L of white base cabinets (drawers along the back wall, doors along the
    left) under a dark counter; the sink and its tap; the chimney hood over the back run; glass-fronted upper cabinets
    on the left wall; the microwave, the coffee maker, the mugs, the paper towels; a steel trolley before it; the pedal
    bin at its end."""
    out = []; d = 0.62; xa0, xa1 = LEFT, KIT_X; ya0 = BACK - d; yl0 = KIT_Y
    B = lambda n, size, loc, mat, **kw: out.append(box(f'kit_{n}', size, loc, mat, collection=col, lm='furn', **kw)) or out[-1]
    # the back run (along x), the left run (along y)
    B('base_a', (xa1 - xa0, d - 0.02, 0.82), ((xa0 + xa1) / 2, BACK - d / 2 + 0.01, 0.51), M['cabinet'], bev=0.003)
    B('base_l', (d - 0.02, ya0 - yl0, 0.82), (LEFT + d / 2 - 0.01, (yl0 + ya0) / 2, 0.51), M['cabinet'], bev=0.003)
    B('plinth_a', (xa1 - xa0, d - 0.1, 0.1), ((xa0 + xa1) / 2, BACK - d / 2 + 0.04, 0.05), M['black'], bev=0)
    B('plinth_l', (d - 0.1, ya0 - yl0, 0.1), (LEFT + d / 2 - 0.04, (yl0 + ya0) / 2, 0.05), M['black'], bev=0)
    B('counter_a', (xa1 - xa0 + 0.02, d + 0.02, 0.04), ((xa0 + xa1) / 2, BACK - d / 2, 0.94), M['counter'], bev=0.003)
    B('counter_l', (d + 0.02, ya0 - yl0, 0.04), (LEFT + d / 2, (yl0 + ya0) / 2, 0.94), M['counter'], bev=0.003)
    n = 4; w = (xa1 - xa0 - d) / n
    for k in range(n):                                                           # drawers along the back run
        xc = xa0 + d + w * (k + 0.5)
        for j, (zc, hh) in enumerate(((0.79, 0.2), (0.54, 0.26), (0.26, 0.26))):
            B(f'drawer{k}{j}', (w - 0.012, 0.018, hh), (xc, ya0 - 0.004, zc), M['cabinet'], bev=0.003)
            B(f'dpull{k}{j}', (0.14, 0.02, 0.012), (xc, ya0 - 0.018, zc + hh / 2 - 0.04), M['steel'], bev=0.002)
    m = max(1, round((ya0 - yl0) / 0.5)); wl = (ya0 - yl0) / m
    for k in range(m):                                                           # doors along the left run
        yc = yl0 + wl * (k + 0.5)
        B(f'ldoor{k}', (0.018, wl - 0.012, 0.74), (LEFT + d + 0.004, yc, 0.52), M['cabinet'], bev=0.003)
        B(f'lpull{k}', (0.02, 0.012, 0.14), (LEFT + d + 0.018, yc + wl / 2 - 0.05, 0.8), M['steel'], bev=0.002)
    # the sink in the back run, its tap
    sx = xa0 + d + w * 1.5
    B('sink', (0.5, 0.38, 0.012), (sx, BACK - d / 2, 0.962), M['steel'], bev=0.003)
    B('sink_well', (0.44, 0.32, 0.01), (sx, BACK - d / 2, 0.958), M['black'], bev=0)
    out.append(tube('kit_tap', [(sx, BACK - 0.08, 0.96), (sx, BACK - 0.08, 1.24), (sx, BACK - 0.2, 1.3), (sx, BACK - 0.3, 1.2)], 0.012, M['chrome'], col, seg=10, lm='furn'))
    # the hood over the back run, against the wall
    hood = _import('kit_hood', os.path.join(SK, 'range_hood_govindu94.glb'), col, Vector((xa0 + d + w * 3.0, BACK - 0.26, 1.55)), 0.9, axis='x', ground=True, rz=math.radians(HOOD_RZ))
    for o in hood:                                                               # brushed stainless, as on the set
        for sl in o.material_slots:
            if sl.material and 'metal' in sl.material.name.lower(): sl.material = M['steel']
    out += hood
    # the glass-fronted upper cabinets on the left wall over the left run
    for k in range(2):
        yc = yl0 + 0.05 + (ya0 - yl0 - 0.1) * (k + 0.5) / 2; wl2 = (ya0 - yl0 - 0.1) / 2 - 0.02
        B(f'upper{k}', (0.34, wl2, 0.62), (LEFT + 0.17, yc, 1.84), M['steel'], bev=0.004)
        B(f'upper_glass{k}', (0.01, wl2 - 0.08, 0.52), (LEFT + 0.345, yc, 1.84), M['glass_edge'], bev=0)
        for j in range(3):
            out += _cup(f'kit_umug{k}{j}', M, col, (LEFT + 0.2, yc - 0.12 + 0.12 * j, 1.66), 'white' if j % 2 else 'red')
    # on the counters: the microwave (left run), the coffee maker (back run, by the corner), mugs, towels, a tin
    out += _import('kit_micro', os.path.join(SK, 'microwave_mariasavels.glb'), col, Vector((LEFT + 0.32, ya0 - 0.42, 0.96)), 0.5, axis='y', ratio=0.25, rz=math.radians(MICRO_RZ))
    out += _import('kit_coffee', os.path.join(SK, 'coffee_maker_ryan_nein.glb'), col, Vector((xa0 + d + 0.25, BACK - 0.3, 0.96)), 0.36, axis='z', ratio=0.4, rz=math.radians(COFFEE_RZ))
    for k in range(3): out += _cup(f'kit_mug{k}', M, col, (xa0 + d + 0.6 + k * 0.13, BACK - 0.45, 0.96), 'white' if k % 2 else 'red')
    out.append(cyl('kit_towels', 0.06, 0.26, (xa1 - 0.25, BACK - 0.2, 1.09), M['paper'], seg=16, collection=col, lm='furn'))
    out.append(lathe('kit_tin', [(0.0, 0.0), (0.06, 0.0), (0.06, 0.16), (0.0, 0.16)], M['mug_red'], loc=(xa1 - 0.5, BACK - 0.22, 0.96), seg=16, collection=col, lm='furn'))
    # the steel trolley before it: two trays on posts, castors, boxes and a stack of paper cups on it
    tx_, ty_ = -5.0, 3.5
    for z in (0.18, 0.78):
        B(f'trolley_tray{z:.1f}', (0.7, 0.45, 0.025), (tx_, ty_, z), M['steel'], bev=0.003)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B(f'trolley_post{sx}{sy}', (0.025, 0.025, 0.8), (tx_ + sx * 0.33, ty_ + sy * 0.2, 0.47), M['steel'], bev=0.002)
            out.append(cyl(f'kit_trolley_castor{sx}{sy}', 0.035, 0.025, (tx_ + sx * 0.33, ty_ + sy * 0.2, 0.04), M['black'], rot=(math.pi / 2, 0, 0), seg=12, collection=col, lm='furn'))
    B('trolley_box', (0.32, 0.26, 0.18), (tx_ - 0.15, ty_, 0.88), M['paper'], bev=0.004)
    out.append(lathe('kit_cups', [(0.0, 0.0), (0.03, 0.0), (0.04, 0.22), (0.0, 0.22)], M['cup'], loc=(tx_ + 0.2, ty_, 0.79), seg=14, collection=col, lm='furn'))
    B('trolley_binders', (0.3, 0.28, 0.1), (tx_, ty_, 0.24), M['manila'], bev=0.003)
    # the pedal bin past the back run's end
    bx = KIT_X + 0.3
    out.append(lathe('kit_bin', [(0.0, 0.0), (0.15, 0.0), (0.15, 0.6), (0.0, 0.6)], M['steel'], loc=(bx, BACK - 0.3, 0.0), seg=24, collection=col, lm='furn'))
    out.append(lathe('kit_bin_lid', [(0.0, 0.6), (0.152, 0.6), (0.14, 0.64), (0.0, 0.645)], M['black'], loc=(bx, BACK - 0.3, 0.0), seg=24, collection=col, lm='furn'))
    B('bin_pedal', (0.1, 0.06, 0.02), (bx, BACK - 0.48, 0.03), M['black'], bev=0.003)
    return out


def extras(M, col):
    """More of the room: the Wassily chair by the partition's front, bamboo palms in white pots, the drum floor lamp,
    the wall clock, two spare Navy chairs against the left wall."""
    out = []
    out += _import('wassily', os.path.join(SK, 'wassily_renderedbyzhai.glb'), col, Vector((0.95, -3.45, 0.0)), 0.73, axis='z', ratio=0.4, rz=math.radians(WASSILY_RZ))
    for k, (p, hgt) in enumerate(((Vector((-5.85, -4.5)), 1.9), (Vector((-0.45, BACK - 0.6)), 1.7), (Vector((PART_X + 0.75, 2.4)), 1.6))):
        out += _import(f'palm{k}', os.path.join(SK, 'bamboo_palm_plantcatalog.glb'), col, Vector((p.x, p.y, 0.0)), hgt, axis='z', ratio=0.35, rz=k * 1.3)
    # the wall clock on the left wall
    c = Vector((LEFT + 0.03, -1.65, 2.45))
    out.append(cyl('clock_rim', 0.17, 0.05, (c.x, c.y, c.z), M['iron'], rot=(0, math.pi / 2, 0), seg=32, collection=col, lm='furn'))
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); n = 32
    vs = [bm.verts.new((c.x + 0.027, c.y + 0.15 * math.cos(2 * math.pi * k / n), c.z + 0.15 * math.sin(2 * math.pi * k / n))) for k in range(n)]
    f = bm.faces.new(vs)
    for l in f.loops: l[uvl].uv = (0.5 + (l.vert.co.y - c.y) / 0.3, 0.5 + (l.vert.co.z - c.z) / 0.3)
    if f.normal.x < 0: f.normal_flip()
    o = cine._mesh_obj('clock_face', bm, M['clock'], col, smooth=False); o['lm'] = 'furn'; out.append(o)
    for k, (ln, ang) in enumerate(((0.07, 2.1), (0.11, 0.3))):
        out.append(box(f'clock_hand{k}', (0.004, 0.008, ln), (c.x + 0.032, c.y + math.sin(ang) * ln / 2, c.z + math.cos(ang) * ln / 2), M['black'], rot=(-ang, 0, 0), bev=0, collection=col, lm='furn'))
    return out


def easel(M, col):
    """The whiteboard on its chrome easel, facing the table: two front legs and a back leg on castors, the board tilted
    back a little, the marker tray. The board's face is drawn live (role screen): the case's notes in House's hand."""
    out = []; at, f = BOARD; F = frame_at(at, f)
    tilt = math.radians(8); bw, bh, bz = BOARD_W, BOARD_H, BOARD_Z
    top = Vector((0, 0.05, bz + bh + 0.08))
    for sx in (-1, 1):
        a = Vector((sx * 0.58, -0.12, 0.04)); b = Vector((sx * 0.56, 0.02, bz + bh + 0.05))
        out.append(tube(f'easel_leg{sx}', [a, b], 0.013, M['chrome'], col, seg=10, lm='furn'))
        out.append(cyl(f'easel_castor{sx}', 0.025, 0.02, (a.x, a.y, 0.025), M['black'], rot=(0, math.pi / 2, 0), seg=10, collection=col, lm='furn'))
    out.append(tube('easel_back', [Vector((0, 0.62, 0.04)), top], 0.013, M['chrome'], col, seg=10, lm='furn'))
    out.append(tube('easel_cross', [Vector((-0.57, -0.07, 0.5)), Vector((0.57, -0.07, 0.5))], 0.01, M['chrome'], col, seg=8, lm='furn'))
    _place_all(out, F)
    R_ = Matrix.Translation((0, -0.04, bz + bh / 2)) @ Matrix.Rotation(-tilt, 4, 'X')
    frame = [box('easel_frame_t', (bw + 0.04, 0.025, 0.03), (0, 0, bh / 2 + 0.015), M['alu'], bev=0.003, collection=col, lm='furn'),
             box('easel_frame_b', (bw + 0.04, 0.025, 0.03), (0, 0, -bh / 2 - 0.015), M['alu'], bev=0.003, collection=col, lm='furn'),
             box('easel_frame_l', (0.03, 0.025, bh), (-bw / 2 - 0.015, 0, 0), M['alu'], bev=0.003, collection=col, lm='furn'),
             box('easel_frame_r', (0.03, 0.025, bh), (bw / 2 + 0.015, 0, 0), M['alu'], bev=0.003, collection=col, lm='furn'),
             box('easel_board_back', (bw, 0.012, bh), (0, 0.006, 0), M['steel'], bev=0, collection=col, lm='furn'),
             box('easel_tray', (bw * 0.8, 0.07, 0.02), (0, -0.04, -bh / 2 - 0.04), M['alu'], bev=0.003, collection=col, lm='furn')]
    for k, (dx, m) in enumerate(((-0.2, M['black']), (-0.12, M['mug_red']), (0.0, M['black']))):
        frame.append(cyl(f'easel_marker{k}', 0.008, 0.13, (dx, -0.045, -bh / 2 - 0.022), m, rot=(0, math.pi / 2, 0), seg=8, collection=col, lm='furn'))
    face = panel('board_face', bw, bh, (0, -0.002, 0), (0, -1, 0), M['board'], col, lm=None)
    face['role'] = 'screen'; face['q'] = 0
    bpy.context.view_layer.update()
    for o in frame + [face]: o.matrix_basis = F @ R_ @ o.matrix_basis
    return out + frame + [face]


def board_frame():
    """The board's face: its centre, its across and up axes, its facing (world, true metres): for the writing hand."""
    at, f = BOARD; tilt = math.radians(8)
    G = frame_at(at, f) @ Matrix.Translation((0, -0.04, BOARD_Z + BOARD_H / 2)) @ Matrix.Rotation(-tilt, 4, 'X')
    c = (G @ Vector((0, -0.002, 0, 1))).xyz
    R3 = G.to_3x3()
    return c, (R3 @ Vector((1, 0, 0))).normalized(), (R3 @ Vector((0, 0, 1))).normalized(), (R3 @ Vector((0, -1, 0))).normalized()


def pendant(M, col):
    """The saucer pendant over the table (a Nelson bubble lamp): a flattened white sphere on its cord."""
    p, zb = PENDANT; out = []
    prof = [(0.0, 0.0)] + [(0.31 * math.sin(math.pi * k / 12) ** 0.85, 0.2 * (1 - math.cos(math.pi * k / 12)) / 2) for k in range(1, 12)] + [(0.0, 0.2)]
    out.append(lathe('pendant_saucer', prof, M['saucer'], loc=(p.x, p.y, zb), seg=32, collection=col, lm='furn'))
    out.append(cyl('pendant_cord', 0.004, RH - zb - 0.2, (p.x, p.y, (RH + zb + 0.2) / 2), M['black'], seg=6, collection=col, lm='furn'))
    out.append(cyl('pendant_canopy', 0.06, 0.03, (p.x, p.y, RH - 0.015), M['white'], seg=16, collection=col, lm='furn'))
    return out


# ---------------------------------------------------------------- House's office
def office(M, col):
    out = []
    out += desk(M, col)
    # the glass side table under the window: the globe on its stand, the brass scale, a Magic 8 ball, a stack of books
    c, L, Dp = SIDE_TABLE; z = 0.62; e = 0.012
    for nm, size, loc in (('f', (L, 0.008, e), (c.x, c.y - Dp / 2, z)), ('b', (L, 0.008, e), (c.x, c.y + Dp / 2, z)),
                          ('l', (0.008, Dp, e), (c.x - L / 2, c.y, z)), ('r', (0.008, Dp, e), (c.x + L / 2, c.y, z))):
        out.append(box(f'side_edge_{nm}', size, loc, M['glass_edge'], bev=0.001, collection=col, lm='furn'))
    for sx in (-1, 1):
        out.append(box(f'side_leg{sx}', (0.03, Dp - 0.04, 0.03), (c.x + sx * (L / 2 - 0.05), c.y, 0.015), M['chrome'], bev=0.002, collection=col, lm='furn'))
        out.append(box(f'side_post{sx}', (0.03, 0.03, z), (c.x + sx * (L / 2 - 0.05), c.y, z / 2), M['chrome'], bev=0.002, collection=col, lm='furn'))
    g = Vector((c.x - 0.35, c.y, z + 0.006))
    out.append(cyl('globe_foot', 0.08, 0.02, (g.x, g.y, g.z + 0.01), M['brass'], seg=16, collection=col, lm='furn'))
    out.append(cyl('globe_stem', 0.01, 0.16, (g.x, g.y, g.z + 0.09), M['brass'], seg=8, collection=col, lm='furn'))
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=0.15)
    o = cine._mesh_obj('globe', bm, M['globe'], col); o.location = (g.x, g.y, g.z + 0.32); o['lm'] = 'furn'; out.append(o)
    out.append(tube('globe_meridian', circle(Vector((g.x, g.y, g.z + 0.32)), 0.165, (1, 0, 0), (0, 0, 1), n=24, a0=-2.2, a1=2.2), 0.006, M['brass'], col, seg=6, lm='furn'))
    s = Vector((c.x + 0.3, c.y, z + 0.006))
    out.append(cyl('scale_base', 0.07, 0.03, (s.x, s.y, s.z + 0.015), M['walnut'], seg=14, collection=col, lm='furn'))
    out.append(cyl('scale_post', 0.008, 0.3, (s.x, s.y, s.z + 0.18), M['brass'], seg=8, collection=col, lm='furn'))
    out.append(box('scale_beam', (0.3, 0.012, 0.012), (s.x, s.y, s.z + 0.33), M['brass'], bev=0.002, collection=col, lm='furn'))
    for sx in (-1, 1):
        out.append(lathe(f'scale_pan{sx}', [(0.0, 0.0), (0.06, 0.02), (0.065, 0.025), (0.0, 0.01)], M['brass'], loc=(s.x + sx * 0.15, s.y, s.z + 0.2), seg=16, collection=col, lm='furn'))
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=0.05)
    o = cine._mesh_obj('magic8', bm, M['black'], col); o.location = (c.x + 0.58, c.y - 0.08, z + 0.056); o['lm'] = 'furn'; out.append(o)
    rnd = random.Random(5)
    b = _books('side_books', c.x - 0.05, c.x + 0.1, c.y + Dp / 2 - 0.04, z + 0.006, 0.24, 0.3, M, col, rnd); out.append(b)
    # the brown leather chair by the sapele (Poly Haven's mid-century lounge chair), the paper lamp
    at, f = BROWN_CHAIR
    out += _import('brownchair', os.path.join(PH, 'mid_century_lounge_chair', 'mid_century_lounge_chair_1k.gltf'), col, Vector((at.x, at.y, 0.0)), 0.92, axis='z',
                   rz=math.atan2(f.y, f.x) - math.atan2(-1.0, 0.0))
    rnd = random.Random(11); prof = [(0.0, 0.32)]
    for k in range(16): prof.append((0.13 + 0.035 * math.sin(k * 1.7) + rnd.uniform(-0.02, 0.02), 0.32 + k * 1.28 / 15))
    prof.append((0.0, 1.6))
    out.append(lathe('paper_lamp', prof, M['paper_lamp'], loc=(PAPER_LAMP.x, PAPER_LAMP.y, 0), seg=14, collection=col, lm='furn'))
    out.append(cyl('paper_lamp_foot', 0.12, 0.02, (PAPER_LAMP.x, PAPER_LAMP.y, 0.01), M['black'], seg=16, collection=col, lm='furn'))
    out.append(cyl('paper_lamp_stem', 0.008, 0.32, (PAPER_LAMP.x, PAPER_LAMP.y, 0.16), M['black'], seg=8, collection=col, lm='furn'))
    # the two yellow plywood guest chairs before the desk
    for k, gp in enumerate(GUESTS):
        F = frame_at(gp, (0.12 * (k - 0.5), 1.0))
        parts = [box(f'guest{k}_seat', (0.44, 0.42, 0.02), (0, 0, 0.45), M['ply'], bev=0.003, collection=col, lm='furn'),
                 box(f'guest{k}_back', (0.42, 0.02, 0.26), (0, 0.2, 0.72), M['ply'], bev=0.003, collection=col, lm='furn')]
        for sx in (-1, 1):
            for sy in (-1, 1):
                parts.append(box(f'guest{k}_leg{sx}{sy}', (0.022, 0.022, 0.44 if sy < 0 else 0.86), (sx * 0.19, sy * 0.18, 0.22 if sy < 0 else 0.43), M['steel'], bev=0.003, collection=col, lm='furn'))
        out += _place_all(parts, F)
    # the white Eames lounge and ottoman (offshoreclipping's model), its leather made white
    at, f = EAMES
    # (the model sets the ottoman off the chair's front toward -x -y: the chair faces that way; sized by its height)
    ms = _import('eames', os.path.join(SK, 'eames_lounge_offshoreclipping.glb'), col, Vector((at.x, at.y, 0.0)), 0.84, axis='z', ratio=0.18,
                 rz=math.atan2(f.y, f.x) - math.atan2(-1.0, -1.0))
    for o in ms:
        for sl in o.material_slots:
            if sl.material and 'pillow' in sl.material.name.lower(): sl.material = M['white_leather']
    out += ms
    out.append(lathe('office_bin', [(0.0, 0.0), (0.13, 0.0), (0.15, 0.45), (0.0, 0.45)], M['steel'], loc=(3.55, 2.4, 0.0), seg=20, collection=col, lm='furn'))
    return out


def desk(M, col):
    """House's desk: a glass top (its edge drawn) on chrome legs, facing the front; on it the laptop, the red and white
    ball, the desk lamp, CT films, a pen pot, the phone; the black mesh chair behind it."""
    out = []; c, L, Dp = DESK; z = DESK_H; e = 0.015
    for nm, size, loc in (('edge_f', (L, 0.008, e), (c.x, c.y - Dp / 2, z - e / 2)), ('edge_b', (L, 0.008, e), (c.x, c.y + Dp / 2, z - e / 2)),
                          ('edge_l', (0.008, Dp, e), (c.x - L / 2, c.y, z - e / 2)), ('edge_r', (0.008, Dp, e), (c.x + L / 2, c.y, z - e / 2))):
        out.append(box(f'desk_{nm}', size, loc, M['glass_edge'], bev=0.001, collection=col, lm='furn'))
    for sx in (-1, 1):
        for sy in (-1, 1):
            out.append(cyl(f'desk_leg{sx}{sy}', 0.018, z - e, (c.x + sx * (L / 2 - 0.08), c.y + sy * (Dp / 2 - 0.08), (z - e) / 2), M['chrome'], seg=12, collection=col, lm='furn'))
        out.append(box(f'desk_rail{sx}', (0.03, Dp - 0.16, 0.03), (c.x + sx * (L / 2 - 0.08), c.y, z - e - 0.02), M['chrome'], bev=0.003, collection=col, lm='furn'))
    out.append(box('desk_rail_back', (L - 0.16, 0.03, 0.03), (c.x, c.y + Dp / 2 - 0.08, z - e - 0.02), M['chrome'], bev=0.003, collection=col, lm='furn'))
    out += _laptop('desk_laptop', M, col, Matrix.Translation((c.x - 0.1, c.y + 0.08, z)) @ frame_at((0, 0), (0, 1)), M['laptop'])
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=0.085, calc_uvs=True)
    ball = cine._mesh_obj('desk_ball', bm, M['ball'], col); ball.location = (BALL.x, BALL.y, z + 0.085); ball['lm'] = 'furn'
    if ball.data.uv_layers: ball.data.uv_layers[0].name = 'UVMap'
    out.append(ball)
    for k in range(3):
        out.append(box(f'desk_film{k}', (0.36, 0.43, 0.002), (c.x - 0.5 + 0.08 * k, c.y - 0.05 + 0.04 * k, z + 0.002 + 0.002 * k), M['film'], rot=(0, 0, 0.2 - 0.18 * k), bev=0, collection=col, lm='furn'))
    out.append(lathe('desk_penpot', [(0.0, 0.0), (0.035, 0.0), (0.035, 0.1), (0.0, 0.1)], M['walnut'], loc=(c.x - 0.72, c.y + 0.25, z), seg=16, collection=col, lm='furn'))
    out.append(box('desk_phone', (0.2, 0.18, 0.06), (c.x + 0.62, c.y + 0.22, z + 0.03), M['black'], rot=(0, 0, -0.2), bev=0.008, collection=col, lm='furn'))
    out += _import('desk_lamp', os.path.join(PH, 'desk_lamp_arm_01', 'desk_lamp_arm_01_1k.gltf'), col, Vector((c.x - 0.7, c.y + 0.28, z)), 0.45, axis='z', ratio=0.12, rz=math.radians(-130))
    F = frame_at(DESK_CHAIR, (0, -1))
    parts = [box('dchair_seat', (0.5, 0.48, 0.07), (0, 0.0, 0.47), M['mesh'], bev=0.01, collection=col, lm='furn'),
             box('dchair_back', (0.48, 0.05, 0.62), (0, 0.27, 0.86), M['mesh'], bev=0.01, collection=col, lm='furn'),
             box('dchair_lumbar', (0.44, 0.04, 0.08), (0, 0.24, 0.66), M['black'], bev=0.005, collection=col, lm='furn'),
             box('dchair_lift', (0.05, 0.05, 0.36), (0, 0, 0.27), M['chrome'], bev=0.002, collection=col, lm='furn')]
    for sx in (-1, 1):
        parts += [box(f'dchair_arm{sx}', (0.05, 0.26, 0.03), (sx * 0.27, 0.0, 0.66), M['black'], bev=0.005, collection=col, lm='furn'),
                  box(f'dchair_armpost{sx}', (0.03, 0.03, 0.18), (sx * 0.27, 0.04, 0.56), M['black'], bev=0.003, collection=col, lm='furn')]
    for k in range(5):
        a = 2 * math.pi * k / 5; d_ = Vector((math.cos(a), math.sin(a), 0))
        parts.append(box(f'dchair_star{k}', (0.32, 0.04, 0.03), (d_.x * 0.16, d_.y * 0.16, 0.08), M['chrome'], rot=(0, 0, a), collection=col, lm='furn'))
        parts.append(cyl(f'dchair_castor{k}', 0.025, 0.02, (d_.x * 0.3, d_.y * 0.3, 0.03), M['black'], rot=(math.pi / 2, 0, a), seg=10, collection=col, lm='furn'))
    out += _place_all(parts, F)
    return out


# ---------------------------------------------------------------- the cut and the shrink
def section(objs, M):
    """Every face the module's top cuts through (the walls' tops), flat and dark."""
    for ob in objs:
        if not ob.name.startswith(('left_', 'back_', 'kerb', 'part_')): continue
        me = ob.data
        if M['section'].name not in [m.name for m in me.materials if m]: me.materials.append(M['section'])
        k = [m.name if m else '' for m in me.materials].index(M['section'].name)
        for f in me.polygons:
            c = ob.matrix_world @ (sum((me.vertices[i].co for i in f.vertices), Vector()) / len(f.vertices))
            if f.normal.z > 0.9 and abs(c.z - RH * SCALE) < 0.006: f.material_index = k


def shrink(objs, lights_):
    """Bring the suite, built at its true size, into the module: every object and light scaled by SCALE about the
    origin; the lights' sizes with them and their power by SCALE squared."""
    S_ = Matrix.Scale(SCALE, 4)
    for o in objs: o.matrix_world = S_ @ o.matrix_world
    for l in lights_:
        l.location = l.location * SCALE
        d = l.data
        if d.type == 'AREA': d.size *= SCALE; d.size_y *= SCALE
        if d.type in ('POINT', 'SPOT', 'AREA'): d.energy *= SCALE ** 2; d.shadow_soft_size *= SCALE
    bpy.context.view_layer.update()


# ---------------------------------------------------------------- light
SUN = (1.0, 0.95, 0.86)
SKY = (0.86, 0.9, 1.0)
PANEL_L = (0.95, 0.97, 1.0)
WARM = (1.0, 0.84, 0.62)


def lights():
    """Day: the sun low through the back windows (bars of light through the blinds across the carpet), the sky in the
    windows; the conference room's luminous ceiling panels and the pendant, the light box's glow, the kitchenette's
    shelf light, the monitor; the office's ceiling panel, its paper lamp, the desk lamp; a soft fill from the front.
    True size and power: `shrink` brings them in."""
    out = []
    def light(name, kind, loc, energy, colour, rot=None, **kw):
        ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = colour
        for k, v in kw.items(): setattr(ld, k, v)
        ob = cine.link(bpy.data.objects.new(name, ld)); ob.location = loc
        if rot: ob.rotation_euler = rot
        if kind in ('AREA', 'SPOT', 'SUN'): ob.visible_camera = False; ob.visible_glossy = False
        out.append(ob); return ob
    aim = lambda p, t: (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    sd = Vector((0.18, -0.8, -0.5)).normalized()
    light('sun', 'SUN', (0, 0, 8), 5.0, SUN, rot=sd.to_track_quat('-Z', 'Y').to_euler(), angle=math.radians(1.5))
    for k, (a, b) in enumerate((WIN_CONF, WIN_OFF)):                             # the sky in the windows, shining in
        light(f'window_sky{k}', 'AREA', ((a + b) / 2, BACK + 0.06, (WIN_SILL + WIN_HEAD) / 2), 110.0 * (b - a), SKY, rot=(-math.pi / 2, 0, 0), shape='RECTANGLE', size=b - a, size_y=WIN_HEAD - WIN_SILL)
    c = TABLE[0]
    light('conf_panel', 'AREA', (c.x, c.y, RH - 0.02), 420.0, PANEL_L, rot=(0, 0, 0), shape='RECTANGLE', size=2.4, size_y=1.2)
    light('conf_panel_left', 'AREA', (-4.6, 0.6, RH - 0.02), 240.0, PANEL_L, rot=(0, 0, 0), shape='RECTANGLE', size=1.2, size_y=2.4)
    light('conf_panel_back', 'AREA', (0.2, 3.2, RH - 0.02), 260.0, PANEL_L, rot=(0, 0, 0), shape='RECTANGLE', size=2.4, size_y=1.2)
    light('conf_panel_front', 'AREA', (-1.6, -3.4, RH - 0.02), 220.0, PANEL_L, rot=(0, 0, 0), shape='RECTANGLE', size=4.0, size_y=1.0)
    p, zb = PENDANT
    light('pendant', 'POINT', (p.x, p.y, zb + 0.1), 60.0, WARM, shadow_soft_size=0.15)
    y, zc = XRAY
    light('xray', 'AREA', (LEFT + 0.25, y, zc), 50.0, (0.86, 0.92, 1.0), rot=aim((LEFT + 0.25, y, zc), (0.0, y, 0.6)), shape='RECTANGLE', size=0.5, size_y=1.2)
    light('kitchen', 'AREA', ((LEFT + KIT_X) / 2, BACK - 0.35, 1.5), 50.0, WARM, rot=(0, 0, 0), shape='RECTANGLE', size=KIT_X - LEFT - 0.2, size_y=0.3)
    my = RETURN[2] - 0.75
    light('monitor', 'AREA', (PART_X - 0.45, my, 1.1), 6.0, (0.55, 0.75, 1.0), rot=aim((PART_X - 0.45, my, 1.1), (0.0, my, 1.0)), shape='RECTANGLE', size=0.3, size_y=0.45)
    light('office_panel', 'AREA', (4.5, 0.4, RH - 0.02), 300.0, PANEL_L, rot=(0, 0, 0), shape='RECTANGLE', size=1.2, size_y=2.4)
    light('office_panel_front', 'AREA', (4.5, -2.8, RH - 0.02), 160.0, PANEL_L, rot=(0, 0, 0), shape='RECTANGLE', size=1.2, size_y=1.2)
    light('paper_lamp', 'POINT', (PAPER_LAMP.x, PAPER_LAMP.y, 1.0), 45.0, WARM, shadow_soft_size=0.15)
    dc, L, Dp = DESK
    q = (dc.x - 0.62, dc.y + 0.12, DESK_H + 0.42)
    light('desk_lamp', 'SPOT', q, 18.0, WARM, rot=aim(q, (dc.x - 0.4, dc.y - 0.05, DESK_H)), spot_size=math.radians(70), spot_blend=0.6, shadow_soft_size=0.04)
    light('fill_front', 'AREA', (0.0, FRONT - 0.3, 2.6), 420.0, (0.92, 0.92, 0.96), rot=aim((0.0, FRONT - 0.3, 2.6), (0.0, 1.0, 0.9)), shape='RECTANGLE', size=10.0, size_y=1.4)
    return out


def tidy(objs):
    """Only images that feed a surface's colour, normal, glow or cut-out are kept (the exporter splits occlusion and
    other packed maps into one-channel images WebP cannot hold, and a texture left without its image breaks the room
    file on the web)."""
    keep = {'Base Color', 'Normal', 'Color', 'Emission Color', 'Alpha'}
    def feeds(sock, depth=0):
        for l in sock.links:
            n = l.to_node
            if n.type == 'BSDF_PRINCIPLED' and l.to_socket.name in keep: return True
            if n.type == 'NORMAL_MAP' and l.to_socket.name == 'Color': return True
            if n.type in ('MIX', 'MIX_RGB', 'MATH', 'SEPARATE_COLOR', 'GAMMA', 'HUE_SAT', 'BRIGHTCONTRAST', 'INVERT', 'VALTORGB') and depth < 3:
                if any(feeds(o, depth + 1) for o in n.outputs): return True
        return False
    seen, dropped = set(), 0
    for o in objs:
        for sl in getattr(o, 'material_slots', []):
            m = sl.material
            if not m or not m.node_tree or m.name in seen: continue
            seen.add(m.name)
            for n in list(m.node_tree.nodes):
                if n.type == 'TEX_IMAGE' and not any(feeds(out) for out in n.outputs):
                    m.node_tree.nodes.remove(n); dropped += 1
                elif n.type == 'TEX_IMAGE' and n.image and (n.image.depth in (8, 16) or n.image.channels < 3):
                    # a greyscale image (a metal part's flat grey): its mean as a constant where it was plugged in
                    try:
                        px = list(n.image.pixels[:]); ch = n.image.channels
                        v = sum(px[0::ch]) / max(len(px) // ch, 1)
                    except Exception: v = 0.5
                    for l in list(n.outputs['Color'].links):
                        sock = l.to_socket
                        if sock.type == 'RGBA': sock.default_value = (v, v, v, 1)
                        elif sock.type == 'VALUE': sock.default_value = v
                    m.node_tree.nodes.remove(n); dropped += 1
                elif n.type == 'GROUP' and n.node_tree and 'gltf' in n.node_tree.name.lower():
                    m.node_tree.nodes.remove(n)                                  # the glTF settings group (occlusion)
    cine.log('tidied', dropped, 'image nodes')
