# Prepares a room's textures from the cached CC0 sources: recolour by luminance (keeps the material's own
# variation, sets its mean colour), resize, and write web-friendly JPEGs into pipeline/out/textures/<room>/.
# Usage: python pipeline/textures.py severance
import os, sys, math
import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
CACHE = os.path.join(ROOT, 'pipeline', 'cache')


def srgb_to_lin(c): c = np.asarray(c, np.float32); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def lin_to_srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def tint(src, dst, target_srgb, size=2048, contrast=1.0):
    """Mean colour -> target (sRGB 0-255), keeping the texture's relative luminance variation (raised to `contrast`)."""
    im = np.asarray(Image.open(src).convert('RGB').resize((size, size), Image.LANCZOS), np.float32) / 255
    lin = srgb_to_lin(im); lum = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    rel = (lum / max(lum.mean(), 1e-4)) ** contrast
    out = srgb_to_lin(np.array(target_srgb, np.float32) / 255)[None, None, :] * rel[..., None]
    Image.fromarray((lin_to_srgb(out) * 255 + 0.5).astype(np.uint8)).save(dst, quality=92)
    return dst


def copy(src, dst, size=2048, mode='RGB'):
    Image.open(src).convert(mode).resize((size, size), Image.LANCZOS).save(dst, quality=92)
    return dst


def severance(out):
    acg = lambda i, m: os.path.join(CACHE, 'ambientcg', i, f'{i}_2K-JPG_{m}.jpg')
    ph = lambda i, m: os.path.join(CACHE, 'polyhaven', i, f'{m}.png')
    # the carpet: Lumon's grass green under cool fluorescent light
    tint(acg('Carpet012', 'Color'), f'{out}/carpet_color.jpg', (64, 118, 80), contrast=0.85)
    copy(acg('Carpet012', 'NormalGL'), f'{out}/carpet_normal.jpg')
    copy(acg('Carpet012', 'Roughness'), f'{out}/carpet_rough.jpg', mode='L')
    # the partitions: bottle-green woven fabric
    tint(ph('rough_linen', 'Diffuse'), f'{out}/partition_color.jpg', (30, 62, 46), size=1024, contrast=1.3)
    copy(ph('rough_linen', 'nor_gl'), f'{out}/partition_normal.jpg', size=1024)
    # the chairs: charcoal knit
    tint(ph('jersey_melange', 'Diffuse'), f'{out}/chair_color.jpg', (52, 54, 58), size=1024, contrast=1.2)
    copy(ph('jersey_melange', 'nor_gl'), f'{out}/chair_normal.jpg', size=1024)
    # the walls: white paint over plaster, barely there
    tint(ph('white_plaster_02', 'Diffuse'), f'{out}/wall_color.jpg', (232, 233, 229), size=1024, contrast=0.12)
    copy(ph('white_plaster_02', 'nor_gl'), f'{out}/wall_normal.jpg', size=1024)
    # the ceiling (only seen in reflections and bounce light)
    copy(ph('ceiling_interior', 'Diffuse'), f'{out}/ceiling_color.jpg', size=1024)


def _lum(path, size):
    im = np.asarray(Image.open(path).convert('RGB').resize((size, size), Image.LANCZOS), np.float32) / 255
    return srgb_to_lin(im) @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def _save(lin_rgb, dst):
    Image.fromarray((lin_to_srgb(lin_rgb) * 255 + 0.5).astype(np.uint8)).save(dst, quality=92)
    return dst


def _noise(size, px, seed):
    """Tileable band-limited noise in [0, 1], features about px texels across."""
    r = np.random.default_rng(seed).random((size, size)).astype(np.float32)
    big = Image.fromarray((np.tile(r, (3, 3)) * 255).astype(np.uint8))
    a = np.asarray(big.filter(ImageFilter.GaussianBlur(px)), np.float32)[size:2 * size, size:2 * size] / 255
    return (a - a.min()) / (a.max() - a.min() + 1e-6)


def _normal_from_height(h, strength):
    """A tangent-space normal map (OpenGL, +y up) from a tileable height field."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength; dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * strength
    n = np.stack([-dx, -dy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return Image.fromarray(((n * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8))


def the_matrix(out):
    """The hotel room of the red pill: an aged belle-epoque salon, its light faintly green (the film's grade)."""
    ph = lambda i, m: os.path.join(CACHE, 'polyhaven', i, f'{m}.png')
    lin = lambda c: srgb_to_lin(np.array(c, np.float32) / 255)
    S = 2048
    # damask wallpaper in the boiserie's panels: the decrepit paper's stains and tears, the jacquard's motif faint in it
    paper = _lum(ph('decrepit_wallpaper', 'Diffuse'), S); motif = _lum(ph('floral_jacquard', 'Diffuse'), S)
    mm = (motif - motif.min()) / (motif.max() - motif.min())
    rel = (paper / paper.mean()) ** 0.9 * (0.6 + 0.75 * mm)
    _save(lin((116, 122, 92))[None, None] * rel[..., None], f'{out}/wallpaper_color.jpg')
    copy(ph('decrepit_wallpaper', 'nor_gl'), f'{out}/wallpaper_normal.jpg')
    # the boiserie: cream paint gone ochre and grey over old plaster-smooth wood, a little chipped
    l = _lum(ph('white_plaster_02', 'Diffuse'), S); l = (l / l.mean()) ** 0.5
    chips = np.clip((_noise(S, 3, 41) - 0.78) * 6, 0, 1) * np.clip((_noise(S, 30, 42) - 0.5) * 3, 0, 1)
    _save(lin((150, 146, 110))[None, None] * l[..., None] * (1 - 0.45 * chips[..., None]), f'{out}/boiserie_color.jpg')
    # the floor: old dark boards
    tint(ph('old_wood_floor', 'Diffuse'), f'{out}/floor_color.jpg', (78, 60, 44), contrast=1.1)
    copy(ph('old_wood_floor', 'nor_gl'), f'{out}/floor_normal.jpg'); copy(ph('old_wood_floor', 'Rough'), f'{out}/floor_rough.jpg', mode='L')
    # the chairs: oxblood leather, rubbed lighter where hands and backs have worn it
    lea = _lum(ph('leather_red_03', 'Diffuse'), S); lea = (lea / lea.mean()) ** 1.4
    wear = np.clip((_noise(S, 30, 3) - 0.6) * 2.5, 0, 1) * 0.3 + np.clip((_noise(S, 4, 4) - 0.7) * 4, 0, 1) * 0.12
    base, rub = lin((88, 22, 19)), lin((120, 50, 42))
    _save((base[None, None] * (1 - wear[..., None]) + rub[None, None] * wear[..., None]) * lea[..., None], f'{out}/leather_color.jpg')
    copy(ph('leather_red_03', 'nor_gl'), f'{out}/leather_normal.jpg', size=1024)
    # button tufting: a diamond grid of buttons (4 diamonds across the tile), a height field -> normal map
    T = 1024; y, x = np.mgrid[0:T, 0:T].astype(np.float32) / T * 4
    u, v = (x + y) % 1 - 0.5, (x - y) % 1 - 0.5
    d = np.maximum(np.abs(u), np.abs(v)) * 2                                 # 0 in a diamond's middle, 1 at its pleats
    bx, by = (x % 1) - 0.5, (y % 1) - 0.5
    bd = np.minimum(np.hypot(bx, by), np.hypot(np.abs(bx) - 0.5, np.abs(by) - 0.5))   # to the nearest button
    h = np.maximum(np.cos(np.clip(d, 0, 1) * np.pi / 2), 0) ** 0.6 - 0.55 * np.exp(-(bd / 0.05) ** 2)
    _normal_from_height(h, 6.0).save(f'{out}/tufting_normal.jpg', quality=92)
    # the drapes: a dusty green-grey damask, heavy
    tint(ph('floral_jacquard', 'Diffuse'), f'{out}/drape_color.jpg', (82, 88, 70), size=1024, contrast=1.25)
    copy(ph('floral_jacquard', 'nor_gl'), f'{out}/drape_normal.jpg', size=1024)
    # the rug under the chairs: the jacquard's pattern as a faded red and navy weave, threadbare in patches
    m = _lum(ph('floral_jacquard', 'Diffuse'), 1024); m = (m - np.percentile(m, 5)) / (np.percentile(m, 95) - np.percentile(m, 5))
    m = np.clip((m - 0.45) * 4, 0, 1)                                         # the motif as a two-colour weave
    bare = np.clip((_noise(1024, 14, 9) - 0.7) * 3, 0, 1) * 0.6
    red, navy, thread = lin((104, 34, 30)), lin((34, 38, 56)), lin((120, 104, 82))
    rug = red[None, None] * (1 - m[..., None]) + navy[None, None] * m[..., None]
    _save(rug * (1 - bare[..., None]) + thread[None, None] * bare[..., None], f'{out}/rug_color.jpg')
    # dark veined marble for the fireplace
    n1, n2, n3, cloud = _noise(S, 160, 21), _noise(S, 48, 22), _noise(S, 14, 25), _noise(S, 60, 23)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    warp = n1 * 5.0 + n2 * 1.2 + n3 * 0.18                                  # turbulence: veins wander and fork
    main = np.exp(-(np.abs(np.sin((xx * 2 + yy + warp) * np.pi)) / 0.05) ** 2)
    fine = np.exp(-(np.abs(np.sin((xx * 3 - yy * 2 + warp * 1.7) * np.pi)) / 0.025) ** 2) * 0.45
    vein = np.clip(main + fine, 0, 1) * (0.55 + 0.45 * _noise(S, 120, 24))
    dark, light = lin((30, 29, 28)), lin((122, 118, 110))
    _save(dark[None, None] * (0.75 + 0.5 * cloud[..., None]) * (1 - vein[..., None]) + light[None, None] * vein[..., None], f'{out}/marble_color.jpg')
    # lace for the windows: a fine net with rosettes and a scalloped hem, cut out by alpha
    L = 1024; y, x = np.mgrid[0:L, 0:L].astype(np.float32) / L
    net = (np.abs(((x * 64) % 1) - 0.5) > 0.42) | (np.abs(((y * 64) % 1) - 0.5) > 0.42)
    cx, cy = (x * 8) % 1 - 0.5, (y * 8 + 0.5 * np.floor(x * 8)) % 1 - 0.5; r = np.hypot(cx, cy); a = np.arctan2(cy, cx)
    rose = (np.abs(r - (0.28 + 0.05 * np.cos(a * 8))) < 0.025) | (np.abs(r - 0.12) < 0.02) | ((r < 0.3) & (np.abs(np.sin(a * 8)) < 0.12) & (r > 0.12))
    alpha = np.clip(net * 0.9 + rose * 1.0, 0, 1) * (0.75 + 0.25 * _noise(L, 3, 31))
    Image.fromarray(np.dstack([np.full((L, L, 3), 236, np.uint8), (alpha * 255).astype(np.uint8)]), 'RGBA').save(f'{out}/lace.png')
    # plaster where the paper has come away, and the phantom ceiling
    tint(ph('damaged_plaster', 'Diffuse'), f'{out}/plaster_color.jpg', (150, 138, 112), size=1024, contrast=0.8)
    tint(ph('ceiling_interior', 'Diffuse'), f'{out}/ceiling_color.jpg', (120, 110, 88), size=1024, contrast=0.6)


def lost(out):
    """The Swan: a DHARMA bunker of the seventies. The dome's plaster panels and dark struts, polished concrete
    underfoot; the living side in cream tiles set with terracotta, warm plaster, red leather in the booth."""
    ph = lambda i, m: os.path.join(CACHE, 'polyhaven', i, f'{m}.png')
    lin = lambda c: srgb_to_lin(np.array(c, np.float32) / 255)
    S = 2048
    # the dome's panels: rough plaster, pale and cool (the hidden lights make them glow green)
    tint(ph('concrete_wall_008', 'Diffuse'), f'{out}/panel_color.jpg', (128, 140, 122), contrast=1.2)
    copy(ph('concrete_wall_008', 'nor_gl'), f'{out}/panel_normal.jpg', size=1024)
    # the dome's floor: dark polished concrete
    tint(ph('smooth_concrete_floor', 'Diffuse'), f'{out}/concrete_floor_color.jpg', (74, 76, 72), contrast=1.1)
    copy(ph('smooth_concrete_floor', 'nor_gl'), f'{out}/concrete_floor_normal.jpg', size=1024)
    copy(ph('smooth_concrete_floor', 'Rough'), f'{out}/concrete_floor_rough.jpg', size=1024, mode='L')
    # cast concrete: the dome's riser, the columns, the section through the bunker
    tint(ph('brushed_concrete', 'Diffuse'), f'{out}/concrete_color.jpg', (128, 126, 118), contrast=1.0)
    copy(ph('brushed_concrete', 'nor_gl'), f'{out}/concrete_normal.jpg', size=1024)
    # the living side's walls: warm terracotta plaster
    tint(ph('concrete_wall_008', 'Diffuse'), f'{out}/plaster_color.jpg', (150, 96, 70), size=1024, contrast=0.55)
    # the struts and the booth's table: dark stained wood
    tint(ph('wood_table_worn', 'Diffuse'), f'{out}/strut_color.jpg', (30, 24, 20), size=1024, contrast=1.1)
    tint(ph('wood_table_worn', 'Diffuse'), f'{out}/table_wood_color.jpg', (92, 58, 36), size=1024, contrast=1.2)
    copy(ph('wood_table_worn', 'nor_gl'), f'{out}/wood_normal.jpg', size=1024)
    # the booth: red leather, worn paler where people sit
    lea = _lum(ph('leather_red_02', 'Diffuse'), 1024); lea = (lea / lea.mean()) ** 1.2
    wear = np.clip((_noise(1024, 26, 5) - 0.6) * 2.5, 0, 1) * 0.25
    base, rub = lin((112, 34, 26)), lin((140, 70, 52))
    _save((base[None, None] * (1 - wear[..., None]) + rub[None, None] * wear[..., None]) * lea[..., None], f'{out}/leather_color.jpg')
    copy(ph('leather_red_02', 'nor_gl'), f'{out}/leather_normal.jpg', size=1024)
    # the living side's floor: 40 cm cream tiles, every third on the diagonal terracotta; the texture spans 4 x 4 tiles
    n = 4; t = S // n
    grain = _lum(ph('worn_tile_floor', 'Diffuse'), S); grain = (grain / grain.mean()) ** 0.5
    y, x = np.mgrid[0:S, 0:S]; i, j = x // t, y // t; u, v = (x % t) / t, (y % t) / t
    terra = ((i + j) % 3 == 0) & ((i - j) % 2 == 0)
    tone = 0.92 + 0.16 * np.random.default_rng(8).random((n, n))[j, i]       # each tile its own firing
    col = np.where(terra[..., None], lin((150, 72, 48))[None, None], lin((206, 192, 162))[None, None]) * (tone * grain)[..., None]
    g = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) * t          # texels to the nearest joint
    grout = np.clip(1 - (g - 3) / 2, 0, 1)[..., None]
    _save(col * (1 - grout) + lin((96, 90, 80))[None, None] * grout, f'{out}/tile_color.jpg')
    h = np.clip((g - 2) / 6, 0, 1) * (1 + 0.02 * _noise(S, 6, 9))
    _normal_from_height(h.astype(np.float32), 1.5).resize((1024, 1024), Image.LANCZOS).save(f'{out}/tile_normal.jpg', quality=92)
    # the phantom ceiling (bounce light only)
    tint(ph('concrete_wall_008', 'Diffuse'), f'{out}/ceiling_color.jpg', (120, 112, 98), size=512, contrast=0.4)


def _rect_uv_texture(w, h, draw, mode='RGB', bg=(0, 0, 0)):
    """A canvas drawn with PIL (for textures mapped 0..1 across a face)."""
    from PIL import ImageDraw
    im = Image.new(mode, (w, h), bg); draw(im, ImageDraw.Draw(im)); return im


def seinfeld(out):
    """Jerry's apartment, 5A: honey oak strips underfoot, white walls under a mottled grey glaze, grey beadboard to the
    dado, the blue-grey couch, black-and-white flecked rugs with red borders, white kitchen tiles, the pink bathroom."""
    from PIL import ImageDraw, ImageFont
    ph = lambda i, m: os.path.join(CACHE, 'polyhaven', i, f'{m}.png')
    lin = lambda c: srgb_to_lin(np.array(c, np.float32) / 255)
    rng = np.random.default_rng(81)
    S = 2048
    # the floor: 57 mm oak strips running front to back, random lengths, each board its own tone, fine dark joints;
    # the texture spans 1.824 m (32 strips), the laminate's grain laid along the boards
    grain = _lum(ph('laminate_floor_02', 'Diffuse'), S).T; grain = (grain / grain.mean()) ** 0.8
    n = 32; sw = S // n
    col = np.zeros((S, S, 3), np.float32); h = np.ones((S, S), np.float32)
    y = np.arange(S)
    for i in range(n):
        x0 = i * sw; cuts = [int(rng.uniform(0, 1) * S)]
        while cuts[-1] < cuts[0] + S: cuts.append(cuts[-1] + int(rng.uniform(0.25, 0.65) * S))
        tone = np.zeros(S, np.float32); joint = np.zeros(S, bool)
        for a, b in zip(cuts, cuts[1:]):
            idx = np.arange(a, b) % S; tone[idx] = rng.uniform(0.86, 1.12); joint[a % S] = joint[(a + 1) % S] = True
        warm = rng.uniform(-0.05, 0.05)
        c = lin((178 + 30 * warm, 126, 74 - 40 * warm))
        col[:, x0:x0 + sw] = c[None, None] * (tone[:, None] * grain[:, x0:x0 + sw])[..., None]
        col[:, x0:x0 + 1] *= 0.42; h[:, x0:x0 + 1] = 0.0
        col[joint, x0:x0 + sw] *= 0.5; h[joint, x0:x0 + sw] = 0.2
    _save(col, f'{out}/floor_color.jpg')
    _normal_from_height(h, 1.2).resize((1024, 1024), Image.LANCZOS).save(f'{out}/floor_normal.jpg', quality=92)
    # the walls: white paint under a mottled grey-beige glaze (the set's faux finish); the band above the picture rail a
    # shade greyer; the phantom ceiling
    pl = _lum(ph('painted_plaster_wall', 'Diffuse'), S); pl = (pl / pl.mean())
    mott = 0.86 + 0.14 * _noise(S, 90, 5) + 0.06 * _noise(S, 22, 6)
    rel = pl ** 0.7 * (0.93 + 0.07 * (mott - 0.86) / 0.2)
    _save(lin((226, 222, 213))[None, None] * rel[..., None], f'{out}/wall_color.jpg')
    _save(lin((190, 186, 180))[None, None] * rel[..., None], f'{out}/band_color.jpg')
    copy(ph('painted_plaster_wall', 'nor_gl'), f'{out}/wall_normal.jpg', size=1024)
    tint(ph('white_plaster_02', 'Diffuse'), f'{out}/ceiling_color.jpg', (210, 206, 198), size=512, contrast=0.4)
    # beadboard: 76 mm boards with a bead and a V-groove at each joint, painted grey; the texture spans 8 boards
    B = 1024; x = (np.arange(B) / B * 8) % 1.0
    prof = np.clip(np.minimum(x, 1 - x) / 0.035, 0, 1) ** 0.7 - 0.25 * np.exp(-((x - 0.07) / 0.02) ** 2)
    hb = np.tile(prof[None, :], (B, 1)).astype(np.float32)
    _normal_from_height(hb, 3.0).save(f'{out}/beadboard_normal.jpg', quality=92)
    paint = (0.93 + 0.07 * _noise(B, 40, 9)) * (0.82 + 0.18 * hb)
    _save(lin((156, 153, 158))[None, None] * paint[..., None], f'{out}/beadboard_color.jpg')
    _save(lin((158, 158, 162))[None, None] * paint[..., None], f'{out}/counter_board_color.jpg')
    # the couch and the armchair: a blue-grey woven upholstery
    tint(ph('cotton_jersey', 'Diffuse'), f'{out}/couch_color.jpg', (84, 108, 116), size=1024, contrast=1.4)
    copy(ph('cotton_jersey', 'nor_gl'), f'{out}/couch_normal.jpg', size=1024)
    # the rugs (0..1 across each): a black border, a black-and-white fleck, a fine red line, the coffee table's with a
    # red field in the middle
    for name, field in (('rug_coffee', True), ('rug_dining', False)):
        R = 1024; yy, xx = np.mgrid[0:R, 0:R].astype(np.float32) / R
        d = np.minimum(np.minimum(xx, 1 - xx), np.minimum(yy, 1 - yy))
        fleck = (rng.random((R, R)) > 0.5).astype(np.float32); fleck = np.asarray(Image.fromarray((fleck * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255
        c = lin((210, 208, 202))[None, None] * fleck[..., None] + lin((22, 22, 24))[None, None] * (1 - fleck[..., None])
        c = np.where((d < 0.06)[..., None], lin((18, 18, 20))[None, None], c)
        c = np.where(((d > 0.135) & (d < 0.15))[..., None], lin((150, 30, 28))[None, None], c)
        if field: c = np.where((d > 0.26)[..., None], lin((128, 30, 26))[None, None] * (0.9 + 0.1 * fleck[..., None]), c)
        _save(c, f'{out}/{name}_color.jpg')
    # tiles: the kitchen's white 108 mm squares (4 x 4 per texture), the bathroom's salmon pink
    for name, base, grout in (('tile_kitchen', (226, 226, 222), (150, 150, 148)), ('tile_bath', (214, 162, 150), (190, 170, 160))):
        T = 1024; t = T // 4; yy, xx = np.mgrid[0:T, 0:T]
        g = np.minimum(np.minimum(xx % t, t - xx % t), np.minimum(yy % t, t - yy % t))
        tone = 0.95 + 0.08 * rng.random((4, 4))[yy // t, xx // t]
        grt = np.clip(1 - (g - 2.5) / 2, 0, 1)[..., None]
        _save(lin(base)[None, None] * tone[..., None] * (1 - grt) + lin(grout)[None, None] * grt, f'{out}/{name}_color.jpg')
        _normal_from_height(np.clip((g - 2) / 5, 0, 1).astype(np.float32), 1.5).save(f'{out}/{name}_normal.jpg', quality=92)
    # the fridge doors (0..1 across the pair): almond enamel under magnets, snapshots, clippings, stickers and menus
    F = _rect_uv_texture(1024, 2048, lambda im, dr: None, bg=(226, 216, 190))
    dr = ImageDraw.Draw(F)
    for k in range(140):
        cx, cy = rng.uniform(0.04, 0.96) * 1024, rng.uniform(0.12, 0.8) * 2048
        if 470 < cx < 560: continue                                   # the gap between the doors
        kind = rng.random(); w, hh = (rng.uniform(40, 150), rng.uniform(50, 200)) if kind < 0.6 else (rng.uniform(25, 60),) * 2
        colr = tuple(int(v) for v in ((rng.uniform(200, 250),) * 3 if kind < 0.35 else rng.uniform(30, 240, 3)))
        dr.rectangle([cx - w / 2, cy - hh / 2, cx + w / 2, cy + hh / 2], fill=colr)
        if kind < 0.35:
            for j in range(int(hh // 14)): dr.line([cx - w / 2 + 6, cy - hh / 2 + 8 + j * 14, cx + w / 2 - 6, cy - hh / 2 + 8 + j * 14], fill=(120, 120, 125), width=2)
    dr.rectangle([60, 900, 200, 1150], fill=(28, 28, 30))                # the ice and water dispenser in the left door
    F.save(f'{out}/fridge_color.jpg', quality=92)
    # cereal and the cupboards' contents (an atlas of 8 x 4 box fronts): bright colour fields, a band, a bowl shape
    C = _rect_uv_texture(1024, 1024, lambda im, dr: None, bg=(240, 236, 228)); dr = ImageDraw.Draw(C)
    pal = [(216, 40, 36), (250, 200, 30), (30, 90, 180), (240, 120, 30), (60, 150, 70), (245, 245, 240), (130, 60, 150), (200, 30, 90), (40, 170, 200), (230, 210, 160)]
    for i in range(8):
        for j in range(4):
            x0, y0 = i * 128, j * 256; a, b = pal[rng.integers(10)], pal[rng.integers(10)]
            dr.rectangle([x0, y0, x0 + 127, y0 + 255], fill=a)
            dr.rectangle([x0 + 8, y0 + 18, x0 + 119, y0 + 70], fill=b)
            dr.ellipse([x0 + 24, y0 + 120, x0 + 104, y0 + 200], fill=(245, 242, 235)); dr.ellipse([x0 + 34, y0 + 130, x0 + 94, y0 + 175], fill=pal[rng.integers(10)])
    C.save(f'{out}/cereal_color.jpg', quality=92)
    # spines (books, VHS boxes, board games): 64 vertical spines across, two rows
    P = _rect_uv_texture(2048, 1024, lambda im, dr: None, bg=(20, 20, 22)); dr = ImageDraw.Draw(P)
    for r in range(2):
        for i in range(64):
            x0 = i * 32; vhs = r == 1
            c = (18, 18, 20) if vhs and rng.random() < 0.7 else tuple(int(v) for v in rng.uniform(40, 230, 3))
            dr.rectangle([x0 + 1, r * 512, x0 + 30, r * 512 + 511], fill=c)
            band = (235, 235, 230) if vhs else tuple(int(v) for v in rng.uniform(160, 250, 3))
            dr.rectangle([x0 + 4, r * 512 + 140, x0 + 27, r * 512 + 330], fill=band)
    P.save(f'{out}/spines_color.jpg', quality=92)
    # pictures on the walls (originals in the manner of the set's): a silver racer on a mountain road under a dark title
    # band; a pop city of coloured blocks; framed photographs in black and white
    W_, H_ = 1024, 1300
    p1 = _rect_uv_texture(W_, H_, lambda im, dr: None, bg=(236, 232, 222)); dr = ImageDraw.Draw(p1)
    dr.rectangle([90, 90, W_ - 90, 1000], fill=(150, 160, 170))
    dr.polygon([(90, 560), (300, 300), (520, 470), (760, 260), (W_ - 90, 520), (W_ - 90, 1000), (90, 1000)], fill=(110, 92, 70))
    dr.polygon([(90, 1000), (420, 640), (600, 640), (W_ - 90, 1000)], fill=(150, 120, 90))
    dr.ellipse([300, 690, 700, 900], fill=(205, 208, 212)); dr.ellipse([330, 700, 660, 800], fill=(225, 228, 232))
    for cx in (390, 620): dr.ellipse([cx - 45, 820, cx + 45, 910], fill=(28, 28, 30))
    dr.ellipse([720, 700, 900, 820], fill=(178, 34, 30))
    dr.rectangle([90, 1040, W_ - 90, 1180], fill=(26, 26, 30))
    p1.save(f'{out}/poster_racer.jpg', quality=92)
    p2 = _rect_uv_texture(1024, 1300, lambda im, dr: None, bg=(250, 246, 236)); dr = ImageDraw.Draw(p2)
    for k in range(60):
        x0, w = rng.uniform(60, 900), rng.uniform(60, 180); y1 = rng.uniform(500, 1200); hh = rng.uniform(150, 600)
        dr.rectangle([x0, y1 - hh, x0 + w, y1], fill=pal[rng.integers(10)], outline=(20, 20, 20), width=6)
        for j in range(int(hh // 50)): dr.rectangle([x0 + 15, y1 - hh + 20 + j * 50, x0 + 35, y1 - hh + 40 + j * 50], fill=(250, 240, 120))
    dr.rectangle([0, 1200, 1024, 1300], fill=(60, 140, 60))
    p2.save(f'{out}/poster_city.jpg', quality=92)
    for k in range(3):
        g = (_noise(512, 18 + 10 * k, 60 + k) * 0.7 + 0.15 + 0.15 * _noise(512, 3, 70 + k)) * 255
        Image.fromarray(np.dstack([g * 0.98, g * 0.98, g * 0.95]).astype(np.uint8)).save(f'{out}/photo{k}.jpg', quality=90)
    # magazines on the coffee table (an atlas of 4 x 2 covers): a photograph, a masthead band, a few lines
    G = _rect_uv_texture(1024, 1024, lambda im, dr: None, bg=(236, 232, 224)); dr = ImageDraw.Draw(G)
    for i in range(4):
        for j in range(2):
            x0, y0 = i * 256, j * 512; c = pal[rng.integers(10)]
            dr.rectangle([x0 + 10, y0 + 90, x0 + 245, y0 + 430], fill=tuple(int(v * 0.7 + 60) for v in c))
            dr.ellipse([x0 + 60, y0 + 160, x0 + 190, y0 + 330], fill=tuple(int(v) for v in rng.uniform(120, 230, 3)))
            dr.rectangle([x0 + 10, y0 + 18, x0 + 245, y0 + 78], fill=(200, 30, 30) if j else (20, 20, 24))
            for k in range(3): dr.rectangle([x0 + 20, y0 + 445 + k * 18, x0 + 200 - 30 * k, y0 + 455 + k * 18], fill=(60, 60, 64))
    G.save(f'{out}/magazine_color.jpg', quality=92)
    # the door's number, and the bathroom's window view (a sunlit brick building across the way, soft)
    f = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 300) if os.path.exists('C:/Windows/Fonts/arialbd.ttf') else ImageFont.load_default()
    num = Image.new('RGB', (512, 320), (236, 230, 214)); ImageDraw.Draw(num).text((256, 160), '5A', fill=(30, 28, 26), font=f, anchor='mm')
    num.save(f'{out}/door_5a.jpg', quality=92)
    num = Image.new('RGB', (512, 320), (236, 230, 214)); ImageDraw.Draw(num).text((256, 160), '5B', fill=(30, 28, 26), font=f, anchor='mm')
    num.save(f'{out}/door_5b.jpg', quality=92)
    V = 1024; yy, xx = np.mgrid[0:V, 0:V].astype(np.float32) / V
    brick = ((yy * 40) % 1 > 0.1) & (((xx * 14 + 0.5 * np.floor(yy * 40)) % 1) > 0.06)
    v = np.where(brick[..., None], lin((170, 96, 70)), lin((200, 188, 170))) * (0.85 + 0.3 * _noise(V, 30, 77))[..., None]
    win = (((xx * 4) % 1 > 0.25) & ((xx * 4) % 1 < 0.75) & ((yy * 3) % 1 > 0.2) & ((yy * 3) % 1 < 0.8))
    v = np.where(win[..., None], lin((70, 80, 92)), v)
    _save(v * 1.4, f'{out}/view_color.jpg')


def the_sopranos(out):
    """Dr. Melfi's office: sapele veneer gone warm red-brown, a grey-green loop carpet, the big rug's beige basketweave
    with its key border, olive chenille, celadon wool, the chaise's dark leather, the rosewood desk; the waiting room's
    speckled floor; the summer trees behind the blinds; diplomas, a botanical print, books."""
    import math
    from PIL import ImageDraw
    ph = lambda i, m: os.path.join(CACHE, 'polyhaven', i, f'{m}.png')
    acg = lambda i, m: os.path.join(CACHE, 'ambientcg', i, f'{i}_2K-JPG_{m}.jpg')
    lin = lambda c: srgb_to_lin(np.array(c, np.float32) / 255)
    rng = np.random.default_rng(99)
    S = 2048
    # the veneer: sapele's straight grain, warmed and darkened to the set's red-brown, a little figure across it
    v = _lum(ph('sapele_veneer', 'Diffuse'), S); v = (v / v.mean()) ** 1.25
    fig = 0.94 + 0.12 * _noise(S, 70, 3)
    _save(lin((118, 72, 46))[None, None] * (v * fig)[..., None], f'{out}/veneer_color.jpg')
    copy(ph('sapele_veneer', 'nor_gl'), f'{out}/veneer_normal.jpg', size=1024)
    copy(ph('sapele_veneer', 'Rough'), f'{out}/veneer_rough.jpg', size=1024, mode='L')
    # the door and the shelves' faces: the same veneer, a shade lighter (honey, as the door reads)
    _save(lin((140, 92, 58))[None, None] * (v * fig)[..., None], f'{out}/veneer_light_color.jpg')
    # the desk and the credenza: dark figured rosewood
    tint(ph('rosewood_veneer1', 'Diffuse'), f'{out}/rosewood_color.jpg', (66, 32, 22), size=1024, contrast=1.15)
    # the floor: a grey-green loop carpet, wall to wall
    tint(acg('Carpet012', 'Color'), f'{out}/carpet_color.jpg', (104, 106, 90), contrast=0.7)
    copy(acg('Carpet012', 'NormalGL'), f'{out}/carpet_normal.jpg', size=1024)
    # Tony's chair: olive chenille (the velour's nap); Melfi's: celadon-grey wool
    tint(ph('velour_velvet', 'Diffuse'), f'{out}/chenille_color.jpg', (92, 90, 62), size=1024, contrast=1.3)
    copy(ph('velour_velvet', 'nor_gl'), f'{out}/chenille_normal.jpg', size=1024)
    tint(ph('poly_wool_herringbone', 'Diffuse'), f'{out}/celadon_color.jpg', (148, 156, 140), size=1024, contrast=0.9)
    copy(ph('poly_wool_herringbone', 'nor_gl'), f'{out}/celadon_normal.jpg', size=1024)
    # the chaise: dark olive-brown leather
    tint(ph('brown_leather', 'Diffuse'), f'{out}/leather_color.jpg', (52, 46, 36), size=1024, contrast=1.2)
    copy(ph('brown_leather', 'nor_gl'), f'{out}/leather_normal.jpg', size=1024)
    # the waiting room's armchair: an oatmeal boucle (the waffle's weave)
    tint(ph('waffle_pique_cotton', 'Diffuse'), f'{out}/boucle_color.jpg', (176, 168, 150), size=1024, contrast=1.6)
    copy(ph('waffle_pique_cotton', 'nor_gl'), f'{out}/boucle_normal.jpg', size=1024)
    # the big rug (0..1 across it, 3.6 x 2.7 m): a beige basketweave field, a taupe key border between two fine lines
    R = 2048; yy, xx = np.mgrid[0:R, 0:R].astype(np.float32) / R
    weave = _lum(ph('waffle_pique_cotton', 'Diffuse'), 512); weave = np.tile((weave / weave.mean()) ** 1.4, (4, 4))
    field = lin((188, 172, 142))[None, None] * weave[..., None] * (0.95 + 0.08 * _noise(R, 120, 11))[..., None]
    du, dv = np.minimum(xx, 1 - xx) * 3.6, np.minimum(yy, 1 - yy) * 2.7          # metres to the nearest edge
    d = np.minimum(du, dv)
    band = (d > 0.1) & (d < 0.3)
    # the key: a meander along the band (s along the edge, t across it), 0.2 m per repeat
    s = np.where(du < dv, yy * 2.7, xx * 3.6); t = (d - 0.1) / 0.2
    f = (s / 0.2) % 1
    key = ((t < 0.18) | (t > 0.82) | ((f < 0.16) & (t < 0.82)) | ((f > 0.16) & (f < 0.66) & (t > 0.64) & (t < 0.82)) |
           ((f > 0.5) & (f < 0.66) & (t > 0.34) & (t < 0.82)) | ((f > 0.32) & (f < 0.66) & (t > 0.34) & (t < 0.5)))
    border = np.where((band & key)[..., None], lin((118, 100, 80))[None, None] * weave[..., None], field)
    lines = (np.abs(d - 0.06) < 0.008) | (np.abs(d - 0.34) < 0.006)
    border = np.where(lines[..., None], lin((118, 100, 80))[None, None], border)
    _save(np.where((d < 0.035)[..., None], lin((150, 134, 108))[None, None] * weave[..., None], border), f'{out}/rug_color.jpg')
    # the waiting room's floor: a grey speckled terrazzo-like vinyl
    sp = rng.random((S, S)).astype(np.float32)
    speck = (sp > 0.985).astype(np.float32) * 0.55 + (sp < 0.02).astype(np.float32) * -0.4
    speck = np.asarray(Image.fromarray(((speck + 0.5) * 255).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255 - 0.5
    _save(lin((150, 148, 140))[None, None] * (1 + 1.2 * speck + 0.05 * _noise(S, 80, 12))[..., None], f'{out}/terrazzo_color.jpg')
    # the view: summer woods close behind the building, out of focus (trunks, green, bright gaps)
    V = 1024; yy, xx = np.mgrid[0:V, 0:V].astype(np.float32) / V
    leaf = 0.4 * _noise(V, 10, 21) + 0.35 * _noise(V, 30, 22) + 0.25 * _noise(V, 4, 23)
    view = lin((96, 140, 70))[None, None] * (0.55 + 0.9 * leaf)[..., None]
    gaps = np.clip((leaf - 0.6) * 4, 0, 1)
    view = view * (1 - gaps[..., None]) + lin((222, 230, 214))[None, None] * gaps[..., None]
    for k in range(9):
        x0 = rng.uniform(0.02, 0.98); w = rng.uniform(0.012, 0.035)
        trunk = np.exp(-((xx - x0 - 0.02 * np.sin(yy * 6 + k)) / w) ** 4) * np.clip((yy - rng.uniform(0.0, 0.4)) * 4, 0, 1)
        view = view * (1 - trunk[..., None]) + lin((58, 50, 40))[None, None] * trunk[..., None]
    view = np.asarray(Image.fromarray((lin_to_srgb(view) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
    Image.fromarray((view * 255).clip(0, 255).astype(np.uint8)).save(f'{out}/view_color.jpg', quality=92)
    # diplomas (0..1 across each): cream paper, a black-letter heading, lines, a gold seal, in a thin black frame
    for k in range(2):
        D_ = _rect_uv_texture(1024, 800, lambda im, dr: None, bg=(232, 224, 204)); dr = ImageDraw.Draw(D_)
        dr.rectangle([10, 10, 1013, 789], outline=(20, 18, 16), width=22)
        dr.rectangle([70, 70, 953, 729], outline=(150, 130, 90), width=3)
        dr.rectangle([220, 130, 804, 190], fill=(40, 34, 30))
        for j in range(7): dr.rectangle([180 + 20 * (j % 2), 250 + j * 46, 844 - 20 * (j % 2), 262 + j * 46], fill=(90, 84, 78))
        dr.ellipse([440, 590, 580, 730] if k else [130, 590, 270, 730], fill=(190, 150, 60), outline=(120, 90, 30), width=6)
        D_.save(f'{out}/diploma{k}.jpg', quality=92)
    # the botanical print: a white mat, a faint sepia drawing of a leafy stem
    P = _rect_uv_texture(900, 1100, lambda im, dr: None, bg=(236, 232, 222)); dr = ImageDraw.Draw(P)
    dr.rectangle([150, 160, 750, 940], fill=(228, 220, 200))
    pts = [(450 + 30 * math.sin(i / 9), 900 - i * 6) for i in range(120)]
    dr.line(pts, fill=(120, 96, 70), width=5)
    for i in range(8, 120, 13):
        x, y = pts[i]; sd = 1 if (i // 13) % 2 else -1
        dr.ellipse([x + (10 if sd > 0 else -150), y - 40, x + (150 if sd > 0 else -10), y + 10], outline=(130, 104, 76), width=4)
    P.save(f'{out}/botanical.jpg', quality=92)
    # books: 64 spines across in two rows (medical and analytic texts: dark cloth, gilt bands, white paperbacks)
    B = _rect_uv_texture(2048, 1024, lambda im, dr: None, bg=(20, 18, 16)); dr = ImageDraw.Draw(B)
    pal = [(70, 22, 22), (24, 40, 30), (24, 30, 56), (120, 96, 60), (210, 204, 190), (40, 36, 34), (150, 40, 30), (90, 70, 50), (200, 170, 110), (60, 80, 90)]
    for r in range(2):
        for i in range(64):
            x0 = i * 32; c = pal[rng.integers(len(pal))]; c = tuple(int(np.clip(v * rng.uniform(0.85, 1.15), 0, 255)) for v in c)
            dr.rectangle([x0 + 1, r * 512, x0 + 30, r * 512 + 511], fill=c)
            g = (200, 170, 90) if sum(c) < 300 else (40, 36, 34)
            for zb in (60, 440): dr.rectangle([x0 + 3, r * 512 + zb, x0 + 28, r * 512 + zb + 8], fill=g)
            dr.rectangle([x0 + 9, r * 512 + 120, x0 + 22, r * 512 + 300], fill=g)
    B.save(f'{out}/spines_color.jpg', quality=92)
    # magazines in the waiting room (an atlas of 4 x 2 covers)
    G = _rect_uv_texture(1024, 1024, lambda im, dr: None, bg=(236, 232, 224)); dr = ImageDraw.Draw(G)
    for i in range(4):
        for j in range(2):
            x0, y0 = i * 256, j * 512; c = pal[rng.integers(len(pal))]
            dr.rectangle([x0 + 10, y0 + 90, x0 + 245, y0 + 430], fill=tuple(int(v * 0.6 + 80) for v in c))
            dr.ellipse([x0 + 60, y0 + 160, x0 + 190, y0 + 330], fill=tuple(int(v) for v in rng.uniform(120, 230, 3)))
            dr.rectangle([x0 + 10, y0 + 18, x0 + 245, y0 + 78], fill=(190, 30, 30) if (i + j) % 2 else (20, 20, 24))
    G.save(f'{out}/magazine_color.jpg', quality=92)
    # the statue's bronze: a green patina, darker in the hollows (a noise the lightmap does not carry)
    pat = 0.7 + 0.5 * _noise(1024, 16, 31) + 0.2 * _noise(1024, 3, 32)
    _save(lin((62, 96, 84))[None, None] * pat[..., None], f'{out}/patina_color.jpg')
    # linen for the drum shades; the phantom ceiling
    tint(ph('rough_linen', 'Diffuse'), f'{out}/linen_color.jpg', (226, 214, 188), size=512, contrast=0.8)
    tint(ph('white_plaster_02', 'Diffuse'), f'{out}/ceiling_color.jpg', (214, 210, 200), size=512, contrast=0.4)


def breaking_bad(out):
    """Saul Goodman's office: a royal blue carpet, pale sage walls over an olive dado, the Constitution's first page as
    the bay's wallpaper (amber parchment), honey oak, oxblood and khaki and coral leathers, the gold damask sofa, red
    law books; the waiting room's beige tile and yellow walls, the parking lot behind the blinds seen through the
    lettered glass; framed photographs, the diploma, magazines."""
    import math
    from PIL import ImageDraw, ImageFont
    ph = lambda i, m: os.path.join(CACHE, 'polyhaven', i, f'{m}.png')
    acg = lambda i, m: os.path.join(CACHE, 'ambientcg', i, f'{i}_2K-JPG_{m}.jpg')
    lin = lambda c: srgb_to_lin(np.array(c, np.float32) / 255)
    rng = np.random.default_rng(57)
    S = 2048
    font = lambda name, size: ImageFont.truetype(f'C:/Windows/Fonts/{name}', size) if os.path.exists(f'C:/Windows/Fonts/{name}') else ImageFont.load_default()
    # the carpet: a dense royal blue loop pile, wall to wall
    tint(acg('Carpet012', 'Color'), f'{out}/carpet_color.jpg', (30, 46, 116), size=1024, contrast=0.75)
    copy(acg('Carpet012', 'NormalGL'), f'{out}/carpet_normal.jpg', size=1024)
    # the office's walls: flat paint over plaster, pale sage above, a dark olive dado below; the waiting room's warm yellow
    pl = _lum(ph('painted_plaster_wall', 'Diffuse'), 1024); pl = (pl / pl.mean()) ** 0.3
    mott = 0.95 + 0.05 * _noise(1024, 60, 5)
    for name, c in (('wall', (164, 166, 124)), ('dado', (86, 82, 50)), ('wait_wall', (210, 184, 128)), ('booth_wall', (196, 186, 160))):
        _save(lin(c)[None, None] * (pl * mott)[..., None], f'{out}/{name}_color.jpg')
    copy(ph('painted_plaster_wall', 'nor_gl'), f'{out}/wall_normal.jpg', size=1024)
    tint(ph('white_plaster_02', 'Diffuse'), f'{out}/ceiling_color.jpg', (220, 218, 210), size=512, contrast=0.4)
    # the Constitution: the National Archives' scan of page one, its parchment warmed to the set's amber; the margins trimmed
    C = Image.open(os.path.join(CACHE, 'commons', 'constitution_page1.jpg')).convert('RGB')
    w, h = C.size; C = C.crop((int(w * 0.035), int(h * 0.02), int(w * 0.975), int(h * 0.985))).resize((2048, 2560), Image.LANCZOS)
    c = srgb_to_lin(np.asarray(C, np.float32) / 255); l = c @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    paper = np.clip(l / np.percentile(l, 70), 0, 1.15)
    ink = np.clip(1 - paper, 0, 1) ** 0.8
    age = 0.88 + 0.16 * _noise(2048, 90, 41); age = np.vstack([age, age[:512]])     # the page is taller than square
    parch = lin((232, 192, 118))[None, None] * (paper ** 0.5 * age)[..., None]
    con = parch * (1 - ink[..., None]) + lin((70, 42, 22))[None, None] * ink[..., None]
    _save(con, f'{out}/constitution_color.jpg')
    # the desk and the second desk: honey oak, open-grained; the door and casings: dark stained walnut
    tint(ph('rosewood_veneer1', 'Diffuse'), f'{out}/oak_color.jpg', (128, 82, 44), size=1024, contrast=1.25)
    tint(ph('sapele_veneer', 'Diffuse'), f'{out}/walnut_color.jpg', (58, 34, 22), size=1024, contrast=1.15)
    copy(ph('sapele_veneer', 'nor_gl'), f'{out}/wood_normal.jpg', size=1024)
    # leathers: Saul's oxblood chair, the khaki-olive client chairs, the coral tub chairs
    tint(ph('leather_red_03', 'Diffuse'), f'{out}/oxblood_color.jpg', (78, 20, 18), size=1024, contrast=1.15)
    copy(ph('leather_red_03', 'nor_gl'), f'{out}/oxblood_normal.jpg', size=1024)
    tint(ph('brown_leather', 'Diffuse'), f'{out}/khaki_color.jpg', (124, 112, 76), size=1024, contrast=1.1)
    copy(ph('brown_leather', 'nor_gl'), f'{out}/khaki_normal.jpg', size=1024)
    tint(ph('leather_red_02', 'Diffuse'), f'{out}/coral_color.jpg', (190, 84, 70), size=1024, contrast=0.9)
    copy(ph('leather_red_02', 'nor_gl'), f'{out}/coral_normal.jpg', size=1024)
    # the sofa: a gold-brown damask (the jacquard's flowers, warmed, their contrast raised)
    tint(ph('floral_jacquard', 'Diffuse'), f'{out}/damask_color.jpg', (162, 120, 62), size=1024, contrast=1.6)
    copy(ph('floral_jacquard', 'nor_gl'), f'{out}/damask_normal.jpg', size=1024)
    # the waiting room: beige ceramic tile; its chairs' burgundy vinyl
    tint(ph('large_floor_tiles_02', 'Diffuse'), f'{out}/tile_color.jpg', (196, 178, 150), size=1024, contrast=0.8)
    copy(ph('large_floor_tiles_02', 'nor_gl'), f'{out}/tile_normal.jpg', size=1024)
    tint(ph('velour_velvet', 'Diffuse'), f'{out}/vinyl_color.jpg', (96, 26, 30), size=512, contrast=0.5)
    # law books: 64 spines across in two rows, red and oxblood buckram with black labels and gilt bands, some green,
    # some tan calf (the reporters), a few white binders
    B = _rect_uv_texture(2048, 1024, lambda im, dr: None, bg=(20, 16, 14)); dr = ImageDraw.Draw(B)
    pal = [(150, 26, 22), (128, 20, 20), (170, 40, 30), (110, 18, 16), (24, 64, 40), (176, 132, 80), (150, 26, 22), (128, 20, 20), (220, 214, 200), (60, 24, 20)]
    for r in range(2):
        for i in range(64):
            x0 = i * 32; c = pal[rng.integers(len(pal))]; c = tuple(int(np.clip(v * rng.uniform(0.85, 1.12), 0, 255)) for v in c)
            dr.rectangle([x0 + 1, r * 512, x0 + 30, r * 512 + 511], fill=c)
            if sum(c) > 500: continue
            g = (206, 172, 92)
            for zb in (50, 70, 430, 450): dr.rectangle([x0 + 3, r * 512 + zb, x0 + 28, r * 512 + zb + 6], fill=g)
            dr.rectangle([x0 + 6, r * 512 + 130, x0 + 25, r * 512 + 200], fill=(18, 16, 14)); dr.rectangle([x0 + 6, r * 512 + 260, x0 + 25, r * 512 + 300], fill=(18, 16, 14))
            dr.rectangle([x0 + 9, r * 512 + 145, x0 + 22, r * 512 + 150], fill=g); dr.rectangle([x0 + 9, r * 512 + 160, x0 + 22, r * 512 + 164], fill=g)
    B.save(f'{out}/lawbooks_color.jpg', quality=92)
    # the file boxes' fronts (white, a hand hole, a label); the diploma (University of American Samoa, in a gilt frame)
    F = _rect_uv_texture(512, 320, lambda im, dr: None, bg=(232, 230, 222)); dr = ImageDraw.Draw(F)
    dr.rounded_rectangle([196, 40, 316, 80], 18, fill=(60, 58, 54)); dr.rectangle([120, 140, 392, 230], outline=(140, 136, 130), width=4)
    for j in range(3): dr.rectangle([140, 160 + j * 22, 360 - 40 * j, 168 + j * 22], fill=(70, 70, 76))
    F.save(f'{out}/filebox_color.jpg', quality=92)
    D_ = _rect_uv_texture(1024, 800, lambda im, dr: None, bg=(236, 228, 206)); dr = ImageDraw.Draw(D_)
    dr.rectangle([60, 60, 963, 739], outline=(150, 120, 60), width=4)
    dr.text((512, 170), 'University of American Samoa', fill=(30, 26, 22), font=font('timesbd.ttf', 58), anchor='mm')
    dr.text((512, 270), 'Saul Goodman', fill=(30, 26, 22), font=font('timesi.ttf', 64), anchor='mm')
    dr.text((512, 350), 'Juris Doctor', fill=(40, 36, 30), font=font('times.ttf', 44), anchor='mm')
    for j in range(4): dr.rectangle([220 + 30 * (j % 2), 420 + j * 34, 804 - 30 * (j % 2), 428 + j * 34], fill=(110, 100, 88))
    dr.ellipse([440, 580, 584, 724], fill=(196, 40, 36), outline=(150, 20, 20), width=6)
    D_.save(f'{out}/diploma.jpg', quality=92)
    # photographs of Saul with people (soft, warm colour snapshots); the landscape over the sofa (a desert mesa at dusk)
    for k in range(4):
        P = np.zeros((512, 640, 3), np.float32); yy, xx = np.mgrid[0:512, 0:640].astype(np.float32)
        P[:] = lin(tuple(int(v) for v in rng.uniform(60, 160, 3)))[None, None] * (0.8 + 0.4 * _noise(640, 60, 80 + k)[:512, :640])[..., None]
        for j, cx in enumerate((230, 410)):
            body = (((xx - cx) / 90) ** 2 + ((yy - 470) / 220) ** 2) < 1; head = (((xx - cx) / 42) ** 2 + ((yy - 200) / 52) ** 2) < 1
            P[body] = lin((36, 34, 40) if j else tuple(int(v) for v in rng.uniform(40, 200, 3)))
            P[head] = lin((214, 168, 140)) * (0.9 + 0.2 * j)
        P = np.asarray(Image.fromarray((lin_to_srgb(P) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4)))
        Image.fromarray(P).save(f'{out}/photo{k}.jpg', quality=90)
    V = 1024; yy, xx = np.mgrid[0:V, 0:V].astype(np.float32) / V
    land = np.where((yy < 0.55)[..., None], lin((230, 150, 90)) * (1 - 0.6 * yy[..., None]), lin((120, 70, 40)) * (0.8 + 0.3 * _noise(V, 30, 51)[..., None]))
    mesa = (yy > 0.4 - 0.12 * ((xx > 0.25) & (xx < 0.7))) & (yy < 0.56)
    land = np.where(mesa[..., None], lin((96, 48, 36)), land)
    _save(land, f'{out}/landscape.jpg')
    # the storefront seen from inside: the parking lot in hard Albuquerque sun beyond the glass, the Sandias on the
    # horizon, out of focus; on the glass, the red lettering read backwards (SAUL GOODMAN / ATTORNEY AT LAW)
    W_, H_ = 2048, 1024; yy, xx = np.mgrid[0:H_, 0:W_].astype(np.float32); yy /= H_; xx /= W_
    sky = lin((150, 186, 226)) * (1 - 0.4 * yy[..., None]) + lin((230, 236, 240)) * 0.4 * yy[..., None]
    mtn = yy > 0.34 - 0.06 * np.sin(xx * 5.3 + 1) - 0.03 * np.sin(xx * 13)
    view = np.where(mtn[..., None], lin((120, 116, 128)), sky)
    lot = yy > 0.5
    view = np.where(lot[..., None], lin((118, 112, 104)) * (0.9 + 0.2 * _noise(W_, 20, 61)[:H_, :W_])[..., None], view)
    for k in range(9):   # parked cars, bright bodies and dark glass
        x0 = rng.uniform(0.0, 0.92); cw = rng.uniform(0.07, 0.1)
        car = (xx > x0) & (xx < x0 + cw) & (yy > 0.56) & (yy < 0.7)
        view = np.where(car[..., None], lin(tuple(int(v) for v in rng.uniform(60, 240, 3))), view)
        view = np.where((car & (yy < 0.62) & (xx > x0 + cw * 0.15) & (xx < x0 + cw * 0.85))[..., None], lin((40, 46, 52)), view)
    view = np.asarray(Image.fromarray((lin_to_srgb(view) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10)))
    I = Image.fromarray(view); dr = ImageDraw.Draw(I)
    txt = Image.new('RGBA', (W_, H_), (0, 0, 0, 0)); dt = ImageDraw.Draw(txt)
    dt.text((W_ / 2, H_ * 0.47), 'SAUL GOODMAN', fill=(200, 28, 26, 255), font=font('arialbd.ttf', 230), anchor='mm', stroke_width=8, stroke_fill=(250, 250, 246, 255))
    dt.text((W_ / 2, H_ * 0.68), 'ATTORNEY AT LAW', fill=(250, 250, 246, 255), font=font('arialbd.ttf', 120), anchor='mm', stroke_width=5, stroke_fill=(200, 28, 26, 255))
    dt.text((W_ / 2, H_ * 0.82), '(505) 165-CALL', fill=(200, 28, 26, 255), font=font('arialbd.ttf', 80), anchor='mm')
    txt = txt.transpose(Image.FLIP_LEFT_RIGHT)                       # read from inside, backwards
    I.paste(txt, (0, 0), txt); I.save(f'{out}/storefront_view.jpg', quality=92)
    # the brass plaque by the door; Francesca's monitor; magazines
    Pq = _rect_uv_texture(512, 256, lambda im, dr: None, bg=(176, 140, 64)); dr = ImageDraw.Draw(Pq)
    dr.rectangle([10, 10, 501, 245], outline=(110, 84, 30), width=8)
    dr.text((256, 100), 'SAUL GOODMAN', fill=(40, 30, 14), font=font('timesbd.ttf', 56), anchor='mm')
    dr.text((256, 170), '& ASSOCIATES', fill=(40, 30, 14), font=font('timesbd.ttf', 40), anchor='mm')
    Pq.save(f'{out}/plaque.jpg', quality=92)
    Mn = _rect_uv_texture(512, 384, lambda im, dr: None, bg=(30, 70, 150)); dr = ImageDraw.Draw(Mn)
    dr.rectangle([0, 360, 512, 384], fill=(200, 200, 204)); dr.rectangle([40, 60, 300, 300], fill=(236, 236, 240))
    for j in range(8): dr.rectangle([60, 80 + j * 26, 280 - 20 * (j % 3), 92 + j * 26], fill=(80, 80, 90))
    Mn.save(f'{out}/monitor.jpg', quality=92)
    G = _rect_uv_texture(1024, 1024, lambda im, dr: None, bg=(236, 232, 224)); dr = ImageDraw.Draw(G)
    mp = [(190, 40, 40), (30, 60, 140), (240, 200, 60), (40, 120, 70), (20, 20, 24), (220, 110, 40)]
    for i in range(4):
        for j in range(2):
            x0, y0 = i * 256, j * 512; c = mp[rng.integers(len(mp))]
            dr.rectangle([x0 + 10, y0 + 90, x0 + 245, y0 + 430], fill=tuple(int(v * 0.6 + 80) for v in c))
            dr.ellipse([x0 + 60, y0 + 160, x0 + 190, y0 + 330], fill=tuple(int(v) for v in rng.uniform(120, 230, 3)))
            dr.rectangle([x0 + 10, y0 + 18, x0 + 245, y0 + 78], fill=mp[rng.integers(len(mp))])
    G.save(f'{out}/magazine_color.jpg', quality=92)
    # the bronze (Lady Justice, the scales, the lamps' brass) carries no texture; linen for the lamp shades
    tint(ph('rough_linen', 'Diffuse'), f'{out}/linen_color.jpg', (232, 220, 192), size=512, contrast=0.8)


def the_godfather(out):
    """Don Corleone's study on the wedding day: dark-stained boards, mahogany panelling and the carved desk, dusty
    rose damask above the wainscot, the olive-gold leather of the Don's chair and the black of the others, the Persian
    vase carpet; books, the family's photographs on the mantel, the crest-framed print; the hall's cream paper with red
    sprays and its red runner; the garden in the sun, beyond the shutters and the glass of the front door."""
    import math
    from PIL import ImageDraw
    ph = lambda i, m: os.path.join(CACHE, 'polyhaven', i, f'{m}.png')
    lin = lambda c: srgb_to_lin(np.array(c, np.float32) / 255)
    rng = np.random.default_rng(72)
    # the floor: narrow boards stained almost black-brown, waxed
    tint(ph('wooden_floor_02', 'Diffuse'), f'{out}/floor_color.jpg', (62, 40, 26), size=2048, contrast=1.15)
    copy(ph('wooden_floor_02', 'nor_gl'), f'{out}/floor_normal.jpg', size=1024)
    # panelling, shutters, casings and the hall's wainscot: dark lacquered mahogany; the desk a redder, figured mahogany
    tint(ph('lacquered_cherry_wood', 'Diffuse'), f'{out}/panel_color.jpg', (54, 30, 20), size=1024, contrast=1.2)
    copy(ph('lacquered_cherry_wood', 'nor_gl'), f'{out}/panel_normal.jpg', size=1024)
    tint(ph('rosewood_veneer1', 'Diffuse'), f'{out}/mahogany_color.jpg', (74, 36, 22), size=1024, contrast=1.3)
    copy(ph('sapele_veneer', 'nor_gl'), f'{out}/wood_normal.jpg', size=1024)
    # the damask paper above the wainscot: the jacquard's flowers on a dusty rose ground
    d = np.asarray(Image.open(ph('floral_jacquard', 'Diffuse')).convert('RGB'), np.float32) / 255
    h, w = d.shape[:2]; d = d[:, :min(w, h)] if w > h else d[:w]                     # a square, whole repeat
    dl = srgb_to_lin(d) @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    rel = np.asarray(Image.fromarray(((dl / dl.max()) * 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS), np.float32) / 255
    rel = (rel / rel.mean()) ** 1.5
    mott = 0.94 + 0.08 * _noise(1024, 70, 9)
    _save(lin((176, 120, 106))[None, None] * (0.78 + 0.22 * rel * mott)[..., None], f'{out}/damask_color.jpg')
    # leathers: the Don's chair olive-gold, the club chair and the chesterfield black, the side chairs' seats brown
    tint(ph('leather_white', 'Diffuse'), f'{out}/olive_leather_color.jpg', (92, 80, 46), size=1024, contrast=1.3)
    copy(ph('leather_white', 'nor_gl'), f'{out}/olive_leather_normal.jpg', size=1024)
    tint(ph('brown_leather', 'Diffuse'), f'{out}/black_leather_color.jpg', (22, 20, 19), size=1024, contrast=1.1)
    copy(ph('brown_leather', 'nor_gl'), f'{out}/leather_normal.jpg', size=1024)
    tint(ph('brown_leather', 'Diffuse'), f'{out}/brown_leather_color.jpg', (72, 40, 24), size=1024, contrast=1.1)
    # the carpet: the Met's 17th-century vase carpet, its margin trimmed, a shade darker under the Don's low light
    C = Image.open(os.path.join(CACHE, 'met', 'vase_carpet.jpg')).convert('RGB')
    a = np.asarray(C, np.float32) / 255; m = a.mean(-1) < 0.55                        # the rug, not the photo's grey ground
    rows, cols = np.where(m.mean(1) > 0.6)[0], np.where(m.mean(0) > 0.6)[0]
    iw, ih = (cols.max() - cols.min()) * 0.015, (rows.max() - rows.min()) * 0.012   # the photo is a little askew: inset
    C = C.crop((int(cols.min() + iw), int(rows.min() + ih), int(cols.max() - iw), int(rows.max() - ih)))
    C = C.resize((1236, 2048), Image.LANCZOS).transpose(Image.ROTATE_90)            # long side across the room
    c = srgb_to_lin(np.asarray(C, np.float32) / 255) * 0.82
    _save(c, f'{out}/rug_color.jpg')
    copy(ph('velour_velvet', 'nor_gl'), f'{out}/pile_normal.jpg', size=512)
    # the hall: a cream paper with sprays of red flowers and green leaves (as on the stair), its red velvet runner
    S = 1024; P = np.ones((S, S, 3), np.float32) * lin((214, 196, 160))[None, None] * (0.94 + 0.08 * _noise(S, 40, 3))[..., None]
    I = Image.fromarray((lin_to_srgb(P) * 255).astype(np.uint8)); dr = ImageDraw.Draw(I)
    for j in range(4):
        for i in range(4):
            cx, cy = (i + 0.5 + 0.5 * (j % 2)) * S / 4 % S, (j + 0.5) * S / 4
            for k in range(7):                                                        # leaves round the spray
                a_ = k * 0.9 + j; lx, ly = cx + 34 * math.cos(a_), cy + 30 * math.sin(a_)
                dr.ellipse([lx - 14, ly - 6, lx + 14, ly + 6], fill=(92, 112, 64))
            for k in range(5):                                                        # the blooms
                bx, by = cx + rng.uniform(-22, 22), cy + rng.uniform(-18, 18); r = rng.uniform(9, 14)
                dr.ellipse([bx - r, by - r, bx + r, by + r], fill=(176, 52, 38)); dr.ellipse([bx - r / 3, by - r / 3, bx + r / 3, by + r / 3], fill=(120, 30, 24))
    I.save(f'{out}/hall_paper_color.jpg', quality=92)
    tint(ph('velour_velvet', 'Diffuse'), f'{out}/runner_color.jpg', (104, 22, 24), size=512, contrast=0.6)
    tint(ph('white_plaster_02', 'Diffuse'), f'{out}/ceiling_color.jpg', (206, 196, 176), size=512, contrast=0.4)
    tint(ph('rough_linen', 'Diffuse'), f'{out}/linen_color.jpg', (236, 216, 178), size=512, contrast=0.8)
    tint(ph('rough_linen', 'Diffuse'), f'{out}/red_shade_color.jpg', (150, 34, 26), size=512, contrast=0.8)
    # books: two rows of 64 spines, oxblood, bottle green, tan calf and black, gilt bands and labels
    B = _rect_uv_texture(2048, 1024, lambda im, dr: None, bg=(18, 14, 12)); dr = ImageDraw.Draw(B)
    pal = [(110, 26, 20), (90, 20, 18), (30, 52, 34), (24, 40, 30), (150, 104, 60), (120, 80, 46), (34, 30, 28), (70, 40, 26), (130, 34, 24)]
    for r in range(2):
        for i in range(64):
            x0 = i * 32; c_ = pal[rng.integers(len(pal))]; c_ = tuple(int(np.clip(v * rng.uniform(0.8, 1.15), 0, 255)) for v in c_)
            dr.rectangle([x0 + 1, r * 512, x0 + 30, r * 512 + 511], fill=c_)
            g = (190, 152, 80)
            for zb in (40, 60, 440, 460): dr.rectangle([x0 + 3, r * 512 + zb, x0 + 28, r * 512 + zb + 5], fill=g)
            if rng.random() < 0.6: dr.rectangle([x0 + 6, r * 512 + 120, x0 + 25, r * 512 + 180], fill=(16, 14, 12)); dr.rectangle([x0 + 9, r * 512 + 140, x0 + 22, r * 512 + 144], fill=g)
    B.save(f'{out}/books_color.jpg', quality=92)
    # the family's photographs: soft sepia and grey portraits, one or two figures against a pale studio ground
    for k in range(5):
        Q = np.zeros((640, 512, 3), np.float32); yy, xx = np.mgrid[0:640, 0:512].astype(np.float32)
        tone = lin((150, 128, 100)) if k % 2 == 0 else lin((140, 138, 132))
        Q[:] = tone[None, None] * (0.85 + 0.3 * (1 - yy / 640))[..., None]
        for j, cx in enumerate((256,) if k % 3 else (180, 330)):
            body = (((xx - cx) / 110) ** 2 + ((yy - 600) / 260) ** 2) < 1; head = (((xx - cx) / 48) ** 2 + ((yy - 290) / 60) ** 2) < 1
            Q[body] = tone * 0.22; Q[head] = tone * (0.75 + 0.1 * j)
            hair = head & (yy < 270); Q[hair] = tone * 0.15
        Q = np.asarray(Image.fromarray((lin_to_srgb(Q) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)))
        Image.fromarray(Q).save(f'{out}/photo{k}.jpg', quality=90)
    # the crest-framed print over the cabinet: figures in gold on a red ground
    Pr = _rect_uv_texture(768, 256, lambda im, dr: None, bg=(150, 34, 28)); dr = ImageDraw.Draw(Pr)
    for k in range(9):
        x0 = 50 + k * 76; dr.ellipse([x0, 90, x0 + 40, 130], fill=(214, 186, 120)); dr.rectangle([x0 + 6, 125, x0 + 34, 200], fill=(214, 186, 120))
    dr.rectangle([8, 8, 759, 247], outline=(210, 180, 110), width=6); Pr.save(f'{out}/crest_print.jpg', quality=92)
    # the garden in the afternoon sun, through louvers and sheers: blown out, warm, green below, a striped awning, the
    # wedding's pinks and whites; seen only by the camera (the light is the sun's)
    W_, H_ = 2048, 1024; yy, xx = np.mgrid[0:H_, 0:W_].astype(np.float32); yy /= H_; xx /= W_
    sky = lin((255, 244, 214)) * (1.0 - 0.15 * yy[..., None])
    trees = yy > 0.18 + 0.1 * np.sin(xx * 9 + 1) * np.sin(xx * 3.1) + 0.05 * _noise(W_, 30, 7)[:H_, :W_]
    view = np.where(trees[..., None], lin((150, 170, 92)) * (0.7 + 0.5 * _noise(W_, 12, 8)[:H_, :W_])[..., None], sky)
    awning = (yy > 0.42) & (yy < 0.5) & (xx > 0.2) & (xx < 0.85)
    view = np.where(awning[..., None], np.where(((xx * 60) % 2 < 1)[..., None], lin((238, 232, 214)), lin((62, 110, 70))), view)
    lawn = yy > 0.68
    view = np.where(lawn[..., None], lin((128, 156, 70)) * (0.85 + 0.25 * _noise(W_, 20, 9)[:H_, :W_])[..., None], view)
    for k in range(140):                                                             # the guests
        x0 = rng.uniform(0, 1); y0 = rng.uniform(0.52, 0.8); r = rng.uniform(0.006, 0.012)
        dot = ((xx - x0) / (r * 0.6)) ** 2 + ((yy - y0) / (r * 2.4)) ** 2 < 1
        view = np.where(dot[..., None], lin(tuple(int(v) for v in [(232, 170, 176), (240, 236, 226), (40, 36, 34), (200, 120, 110)][k % 4])), view)
    view = np.asarray(Image.fromarray((lin_to_srgb(view) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9)))
    Image.fromarray(view).save(f'{out}/garden_view.jpg', quality=92)
    # the hall mirror: old silvering, dark and smoky, a little foxed (the model's glass is white in its colour map and
    # gets its look from its metal map, which the room drops: left white it reads as a blank)
    m = os.path.join(CACHE, 'polyhaven', 'ornate_mirror_01', 'textures', 'ornate_mirror_01_')
    D = np.asarray(Image.open(m + 'diff_1k.jpg').convert('RGB'), np.float32)
    A = np.asarray(Image.open(m + 'arm_1k.jpg').convert('RGB'), np.float32) / 255
    glass = ((A[..., 2] > 0.5) & (A[..., 1] < 0.25)).astype(np.uint8) * 255
    k = np.asarray(Image.fromarray(glass).filter(ImageFilter.GaussianBlur(1.5)), np.float32)[..., None] / 255
    n = _noise(1024, 90, 11)[..., None]; spots = np.clip((150 - D.mean(-1, keepdims=True)) / 80, 0, 1)
    smoke = np.array((34, 31, 27), np.float32) * (0.8 + 0.35 * n) + spots * 40
    Image.fromarray((D * (1 - k) + smoke * k).clip(0, 255).astype(np.uint8)).save(f'{out}/mirror_color.jpg', quality=92)


def game_of_thrones(out):
    """The Red Keep's throne room in King Robert's day: warm red-brown ashlar walls, honey sandstone in the arches,
    plinths and colonnettes, rough near-black stone in the dais, cream marble underfoot; the columns' salmon plaster
    with grey-green vines climbing it; the tall stained-glass window of stags behind the throne; the iron, wax and oak
    of the candelabra and the doors."""
    import math
    from PIL import ImageDraw
    ph = lambda i, m: os.path.join(CACHE, 'polyhaven', i, f'{m}.png')
    lin = lambda c: srgb_to_lin(np.array(c, np.float32) / 255)
    rng = np.random.default_rng(1105)
    # the walls: ashlar 4 m square at 2 mm a texel, courses 0.32 m, blocks 0.5-1.0 m, each its own shade of the set's
    # painted red-brown stone; the stone_block_wall's grain over it, the joints sunk and darker
    S = 2048; px = S / 4.0
    grain = _lum(ph('stone_block_wall', 'Diffuse'), S); grain = (grain / grain.mean()) ** 0.55
    tone = np.zeros((S, S, 3), np.float32); joint = np.zeros((S, S), np.float32)
    pal = [(118, 86, 68), (108, 78, 62), (126, 92, 72), (100, 74, 60), (132, 98, 78), (112, 84, 66), (96, 70, 56), (140, 106, 84)]
    course = int(0.3 * px)
    for r in range(S // course + 1):
        y0 = r * course; x = -rng.uniform(0, 0.8) * px
        while x < S:
            w = rng.uniform(0.38, 0.7) * px; c = lin(pal[rng.integers(len(pal))]) * rng.uniform(0.92, 1.08)
            for xs in ((int(x), int(x + w)),):
                a, b = max(xs[0], 0), min(xs[1], S); tone[y0:y0 + course, a:b] = c
                joint[y0:y0 + course, max(a, 0):max(a, 0) + 3] = 1; joint[y0:y0 + 3, a:b] = 1
            x += w
    joint = np.asarray(Image.fromarray((joint * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255
    wall = tone * grain[..., None] * (1 - 0.55 * joint[..., None]) * (0.93 + 0.12 * _noise(S, 60, 3))[..., None]
    _save(wall, f'{out}/ashlar_color.jpg')
    hgt = 1 - joint + 0.25 * (grain - 1)
    _normal_from_height(hgt.astype(np.float32), 2.2).save(f'{out}/ashlar_normal.jpg', quality=92)
    # honey sandstone (arches, plinths, colonnettes, the doors' surrounds)
    tint(ph('sandstone_blocks_08', 'Diffuse'), f'{out}/sandstone_color.jpg', (176, 138, 96), size=1024, contrast=1.15)
    copy(ph('sandstone_blocks_08', 'nor_gl'), f'{out}/sandstone_normal.jpg', size=1024)
    # the dais: rough dark stone blocks, almost black, a little warm
    tint(ph('medieval_blocks_03', 'Diffuse'), f'{out}/dais_color.jpg', (44, 39, 36), size=1024, contrast=1.35)
    copy(ph('medieval_blocks_03', 'nor_gl'), f'{out}/dais_normal.jpg', size=1024)
    # the floor: cream marble slabs, warm; the inlaid bands a dark grey-brown marble
    tint(ph('marble_01', 'Diffuse'), f'{out}/marble_color.jpg', (206, 184, 146), size=2048, contrast=1.25)
    copy(ph('marble_01', 'nor_gl'), f'{out}/marble_normal.jpg', size=1024)
    tint(ph('marble_01', 'Diffuse'), f'{out}/marble_dark_color.jpg', (58, 50, 44), size=1024, contrast=1.6)
    # the columns: salmon-ochre plaster, the vines climbing it in grey-green with five-lobed leaves (u: once round a
    # 1.2 m column, 3.77 m; v: 3.77 m up), raised a little (the normal map)
    S = 2048; P = np.ones((S, S, 3), np.float32) * lin((196, 132, 96))[None, None] * (0.9 + 0.16 * _noise(S, 50, 4))[..., None]
    P *= (_lum(ph('painted_plaster_wall', 'Diffuse'), S) / 0.5).clip(0.75, 1.25)[..., None] ** 0.5
    V = Image.new('L', (S, S), 0); dv = ImageDraw.Draw(V)
    def leaf(cx, cy, r, ang):
        pts = []
        for k in range(81):                                                          # five pointed lobes, the vine leaf's
            t = 2 * math.pi * k / 80; tri = 1 - abs(((5 * t / (2 * math.pi)) % 1) * 2 - 1)
            rr = r * (0.6 + 0.4 * tri ** 0.8) * (0.75 if abs(math.sin(t / 2)) < 0.2 else 1.0)
            pts.append((cx + rr * math.cos(t + ang), cy + rr * math.sin(t + ang)))
        dv.polygon(pts, fill=255)
    for s in range(4):                                                               # four stems, each winding up
        ph0 = s / 4 + rng.uniform(-0.04, 0.04); pts = []
        for k in range(400):
            v = k / 399; u = (ph0 + 0.25 * math.sin(2 * math.pi * (v * 1.5 + s * 0.3))) % 1.0
            pts.append((u * S, (1 - v) * S))
        for a, b in zip(pts, pts[1:]):
            if abs(a[0] - b[0]) < S / 2: dv.line([a, b], fill=255, width=13)
        for k in range(0, 400, 17):                                                  # leaves and tendrils off the stem
            x0, y0 = pts[k]; side = 1 if (k // 17) % 2 else -1
            lx, ly = x0 + side * rng.uniform(50, 95), y0 - rng.uniform(10, 60)
            dv.line([(x0, y0), (lx, ly)], fill=255, width=7); leaf(lx, ly, rng.uniform(46, 70), rng.uniform(0, 6.28))
            if rng.random() < 0.5:
                cx_, cy_ = x0 - side * 30, y0 - 40
                dv.arc([cx_ - 22, cy_ - 22, cx_ + 22, cy_ + 22], 0, 270, fill=255, width=4)
    v = np.asarray(V.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    vine = lin((70, 78, 64)) * (0.85 + 0.3 * _noise(S, 6, 5))[..., None]
    _save(P * (1 - v[..., None]) + vine * v[..., None], f'{out}/column_color.jpg')
    _normal_from_height(np.asarray(V.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255, 3.0).save(f'{out}/column_normal.jpg', quality=92)
    # the stag window: 1.5 x 5.2 m of glass in lead cames, a forest of greens and ambers, a sky of blue at the top, two
    # stags rearing face to face in the middle (only its lower half shows over the throne, under the cut)
    Wd, Hd = 440, 1520; G = np.zeros((Hd, Wd, 3), np.float32); yy, xx = np.mgrid[0:Hd, 0:Wd].astype(np.float32)
    cells = rng.uniform(0, 1, (300, 2)) * (Wd, Hd)
    d2 = ((xx[..., None] - cells[:, 0]) ** 2 + ((yy[..., None] - cells[:, 1]) * 0.8) ** 2)
    idx = d2.argmin(-1); srt = np.sort(d2, -1); lead = (np.sqrt(srt[..., 1]) - np.sqrt(srt[..., 0])) < 2.6
    greens = [(46, 120, 52), (88, 150, 48), (30, 92, 64), (140, 170, 60), (60, 130, 90)]
    ambers = [(220, 150, 40), (196, 104, 30), (236, 190, 70), (170, 70, 24)]
    blues = [(60, 110, 190), (90, 150, 210), (40, 70, 150)]
    colours = np.zeros((len(cells), 3), np.float32)
    for i, (cx, cy) in enumerate(cells):
        band = cy / Hd
        pal_ = blues if band < 0.14 else (ambers if (band > 0.93 or rng.random() < 0.26) else greens)
        colours[i] = lin(pal_[rng.integers(len(pal_))])
    G = colours[idx]
    Im = Image.fromarray((lin_to_srgb(G) * 255).astype(np.uint8)); dr = ImageDraw.Draw(Im)
    def stag(cx, base, s, flip):
        f = -1 if flip else 1; X = lambda x: cx + f * x * s; Y = lambda y: base - y * s
        body = [(X(-60), Y(160)), (X(10), Y(190)), (X(70), Y(230)), (X(80), Y(260)), (X(60), Y(270)), (X(20), Y(240)), (X(-50), Y(220)),
                (X(-80), Y(200)), (X(-90), Y(150)), (X(-80), Y(70)), (X(-60), Y(0)), (X(-45), Y(0)), (X(-55), Y(80)), (X(-30), Y(120)), (X(0), Y(110)),
                (X(10), Y(40)), (X(25), Y(40)), (X(20), Y(140)), (X(40), Y(180))]
        dr.polygon(body, fill=(26, 22, 20))
        hx, hy = X(78), Y(265)
        for a in (-0.4, 0.15, 0.7):                                                   # the antlers
            for b in (0.0, 0.5):
                x1 = hx + f * 60 * s * math.cos(1.2 + a + b); y1 = hy - 90 * s * math.sin(1.2 + a + b) - 20 * s
                dr.line([(hx, hy), (x1, y1)], fill=(26, 22, 20), width=max(2, int(7 * s)))
    stag(Wd * 0.3, Hd * 0.955, 0.95, False); stag(Wd * 0.7, Hd * 0.955, 0.95, True)        # in the lower part, the one under the cut
    Gs = np.asarray(Im, np.float32) / 255
    Gs[lead] = (0.05, 0.045, 0.04)
    for x0 in (0, Wd - 14):                                                           # the frame's iron edges
        Gs[:, x0:x0 + 14] = 0.05
    for y0 in range(0, Hd, Hd // 9): Gs[y0:y0 + 6] = 0.05                             # saddle bars
    Image.fromarray((Gs * 255).astype(np.uint8)).save(f'{out}/stag_window.jpg', quality=94)
    # oak (the doors), black iron (candelabra), wax (the candles)
    tint(ph('stone_block_wall', 'Diffuse'), f'{out}/passage_color.jpg', (74, 56, 44), size=1024, contrast=1.2)


def succession(out):
    """The Grand Ballroom at Oheka dressed as the Roys' hunting lodge: oak strips with walnut bands, cream boiserie,
    walnut for the table, doors and chairs, cognac leather, the fireplace's cream stone, rose-tan veined marble slips and
    sooty brick, champagne silk drapes, the brocade runner, a dark rug with a pale trellis, Courbet's stags
    over the mantel, the lamps' parchment shades."""
    from PIL import ImageDraw
    ph = lambda i, m: os.path.join(CACHE, 'polyhaven', i, f'{m}.png')
    lin = lambda c: srgb_to_lin(np.array(c, np.float32) / 255)
    rng = np.random.default_rng(2019)
    # the floor: narrow oak strips (7 cm, a metre or two long, staggered), the veneer's grain in each, a little honey
    # and amber between them; one tile is 1 m square
    S = 2048; g = _lum(ph('oak_veneer_01', 'Diffuse'), S); g = g / g.mean()
    n_strips = 14; F = np.zeros((S, S), np.float32); seams = np.zeros((S, S), np.float32)
    w = S // n_strips
    for i in range(n_strips):
        y0 = i * w; off = int(rng.integers(0, S)); x = 0
        cuts = [0]
        while cuts[-1] < S: cuts.append(cuts[-1] + int(rng.uniform(0.6, 1.4) * S))
        for a, b in zip(cuts, cuts[1:]):
            tone = rng.uniform(0.86, 1.14); src = np.roll(g, int(rng.integers(0, S)), axis=1)[(y0 + int(rng.integers(0, S // 2))) % S:][:w]
            if src.shape[0] < w: src = np.vstack([src, g[:w - src.shape[0]]])
            xs = (np.arange(a, min(b, a + S)) + off) % S
            F[y0:y0 + w, xs] = src[:, :len(xs)] * tone
            seams[y0:y0 + w, xs[0]:xs[0] + 3] = 1
        seams[y0:y0 + 2, :] = 1
    F = np.clip(F, 0.4, 1.8)
    col = lin((150, 100, 58))[None, None] * F[..., None] * (1 - 0.55 * seams[..., None])
    _save(col, f'{out}/floor_color.jpg')
    copy(ph('oak_veneer_01', 'nor_gl'), f'{out}/floor_normal.jpg', size=1024)
    # walnut: the bands in the floor, the table, the doors, the chairs' frames
    tint(ph('american_walnut_veneer', 'Diffuse'), f'{out}/walnut_color.jpg', (64, 40, 26), size=1024, contrast=1.5)
    copy(ph('american_walnut_veneer', 'nor_gl'), f'{out}/walnut_normal.jpg', size=1024)
    # the boiserie: cream paint over plaster, a faint mottle
    tint(ph('white_plaster_02', 'Diffuse'), f'{out}/wall_color.jpg', (214, 198, 164), size=1024, contrast=0.18)
    copy(ph('white_plaster_02', 'nor_gl'), f'{out}/wall_normal.jpg', size=1024)
    # the fireplace: a cream limestone, the marble slips round the opening rose-tan with darker veins, the firebox's
    # brick sooted toward its top
    tint(ph('marble_01', 'Diffuse'), f'{out}/stone_color.jpg', (206, 190, 158), size=1024, contrast=0.5)
    S = 1024; yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    def smooth_noise(cells, seed):
        r = np.random.default_rng(seed).random((cells, cells)).astype(np.float32)
        return np.asarray(Image.fromarray((r * 255).astype(np.uint8)).resize((S, S), Image.BICUBIC), np.float32) / 255
    warp = smooth_noise(4, 4) * 1.1 + smooth_noise(12, 5) * 0.25 + smooth_noise(40, 6) * 0.05
    vein = np.clip(1 - np.abs(np.sin((xx * 1.1 + yy * 0.6 + warp) * np.pi * 2.6)) / 0.045, 0, 1) * np.clip(smooth_noise(6, 9) * 1.6 - 0.2, 0, 1)
    cloud = 0.82 + 0.3 * smooth_noise(10, 7) + 0.08 * smooth_noise(60, 8)
    m = lin((164, 124, 96))[None, None] * cloud[..., None] * (1 - 0.6 * vein[..., None])
    _save(m, f'{out}/marble_color.jpg')
    b = _lum(ph('red_brick_03', 'Diffuse'), 1024); b = b / b.mean()
    soot = np.linspace(0.35, 1.0, 1024)[::-1][:, None] ** 0.8
    _save(lin((112, 64, 44))[None, None] * np.clip(b, 0.3, 2.0)[..., None] * soot[..., None], f'{out}/brick_color.jpg')
    copy(ph('red_brick_03', 'nor_gl'), f'{out}/brick_normal.jpg', size=1024)
    # leather: the chairs' cognac, worn lighter on the arms and seats by the grain
    tint(ph('brown_leather', 'Diffuse'), f'{out}/leather_color.jpg', (118, 66, 36), size=1024, contrast=1.15)
    copy(ph('brown_leather', 'nor_gl'), f'{out}/leather_normal.jpg', size=1024)
    # cloth: the drapes' champagne silk, the lamp shades' parchment, the runner's gold-brown brocade
    tint(ph('crepe_satin', 'Diffuse'), f'{out}/drape_color.jpg', (190, 164, 124), size=512, contrast=1.0)
    copy(ph('crepe_satin', 'nor_gl'), f'{out}/drape_normal.jpg', size=512)
    tint(ph('rough_linen', 'Diffuse'), f'{out}/shade_color.jpg', (226, 202, 156), size=512, contrast=0.6)
    d = _lum(ph('floral_jacquard', 'Diffuse'), 512); d = (d / d.mean()) ** 1.6
    _save(lin((138, 98, 52))[None, None] * np.clip(d, 0.4, 2.0)[..., None], f'{out}/runner_color.jpg')
    tint(ph('dark_wood', 'Diffuse'), f'{out}/dark_wood_color.jpg', (40, 26, 18), size=1024, contrast=1.3)
    # the rug: a deep olive-brown field, a pale trellis of lozenges with a small flower at each crossing, a dark border
    # with a guard stripe (2:1, the long side along the table)
    W_, H_ = 2048, 1024; I = Image.new('RGB', (W_, H_), (40, 34, 24)); dr = ImageDraw.Draw(I)
    B = 70
    dr.rectangle([B, B, W_ - B, H_ - B], fill=(46, 40, 28)); dr.rectangle([B - 14, B - 14, W_ - B + 14, H_ - B + 14], outline=(150, 128, 92), width=6)
    dr.rectangle([B + 10, B + 10, W_ - B - 10, H_ - B - 10], outline=(110, 54, 34), width=5)
    cell = 96
    for j in range(-2, 2 * H_ // cell + 3):
        for i in range(-2, W_ // cell + 3):
            cx, cy = i * cell + (cell // 2 if j % 2 else 0), j * cell * 0.5 + B + 30
            if not (B + 20 < cx < W_ - B - 20 and B + 20 < cy < H_ - B - 20): continue
            pts = [(cx, cy - cell * 0.5), (cx + cell * 0.5, cy), (cx, cy + cell * 0.5), (cx - cell * 0.5, cy)]
            dr.line(pts + [pts[0]], fill=(132, 116, 84), width=3)
            dr.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=(150, 70, 44)); dr.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=(196, 170, 120))
    R = srgb_to_lin(np.asarray(I.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255)
    pile = 0.88 + 0.24 * np.asarray(Image.fromarray((_noise(1024, 3, 8) * 255).astype(np.uint8)).resize((W_, H_)), np.float32)[..., None] / 255
    _save(R * pile, f'{out}/rug_color.jpg')
    copy(ph('velour_velvet', 'nor_gl'), f'{out}/pile_normal.jpg', size=512)
    # Courbet's stags, as varnish has darkened them: warm browns and olive, deep in the trees
    P = np.asarray(Image.open(os.path.join(CACHE, 'commons', 'courbet_fighting_stags.jpg')).convert('RGB'), np.float32) / 255
    l = srgb_to_lin(P) @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    warm = np.stack([l * 1.0, l * 0.84, l * 0.56], -1) * 1.05
    _save(warm, f'{out}/painting_color.jpg')


def the_big_lebowski(out):
    """Hollywood Star Lanes (1960, Brunswick): honey maple lanes and approaches in narrow boards, the concourse's cream
    tile scattered with royal-blue squares, peach plaster, the bar's varnished wood, the stools' red vinyl; the masking
    band over the pin decks (peach, an oval window per lane with a blue crown in it, a salmon diamond between lanes,
    the lane numbers over it), the banners on the fascia above it, the Brunswick crown, the sign over the ball racks."""
    from PIL import ImageDraw, ImageFont
    ph = lambda i, m: os.path.join(CACHE, 'polyhaven', i, f'{m}.png')
    lin = lambda c: srgb_to_lin(np.array(c, np.float32) / 255)
    rng = np.random.default_rng(1998)
    F = lambda name, size: ImageFont.truetype(os.path.join('C:/Windows/Fonts', name), size)
    # the lanes: 39 maple boards to the lane's 41.5 inches (one tile is the lane's width, square), the grain along
    # them, each board a little lighter or darker, hairline joins; the boards run along u
    S = 2048; g = _lum(ph('oak_veneer_01', 'Diffuse'), S); g = g / g.mean()
    L = np.zeros((S, S), np.float32); n = 39; edges = np.linspace(0, S, n + 1).astype(int)
    for i in range(n):
        a, b = edges[i], edges[i + 1]
        src = np.roll(g, int(rng.integers(0, S)), axis=1)[(a + int(rng.integers(0, S))) % S:][:b - a]
        if src.shape[0] < b - a: src = np.vstack([src, g[:b - a - src.shape[0]]])
        L[a:b] = (1 + 0.45 * (src - 1)) * rng.uniform(0.9, 1.1)
        L[a:a + 2] *= 0.72
    _save(lin((214, 166, 112))[None, None] * np.clip(L, 0.5, 1.5)[..., None], f'{out}/lane_color.jpg')
    copy(ph('oak_veneer_01', 'nor_gl'), f'{out}/lane_normal.jpg', size=1024)
    # the concourse and the settee floor: 12-inch tiles, cream and beige, a royal-blue one here and there in a loose
    # diagonal lattice; one tile of texture is 8 x 8 tiles (2.44 m)
    T_ = 1024; c = T_ // 8; I = Image.new('RGB', (T_, T_), (196, 186, 162)); d = ImageDraw.Draw(I)
    for j in range(8):
        for i in range(8):
            blue = (i * 3 + j * 5) % 8 == 0
            base = np.array((42, 70, 168) if blue else (226, 214, 186) if (i + j) % 2 else (212, 198, 168), np.float32) * rng.uniform(0.95, 1.04)
            d.rectangle([i * c + 1, j * c + 1, (i + 1) * c - 2, (j + 1) * c - 2], fill=tuple(int(v) for v in base))
    M = srgb_to_lin(np.asarray(I, np.float32) / 255) * (0.94 + 0.12 * _noise(T_, 6, 3))[..., None]
    _save(M, f'{out}/tile_color.jpg')
    # the plaster: peach paint; the bar and the partition's caps: varnished mid-brown wood; the stools: red vinyl
    tint(ph('white_plaster_02', 'Diffuse'), f'{out}/peach_color.jpg', (232, 172, 136), size=1024, contrast=0.2)
    copy(ph('white_plaster_02', 'nor_gl'), f'{out}/plaster_normal.jpg', size=1024)
    tint(ph('american_walnut_veneer', 'Diffuse'), f'{out}/bar_wood_color.jpg', (118, 70, 38), size=1024, contrast=1.3)
    copy(ph('american_walnut_veneer', 'nor_gl'), f'{out}/bar_wood_normal.jpg', size=1024)
    tint(ph('leather_red_02', 'Diffuse'), f'{out}/vinyl_color.jpg', (150, 34, 28), size=512, contrast=0.6)
    copy(ph('leather_red_02', 'nor_gl'), f'{out}/vinyl_normal.jpg', size=512)
    # the masking band: six lanes (17 to 22, back to front), each a panel PW wide, 1 m tall (texels per metre: 400)
    PW, k = 1.734, 400; Wp, Hp = int(6 * PW * k), int(1.0 * k)
    I = Image.new('RGB', (Wp, Hp), (238, 186, 154)); d = ImageDraw.Draw(I)
    crown = lambda cx, cy, s: [(cx - s, cy + 0.45 * s), (cx - s * 1.05, cy - 0.5 * s), (cx - s * 0.5, cy - 0.05 * s), (cx, cy - 0.75 * s),
                               (cx + s * 0.5, cy - 0.05 * s), (cx + s * 1.05, cy - 0.5 * s), (cx + s, cy + 0.45 * s)]
    d.rectangle([0, int(0.86 * Hp), Wp, Hp], fill=(214, 128, 96))                 # the lip along the bottom
    d.rectangle([0, 0, Wp, int(0.07 * Hp)], fill=(226, 150, 116))
    for i in range(6):
        x0 = i * PW * k; cx, cy = x0 + PW * k / 2, 0.5 * Hp
        rx, ry = PW * k * 0.36, 0.22 * Hp
        d.ellipse([cx - rx - 10, cy - ry - 10, cx + rx + 10, cy + ry + 10], fill=(200, 126, 98))
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(214, 210, 198))
        for yy in range(int(cy - ry), int(cy + ry), 7):                              # the perforated screen
            for xx in range(int(cx - rx), int(cx + rx), 7):
                if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 0.97: d.point((xx, yy), fill=(160, 156, 148))
        s = 0.12 * Hp; d.polygon(crown(cx, cy + 0.02 * Hp, s), fill=(36, 62, 170))
        for q in (-1, 0, 1): d.ellipse([cx + q * s - 9, cy + 0.02 * Hp - (0.75 if q == 0 else 0.5) * s - 9, cx + q * s + 9, cy + 0.02 * Hp - (0.75 if q == 0 else 0.5) * s + 9], fill=(36, 62, 170))
        d.rectangle([cx - s, cy + 0.02 * Hp + 0.45 * s, cx + s, cy + 0.02 * Hp + 0.62 * s], fill=(36, 62, 170))
        for e in (x0, x0 + PW * k):                                                  # a salmon diamond on every join
            d.polygon([(e, 0.1 * Hp), (e + 0.17 * PW * k, 0.5 * Hp), (e, 0.9 * Hp), (e - 0.17 * PW * k, 0.5 * Hp)], fill=(222, 120, 92))
        num = str(17 + (5 - i)); f = F('GILB____.TTF', int(0.075 * Hp))             # the lane's number at its top corner
        d.text((x0 + PW * k * 0.16, 0.012 * Hp), num, fill=(150, 66, 44), font=f)
    I.filter(ImageFilter.GaussianBlur(0.8)).save(f'{out}/masking_color.jpg', quality=92)
    # the banners on the fascia over the band
    def banner(name, w, h, bg, lines, star=False):
        im = Image.new('RGB', (w, h), bg); dd = ImageDraw.Draw(im)
        dd.rectangle([6, 6, w - 7, h - 7], outline=tuple(min(255, int(v * 0.6 + 100)) for v in bg), width=5)
        y = h * 0.18
        for txt, font, size, col in lines:
            f = F(font, int(size * h)); tw = dd.textlength(txt, font=f)
            dd.text(((w - tw) / 2 + (h * 0.25 if star else 0), y), txt, fill=col, font=f); y += size * h * 1.12
        if star:
            cx, cy, R = h * 0.42, h * 0.5, h * 0.36
            pts = [(cx + (R if k % 2 == 0 else R * 0.38) * math.cos(math.pi * k / 8), cy + (R if k % 2 == 0 else R * 0.38) * math.sin(math.pi * k / 8)) for k in range(16)]
            dd.polygon(pts, fill=(255, 236, 160))
        im.save(f'{out}/{name}.jpg', quality=92)
    import math
    banner('banner_division', 1200, 300, (96, 52, 30), [('HOLLYWOOD STAR LANES', 'GILB____.TTF', 0.16, (240, 214, 160)), ('DIVISION CHAMPIONSHIP', 'BRITANIC.TTF', 0.3, (250, 232, 190))])
    banner('banner_stars', 1200, 300, (226, 92, 34), [('STARS AND STRIKES', 'BRITANIC.TTF', 0.3, (255, 246, 220)), ('FOREVER', 'BRITANIC.TTF', 0.28, (255, 246, 220))], star=True)
    banner('banner_open', 1000, 300, (244, 236, 214), [('OPEN', 'GILSANUB.TTF', 0.3, (200, 40, 30)), ('BOWLING', 'GILSANUB.TTF', 0.3, (200, 40, 30))])
    banner('banner_fall', 1000, 300, (40, 52, 140), [('FALL LEAGUES', 'BRITANIC.TTF', 0.34, (255, 214, 80)), ('NOW FORMING', 'GILB____.TTF', 0.2, (240, 240, 240))])
    # the Brunswick crown (ball returns, consoles): a blue crown on cream; the script sign over the racks
    im = Image.new('RGB', (512, 512), (232, 222, 196)); dd = ImageDraw.Draw(im); s = 150
    dd.polygon(crown(256, 270, s), fill=(36, 62, 170))
    for q in (-1, 0, 1): dd.ellipse([256 + q * s - 22, 270 - (0.75 if q == 0 else 0.5) * s - 22, 256 + q * s + 22, 270 - (0.75 if q == 0 else 0.5) * s + 22], fill=(36, 62, 170))
    dd.rectangle([256 - s, 270 + 0.45 * s, 256 + s, 270 + 0.66 * s], fill=(36, 62, 170))
    im.save(f'{out}/crown_color.jpg', quality=92)
    im = Image.new('RGB', (1024, 256), (24, 52, 150)); dd = ImageDraw.Draw(im)
    f = F('BRUSHSCI.TTF', 190); tw = dd.textlength('Brunswick', font=f); dd.text(((1024 - tw) / 2, 0), 'Brunswick', fill=(250, 250, 250), font=f)
    im.save(f'{out}/brunswick_color.jpg', quality=92)
    # the lanes' numbers over the consoles' projectors, the score sheet's grid, a beer sign
    for num in ('17', '18', '19', '20', '21', '22'):
        im = Image.new('RGB', (256, 160), (236, 228, 204)); dd = ImageDraw.Draw(im); f = F('ariblk.ttf', 120)
        tw = dd.textlength(num, font=f); dd.text(((256 - tw) / 2, 4), num, fill=(30, 28, 26), font=f); im.save(f'{out}/num_{num}.jpg', quality=92)
    im = Image.new('RGB', (512, 640), (244, 242, 232)); dd = ImageDraw.Draw(im)
    for r in range(7): dd.line([(20, 80 + r * 80), (492, 80 + r * 80)], fill=(120, 140, 170), width=3)
    for cc in range(11): dd.line([(20 + cc * 47, 80), (20 + cc * 47, 560)], fill=(120, 140, 170), width=3)
    for r in range(6):
        for cc in range(10):
            if rng.random() < 0.7: dd.text((30 + cc * 47, 95 + r * 80), 'X' if rng.random() < 0.4 else str(int(rng.integers(1, 10))), fill=(30, 30, 40), font=F('arialbd.ttf', 34))
    im.save(f'{out}/score_color.jpg', quality=92)


def interstellar(out):
    """Murph's bedroom in the farmhouse: wide pine boards worn honey-brown, plaster painted a pale dove grey, the dark
    stained wood of the shelves, door and trim, the bed's dusty rose quilt and white sheets, a braided rag rug; the
    books (an atlas of spines, and their page edges for the tesseract's side), the corkboard of Murph's drawings, a
    farm print; the evening sky over the corn outside the windows; the tesseract's world lines (the room's colours
    drawn out into streaks)."""
    from PIL import ImageDraw
    ph = lambda i, m: os.path.join(CACHE, 'polyhaven', i, f'{m}.png')
    lin = lambda c: srgb_to_lin(np.array(c, np.float32) / 255)
    rng = np.random.default_rng(2014)
    # the floor: wide pine boards, honey to brown, worn pale along the paths
    tint(ph('wood_floor_worn', 'Diffuse'), f'{out}/floor_color.jpg', (128, 86, 52), contrast=1.15)
    copy(ph('wood_floor_worn', 'nor_gl'), f'{out}/floor_normal.jpg', size=1024)
    copy(ph('wood_floor_worn', 'Rough'), f'{out}/floor_rough.jpg', size=1024, mode='L')
    # the walls: old plaster, painted a pale dove grey
    tint(ph('plastered_wall_04', 'Diffuse'), f'{out}/wall_color.jpg', (196, 196, 190), size=1024, contrast=0.35)
    copy(ph('plastered_wall_04', 'nor_gl'), f'{out}/wall_normal.jpg', size=1024)
    # the stained wood: the shelves, the door and its casing, the skirting, the desk
    tint(ph('dark_wood', 'Diffuse'), f'{out}/stain_color.jpg', (62, 38, 24), size=1024, contrast=1.1)
    copy(ph('dark_wood', 'nor_gl'), f'{out}/stain_normal.jpg', size=1024)
    # the quilt: dusty rose satin, stitched in diamonds (the stitching darker, the puffs lighter)
    S = 1024; base = _lum(ph('crepe_satin', 'Diffuse'), S); base = base / base.mean()
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    u, v = (xx + yy) * 8 % 1.0, (xx - yy) * 8 % 1.0
    d_ = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))
    puff = np.clip(d_ / 0.12, 0, 1) ** 0.5
    q = lin((172, 122, 124))[None, None] * (0.72 + 0.34 * puff)[..., None] * (0.85 + 0.15 * base)[..., None]
    _save(q, f'{out}/quilt_color.jpg')
    _normal_from_height(puff, 6.0).save(f'{out}/quilt_normal.jpg', quality=92)
    tint(ph('cotton_jersey', 'Diffuse'), f'{out}/sheet_color.jpg', (226, 224, 216), size=512, contrast=0.4)
    # the rag rug: an oval braided in rings of faded colours (mapped 0..1 across it)
    R_ = 1024; I = Image.new('RGB', (R_, R_), (90, 70, 56)); d = ImageDraw.Draw(I)
    cols = [(150, 84, 64), (196, 176, 140), (92, 104, 120), (168, 128, 92), (122, 72, 60), (200, 190, 168), (110, 116, 98)]
    for i in range(46):
        f = 1 - i / 46; c = cols[i % len(cols)]
        d.ellipse([R_ / 2 - f * R_ / 2, R_ / 2 - f * R_ / 2, R_ / 2 + f * R_ / 2, R_ / 2 + f * R_ / 2], fill=tuple(int(x * rng.uniform(0.9, 1.05)) for x in c))
    a = np.asarray(I, np.float32) / 255 * (0.85 + 0.25 * _noise(R_, 2, 4))[..., None]
    _save(srgb_to_lin(a), f'{out}/rug_color.jpg')
    # the books: an atlas of 32 x 4 spines (each a cell 1/32 wide, 1/4 tall: cloth, leather, paper jackets; bands and
    # titles in gilt or ink) on the left half, the page edges (cream, ruled, a little grey at the top) on the right
    W_, H_ = 2048, 1024; I = Image.new('RGB', (W_, H_), (230, 220, 196)); d = ImageDraw.Draw(I)
    pal = [(112, 32, 28), (132, 46, 34), (40, 52, 82), (28, 40, 58), (44, 70, 54), (30, 30, 30), (150, 120, 80), (180, 160, 120), (92, 58, 36),
           (60, 36, 26), (190, 186, 172), (168, 60, 40), (70, 86, 110), (120, 110, 90), (210, 196, 160), (60, 80, 70), (150, 40, 50), (36, 60, 100)]
    cw, ch = (W_ // 2) // 32, H_ // 4
    for j in range(4):
        for i in range(32):
            x0, y0 = i * cw, j * ch; c = pal[int(rng.integers(len(pal)))]
            c = tuple(int(v * rng.uniform(0.82, 1.1)) for v in c)
            d.rectangle([x0, y0, x0 + cw - 1, y0 + ch - 1], fill=c)
            gilt = (196, 160, 90) if sum(c) < 330 else (40, 30, 24)
            for b in range(int(rng.integers(0, 4))):                               # bands across the spine
                yb = y0 + int(ch * rng.uniform(0.05, 0.95)); d.rectangle([x0 + 2, yb, x0 + cw - 3, yb + int(rng.integers(2, 7))], fill=gilt)
            t0 = y0 + int(ch * rng.uniform(0.2, 0.4)); t1 = t0 + int(ch * rng.uniform(0.25, 0.45))   # the title: a strip of letters
            for yt in range(t0, min(t1, y0 + ch - 4), 5):
                if rng.random() < 0.8: d.rectangle([x0 + cw // 2 - 3, yt, x0 + cw // 2 + 2, yt + 3], fill=gilt)
            d.line([x0, y0, x0, y0 + ch], fill=tuple(int(v * 0.6) for v in c))
    pages = (np.full((H_, W_ // 2), 0.9, np.float32) * (0.92 + 0.08 * np.sin(np.arange(W_ // 2) * 1.7)[None, :]))
    pages *= (0.9 + 0.1 * rng.random((H_, W_ // 2))).astype(np.float32)
    a = np.asarray(I, np.float32) / 255
    a[:, W_ // 2:] = np.array([0.93, 0.88, 0.76], np.float32)[None, None] * pages[..., None]
    _save(srgb_to_lin(a), f'{out}/books_color.jpg')
    # the corkboard: cork, Murph's drawings and notes pinned on it (rockets, planets, a lander), pins
    cb = Image.new('RGB', (1024, 768), (160, 118, 76)); d = ImageDraw.Draw(cb)
    cork = (np.asarray(cb, np.float32) / 255) * (0.8 + 0.35 * _noise(1024, 1, 7)[:768, :, None])
    cb = Image.fromarray((np.clip(cork, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(cb)
    for k in range(14):
        w, h = int(rng.integers(130, 240)), int(rng.integers(110, 200)); x, y = int(rng.integers(10, 1024 - w)), int(rng.integers(10, 768 - h))
        paper = (236, 232, 220) if rng.random() < 0.7 else (220, 206, 150)
        d.rectangle([x, y, x + w, y + h], fill=paper, outline=(190, 186, 176))
        ink = [(40, 60, 140), (150, 40, 40), (40, 40, 40), (30, 110, 60)][k % 4]
        if k % 3 == 0:                                                              # a rocket
            cx = x + w // 2; d.polygon([(cx, y + 15), (cx + 18, y + h - 40), (cx - 18, y + h - 40)], outline=ink, width=3)
            d.line([cx - 18, y + h - 40, cx - 34, y + h - 15], fill=ink, width=3); d.line([cx + 18, y + h - 40, cx + 34, y + h - 15], fill=ink, width=3)
        elif k % 3 == 1:                                                            # a planet with its ring
            cx, cy = x + w // 2, y + h // 2; r = min(w, h) // 4
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=ink, width=3); d.ellipse([cx - 2 * r, cy - r // 3, cx + 2 * r, cy + r // 3], outline=ink, width=2)
        else:                                                                       # lines of writing
            for ly in range(y + 18, y + h - 10, 16): d.line([x + 12, ly, x + w - int(rng.integers(12, 60)), ly], fill=ink, width=2)
        d.ellipse([x + w // 2 - 6, y - 4, x + w // 2 + 6, y + 8], fill=[(200, 30, 30), (30, 90, 200), (230, 200, 40)][k % 3])
    cb.save(f'{out}/cork_color.jpg', quality=92)
    # the farm print over the nightstand: a field under a big sky, sepia
    pr = Image.new('RGB', (512, 384), (200, 186, 156)); d = ImageDraw.Draw(pr)
    for yv in range(0, 230): d.line([0, yv, 512, yv], fill=(int(210 - yv * 0.15), int(196 - yv * 0.12), int(170 - yv * 0.1)))
    d.polygon([(0, 230), (512, 215), (512, 384), (0, 384)], fill=(150, 126, 84)); d.rectangle([300, 170, 360, 220], fill=(120, 96, 70))
    d.polygon([(292, 172), (330, 140), (368, 172)], fill=(96, 70, 52))
    pr.save(f'{out}/print_color.jpg', quality=92)
    # outside the windows: the evening, grey-blue going to a band of pale light low down, the corn's dark line and a
    # far shelter belt of trees against it (mapped 0..1 across a backdrop 2 m tall)
    W2, H2 = 2048, 1024; yy = np.linspace(1, 0, H2, dtype=np.float32)[:, None] * np.ones((1, W2), np.float32)
    top, low = lin((92, 104, 124)), lin((196, 190, 178))
    sky = top[None, None] * yy[..., None] + low[None, None] * (1 - yy[..., None]) ** 1.0
    hz = 0.34; corn = 0.24 + 0.012 * np.sin(np.linspace(0, 60, W2))[None, :] + 0.006 * rng.random((1, W2))
    trees = hz + 0.05 * _noise(W2, 18, 9)[:1, :] + 0.02
    ycoord = yy
    sky = np.where((ycoord < trees)[..., None], lin((44, 48, 52))[None, None], sky)
    sky = np.where((ycoord < corn)[..., None], lin((52, 54, 40))[None, None] * (0.8 + 0.4 * rng.random((H2, W2, 1))).astype(np.float32), sky)
    _save(sky, f'{out}/sky_color.jpg')
    # the tesseract's world lines: the room's things drawn out along time, streaks along u (book colours, the pale
    # wall, the dark wood, a little cold blue), each a row of random width, faintly varying along its length
    W3, H3 = 2048, 1024; rows = np.zeros((H3, 3), np.float32); y = 0
    streak = [(96, 62, 40), (60, 38, 26), (150, 120, 84), (196, 186, 164), (120, 46, 34), (40, 48, 70), (210, 200, 180), (80, 90, 104), (30, 24, 20), (30, 24, 20), (52, 34, 24), (170, 150, 120), (112, 82, 56)]
    while y < H3:
        h = int(rng.integers(1, 12)); c = streak[int(rng.integers(len(streak)))]
        rows[y:y + h] = lin(c) * rng.uniform(0.45, 1.05); y += h
    along = (0.85 + 0.3 * _noise(W3, 30, 11)[:1, :])
    st = rows[:, None, :] * along[..., None] * np.array([0.62, 0.55, 0.5], np.float32)
    _save(np.clip(st, 0, 1), f'{out}/streak_color.jpg')


def pulp_fiction(out):
    """Brett's apartment in Hollywood: worn mauve-brown carpet, walls painted a dark sage grey-green, the kitchen's
    warm beige and its cream-and-green linoleum, the bathroom's tile, cream trim and doors; the hallway's tan walls
    and its red runner; the sofa's patchwork tweed (rust, brown, orange, cream, black squares), Brett's mustard
    brocade chair, the dinette's wood-grain laminate, the tartan blanket and the sleeping bags on the floor; the Big
    Kahuna Burger bag and cup; the morning outside the windows."""
    from PIL import ImageDraw, ImageFont
    ph = lambda i, m: os.path.join(CACHE, 'polyhaven', i, f'{m}.png')
    lin = lambda c: srgb_to_lin(np.array(c, np.float32) / 255)
    rng = np.random.default_rng(1994)
    # the carpet: a worn, flat pile, mauve-brown
    tint(ph('dirty_carpet', 'Diffuse'), f'{out}/carpet_color.jpg', (104, 80, 78), size=1024, contrast=0.7)
    copy(ph('dirty_carpet', 'nor_gl'), f'{out}/carpet_normal.jpg', size=1024)
    # the walls: old plaster painted; the living room's sage grey-green, the kitchen's warm beige, the hall's tan
    tint(ph('painted_plaster_wall', 'Diffuse'), f'{out}/sage_color.jpg', (104, 118, 100), size=1024, contrast=0.35)
    tint(ph('painted_plaster_wall', 'Diffuse'), f'{out}/beige_color.jpg', (206, 186, 150), size=1024, contrast=0.3)
    tint(ph('painted_plaster_wall', 'Diffuse'), f'{out}/tan_color.jpg', (176, 150, 116), size=1024, contrast=0.3)
    copy(ph('painted_plaster_wall', 'nor_gl'), f'{out}/wall_normal.jpg', size=1024)
    # the kitchen's linoleum and the bathroom's tile
    tint(ph('old_linoleum_flooring_01', 'Diffuse'), f'{out}/lino_color.jpg', (176, 168, 140), size=1024, contrast=1.0)
    copy(ph('old_linoleum_flooring_01', 'nor_gl'), f'{out}/lino_normal.jpg', size=1024)
    tint(ph('worn_tile_floor', 'Diffuse'), f'{out}/tile_color.jpg', (214, 206, 188), size=1024, contrast=0.9)
    copy(ph('worn_tile_floor', 'nor_gl'), f'{out}/tile_normal.jpg', size=1024)
    # the dinette's top: a honey wood-grain laminate
    tint(ph('oak_veneer_01', 'Diffuse'), f'{out}/laminate_color.jpg', (176, 128, 76), size=1024, contrast=0.8)
    # Brett's chair: a mustard-gold brocade; the cream vinyl of the stools and the side chair
    tint(ph('quatrefoil_jacquard_fabric', 'Diffuse'), f'{out}/mustard_color.jpg', (176, 136, 52), size=1024, contrast=1.2)
    copy(ph('quatrefoil_jacquard_fabric', 'nor_gl'), f'{out}/mustard_normal.jpg', size=1024)
    tint(ph('leather_white', 'Diffuse'), f'{out}/vinyl_color.jpg', (222, 210, 182), size=1024, contrast=0.5)
    copy(ph('leather_white', 'nor_gl'), f'{out}/vinyl_normal.jpg', size=1024)
    # the sofa: a patchwork tweed of 12 cm squares in rust, brown, orange, cream and black, each square flecked
    S = 2048; I = Image.new('RGB', (S, S)); d = ImageDraw.Draw(I)
    pal = [(118, 52, 30), (78, 48, 32), (168, 92, 42), (196, 176, 140), (36, 30, 26), (140, 72, 40), (98, 70, 46), (180, 132, 70), (60, 42, 34)]
    n = 16; c_ = S // n
    for j in range(n):
        for i in range(n):
            d.rectangle([i * c_, j * c_, i * c_ + c_ - 1, j * c_ + c_ - 1], fill=pal[int(rng.integers(len(pal)))])
    a = np.asarray(I, np.float32) / 255
    fleck = (0.78 + 0.4 * rng.random((S, S))).astype(np.float32)
    weave = 0.9 + 0.1 * np.sin(np.arange(S)[None, :] * 1.9) * np.sin(np.arange(S)[:, None] * 1.9)
    _save(srgb_to_lin(np.clip(a * (fleck * weave)[..., None], 0, 1)), f'{out}/patch_color.jpg')
    # the tartan blanket: red with dark green and navy bands, a yellow line
    S2 = 1024; t = np.arange(S2)
    def sett(x):
        x = x % 256
        return np.select([x < 90, x < 130, x < 150, x < 158, x < 200, x < 216], [0, 1, 0, 3, 2, 0], 0)
    cols = np.array([lin((150, 26, 30)), lin((26, 54, 36)), lin((24, 30, 60)), lin((200, 170, 60))], np.float32)
    h, v = cols[sett(t)][None, :, :], cols[sett(t)][:, None, :]
    twill = ((t[None, :] + t[:, None]) % 4 < 2)[..., None]
    _save(np.where(twill, h, v) * (0.9 + 0.15 * rng.random((S2, S2, 1))).astype(np.float32), f'{out}/tartan_color.jpg')
    # the Big Kahuna Burger: the bag's face (white paper, the arched sign in blue and red, the burger), the cup (white,
    # pink and violet bands, the same sign)
    def sign(d, cx, cy, s):
        d.pieslice([cx - s, cy - s, cx + s, cy + s], 180, 360, fill=(30, 70, 150))
        d.rectangle([cx - s, cy, cx + s, cy + s * 0.9], fill=(30, 70, 150))
        d.pieslice([cx - s * 0.84, cy - s * 0.84, cx + s * 0.84, cy + s * 0.84], 180, 360, fill=(240, 236, 226))
        d.rectangle([cx - s * 0.84, cy, cx + s * 0.84, cy + s * 0.78], fill=(240, 236, 226))
        for k, col in enumerate(((196, 140, 60), (60, 140, 50), (200, 60, 40), (240, 200, 60), (110, 60, 36), (196, 140, 60))):
            y0 = cy - s * 0.25 + k * s * 0.13
            d.rounded_rectangle([cx - s * 0.6, y0, cx + s * 0.6, y0 + s * 0.12], radius=int(s * 0.05), fill=col)
        d.arc([cx - s * 0.92, cy - s * 0.92, cx + s * 0.92, cy + s * 0.92], 200, 340, fill=(200, 40, 40), width=int(s * 0.12))
        d.rectangle([cx - s * 0.7, cy + s * 0.55, cx + s * 0.7, cy + s * 0.72], fill=(200, 40, 40))
    bag = Image.new('RGB', (512, 768), (236, 232, 222)); d = ImageDraw.Draw(bag)
    sign(d, 256, 360, 170)
    a = np.asarray(bag, np.float32) / 255 * (0.94 + 0.08 * _noise(768, 3, 5)[:, :512, None])
    _save(srgb_to_lin(np.clip(a, 0, 1)), f'{out}/bag_color.jpg')
    cup = Image.new('RGB', (1024, 512), (240, 236, 230)); d = ImageDraw.Draw(cup)
    for k in range(0, 1024, 128):
        d.rectangle([k, 0, k + 40, 512], fill=(226, 120, 170)); d.rectangle([k + 52, 0, k + 64, 512], fill=(110, 70, 160))
    sign(d, 256, 250, 110); sign(d, 768, 250, 110)
    cup.save(f'{out}/cup_color.jpg', quality=92)
    # the sleeping bags: faded olive nylon, quilted; and the yellow blanket on the sofa
    tint(ph('cotton_jersey', 'Diffuse'), f'{out}/bag_nylon_color.jpg', (86, 92, 60), size=512, contrast=0.8)
    tint(ph('cotton_jersey', 'Diffuse'), f'{out}/yellow_color.jpg', (196, 156, 52), size=512, contrast=0.8)
    # the hallway's runner: a worn red with a darker border
    S3 = 512; r = np.ones((S3, S3, 3), np.float32) * lin((120, 34, 30))
    r[:, :40] = lin((60, 26, 22)); r[:, -40:] = lin((60, 26, 22))
    _save(r * (0.8 + 0.3 * _noise(S3, 2, 8))[..., None], f'{out}/runner_color.jpg')
    # outside the windows: a hazy morning, a pale sky over a stucco wall across the court and a palm's fronds
    W2, H2 = 1024, 1024; yy = np.linspace(1, 0, H2, dtype=np.float32)[:, None] * np.ones((1, W2), np.float32)
    sky = lin((176, 196, 214))[None, None] * yy[..., None] + lin((236, 232, 220))[None, None] * (1 - yy[..., None])
    wall = (yy < 0.42)[..., None]
    sky = np.where(wall, lin((214, 196, 168))[None, None] * (0.9 + 0.12 * _noise(W2, 4, 3))[..., None], sky)
    _save(np.clip(sky, 0, 1), f'{out}/outside_color.jpg')


def the_green_mile(out):
    """E Block: brick painted cream, grimed low and streaked with rust; the Mile's linoleum, a faded lime green laid in
    sheets, worn pale down the middle where the men walk; the cells' grey concrete; strap iron painted a grey green,
    rusting; the steel doors; the desk's dark wood, the stools' oak; the W.C. door's stencil; grey wool blankets and
    striped ticking; the notices pinned on the board."""
    from PIL import ImageDraw, ImageFont
    ph = lambda i, m: os.path.join(CACHE, 'polyhaven', i, f'{m}.png')
    lin = lambda c: srgb_to_lin(np.array(c, np.float32) / 255)
    rng = np.random.default_rng(1935)
    # the brick, painted cream; a grimier version for the passage and the module's left wall
    tint(ph('painted_brick', 'Diffuse'), f'{out}/brick_color.jpg', (180, 160, 118), size=2048, contrast=0.85)
    copy(ph('painted_brick', 'nor_gl'), f'{out}/brick_normal.jpg', size=2048)
    b = np.asarray(Image.open(f'{out}/brick_color.jpg'), np.float32) / 255
    S = b.shape[0]
    streak = np.clip(_noise(S, 3, 11)[:, :, None] * np.linspace(0.6, 1.2, S, dtype=np.float32)[:, None, None], 0, 1)
    rust = np.array([0.42, 0.26, 0.15], np.float32)[None, None]
    b2 = b * (0.72 + 0.2 * _noise(S, 6, 4)[..., None]) * (1 - 0.25 * streak) + rust * 0.12 * streak
    Image.fromarray((np.clip(b2, 0, 1) * 255).astype(np.uint8)).save(f'{out}/brick_grimy_color.jpg', quality=92)
    # rust stains and grime down the brick (vertical streaks, darker toward the floor)
    yy = np.linspace(0, 1, S, dtype=np.float32)[:, None]
    run = np.clip(_noise(S, 2, 21) - 0.55, 0, 1) * 3.0
    run = np.asarray(Image.fromarray((np.clip(run, 0, 1) * 255).astype(np.uint8)).resize((S, S // 8)).resize((S, S)), np.float32) / 255
    b3 = b * (1 - 0.3 * run[..., None]) + rust * 0.22 * run[..., None]
    low = np.clip((yy - 0.55) / 0.45, 0, 1)[..., None]               # grime low on the wall (the texture's lower half)
    b3 = b3 * (1 - 0.12 * low)
    b3 = b3 * (0.9 + 0.1 * _noise(S, 8, 31)[..., None])
    Image.fromarray((np.clip(b3, 0, 1) * 255).astype(np.uint8)).save(f'{out}/brick_color.jpg', quality=92)
    # the Mile: one texture over the whole floor (u along the Mile, 10.96 m; v across it, 6.83 m from the front to the
    # cell fronts): faded lime linoleum in sheets 1.83 m wide running along the Mile, mottled, worn pale down the path
    # the men walk (about 1.9 m out from the cells) and before the desk; scuffs
    W_, H_ = 4096, 2560
    base = lin((78, 108, 80))
    tex = np.asarray(Image.open(ph('old_linoleum_flooring_01', 'Diffuse')).convert('L').resize((1024, 1024)), np.float32) / 255
    tex = (tex - tex.mean()) * 0.35
    tile = np.tile(tex, (H_ // 1024 + 1, W_ // 1024 + 1))[:H_, :W_]
    mott = _noise(W_, 40, 5)[:H_, :W_] - 0.5
    v = np.linspace(1, 0, H_, dtype=np.float32)[:, None] * 6.83     # metres from the front (row 0 = the cell side: v = 1 in UV)
    u = np.linspace(0, 1, W_, dtype=np.float32)[None, :] * 10.96
    dist_cells = 6.83 - v                                            # metres from the cell fronts
    path = np.exp(-((dist_cells - 1.9) / 0.85) ** 2) * np.clip((u - 0.6) / 1.5, 0, 1)
    desk = np.exp(-(((u - 1.6) / 1.2) ** 2 + ((v - 2.5) / 1.4) ** 2))
    wear = np.clip(path * 0.9 + desk * 0.6, 0, 1)
    col = base[None, None] * (1 + 0.25 * mott[..., None] + tile[..., None])
    pale = lin((122, 142, 108))[None, None]
    col = col * (1 - 0.55 * wear[..., None]) + pale * 0.55 * wear[..., None]
    seam = (np.abs(((v + 0.4) % 1.83) - 0.915) > 0.905).astype(np.float32)
    col = col * (1 - 0.35 * seam[..., None])
    scuff = np.clip((rng.random((H_, W_)) > 0.9994).astype(np.float32), 0, 1)
    scuff = np.asarray(Image.fromarray((scuff * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)).resize((W_, H_)), np.float32) / 255 * 6
    col = col * (1 - 0.3 * np.clip(scuff, 0, 1)[..., None])
    _save(np.clip(col, 0, 1), f'{out}/lino_color.jpg')
    # the cells' concrete, the ledge's
    tint(ph('concrete_floor_worn_001', 'Diffuse'), f'{out}/concrete_color.jpg', (128, 124, 114), size=1024, contrast=0.9)
    copy(ph('concrete_floor_worn_001', 'nor_gl'), f'{out}/concrete_normal.jpg', size=1024)
    tint(ph('concrete_floor_worn_001', 'Diffuse'), f'{out}/ledge_color.jpg', (176, 166, 140), size=1024, contrast=0.7)
    # the strap iron (a grey green, rusting at its edges) and the steel doors (a darker, worn grey)
    tint(ph('green_metal_rust', 'Diffuse'), f'{out}/iron_color.jpg', (84, 88, 74), size=1024, contrast=1.1)
    copy(ph('green_metal_rust', 'nor_gl'), f'{out}/iron_normal.jpg', size=1024)
    tint(ph('green_metal_rust', 'Diffuse'), f'{out}/door_steel_color.jpg', (92, 90, 82), size=1024, contrast=1.4)
    # the desk's dark wood, the oak of the stools and the shelves
    tint(ph('dark_wood', 'Diffuse'), f'{out}/wood_color.jpg', (74, 46, 30), size=1024, contrast=1.0)
    tint(ph('dark_wood', 'Diffuse'), f'{out}/oak_color.jpg', (140, 108, 70), size=1024, contrast=0.8)
    # the W.C. door: painted cream panels, "W.C." stencilled black
    I = Image.new('RGB', (512, 1024), (170, 156, 120)); d = ImageDraw.Draw(I)
    for (y0, y1) in ((60, 480), (540, 960)):
        d.rectangle([60, y0, 452, y1], outline=(130, 118, 88), width=10)
    try: font = ImageFont.truetype('arialbd.ttf', 120)
    except Exception: font = ImageFont.load_default()
    d.text((256, 300), 'W.C.', fill=(24, 22, 20), font=font, anchor='mm')
    a = np.asarray(I, np.float32) / 255 * (0.85 + 0.2 * _noise(1024, 4, 7)[:, :512, None])
    _save(srgb_to_lin(np.clip(a, 0, 1)), f'{out}/wc_door_color.jpg')
    # the blankets (grey wool) and the mattresses' ticking (cream with a blue-grey stripe)
    tint(ph('caban', 'Diffuse'), f'{out}/blanket_color.jpg', (104, 102, 96), size=512, contrast=0.9)
    S2 = 512; t = np.arange(S2)
    stripe = ((t % 64) < 10)[None, :].astype(np.float32) * np.ones((S2, 1), np.float32)
    tk = lin((206, 196, 172))[None, None] * (1 - stripe[..., None]) + lin((96, 108, 120))[None, None] * stripe[..., None]
    _save(tk * (0.85 + 0.2 * rng.random((S2, S2, 1))).astype(np.float32), f'{out}/ticking_color.jpg')
    # the notices: sheets pinned in rows, typed lines
    N = Image.new('RGB', (768, 544), (92, 66, 40)); d = ImageDraw.Draw(N)
    for k in range(9):
        x0 = 20 + (k % 4) * 186 + int(rng.integers(-10, 10)); y0 = 20 + (k // 4) * 172 + int(rng.integers(-8, 8))
        w, h = int(rng.integers(130, 170)), int(rng.integers(150, 200))
        d.rectangle([x0, y0, x0 + w, y0 + h], fill=tuple(int(c) for c in rng.integers(200, 236, 3)))
        for j in range(int(h / 14) - 2):
            d.line([x0 + 12, y0 + 18 + j * 14, x0 + 12 + int(rng.integers(40, w - 24)), y0 + 18 + j * 14], fill=(70, 66, 60), width=2)
    N.save(f'{out}/notices_color.jpg', quality=92)


def rear_window(out):
    """Jefferies' studio in the Village: dark walnut boards, plaster painted a warm grey-green putty, cream-grey trim and
    built-ins, the mahogany desk, a worn red-brown rug, the daybed's grey linen; the brick of the light well outside the
    kitchenette window and of the building's face; bamboo roll blinds; book spines; the woven basket-shields; three
    black-and-white photographs of his assignments (a fighter on a field, a race, a burst of smoke over a desert) and
    the bright still life over the mantel."""
    from PIL import ImageDraw
    ph = lambda i, m: os.path.join(CACHE, 'polyhaven', i, f'{m}.png')
    lin = lambda c: srgb_to_lin(np.array(c, np.float32) / 255)
    rng = np.random.default_rng(1954)
    tint(ph('wooden_floor_02', 'Diffuse'), f'{out}/floor_color.jpg', (74, 50, 34), contrast=1.1)
    copy(ph('wooden_floor_02', 'nor_gl'), f'{out}/floor_normal.jpg', size=1024)
    tint(ph('painted_plaster_wall', 'Diffuse'), f'{out}/wall_color.jpg', (150, 146, 124), size=1024, contrast=0.45)
    copy(ph('painted_plaster_wall', 'nor_gl'), f'{out}/wall_normal.jpg', size=1024)
    tint(ph('painted_plaster_wall', 'Diffuse'), f'{out}/trim_color.jpg', (178, 172, 150), size=512, contrast=0.3)
    tint(ph('sapele_veneer', 'Diffuse'), f'{out}/mahogany_color.jpg', (58, 28, 18), size=1024, contrast=1.1)
    copy(ph('sapele_veneer', 'nor_gl'), f'{out}/mahogany_normal.jpg', size=512)
    tint(ph('floral_jacquard', 'Diffuse'), f'{out}/rug_color.jpg', (108, 62, 48), size=1024, contrast=1.25)
    tint(ph('rough_linen', 'Diffuse'), f'{out}/linen_color.jpg', (104, 98, 94), size=512, contrast=0.8)
    tint(ph('rough_linen', 'Diffuse'), f'{out}/pillow_color.jpg', (92, 80, 94), size=512, contrast=0.8)
    tint(ph('red_brick_03', 'Diffuse'), f'{out}/brick_color.jpg', (128, 72, 52), size=1024, contrast=1.1)
    copy(ph('red_brick_03', 'nor_gl'), f'{out}/brick_normal.jpg', size=1024)
    tint(ph('brown_leather', 'Diffuse'), f'{out}/leather_color.jpg', (92, 56, 34), size=512, contrast=1.0)
    tint(ph('velour_velvet', 'Diffuse'), f'{out}/armchair_color.jpg', (104, 84, 62), size=512, contrast=0.9)
    # bamboo roll blind: thin canes across, tied by two cords (u across the blind, v down it)
    S = 512; I = np.zeros((S, S, 3), np.float32); cane = lin((176, 146, 98))
    v = np.arange(S)[:, None]; cv = (np.sin(v / S * 2 * np.pi * 70) * 0.5 + 0.5) ** 0.6
    I[:] = cane[None, None] * (0.55 + 0.45 * cv)[..., None] * (0.85 + 0.15 * rng.random((S, 1, 1))).astype(np.float32)
    for x in (int(S * 0.2), int(S * 0.8)): I[:, x - 3:x + 3] = lin((70, 52, 34))
    _save(I, f'{out}/blind_color.jpg')
    # book spines (as Murph's shelf: 32 x 4 cells on the left half, page edges on the right)
    W_, H_ = 2048, 1024; B = Image.new('RGB', (W_, H_), (230, 220, 196)); d = ImageDraw.Draw(B)
    pal = [(112, 32, 28), (40, 52, 82), (28, 40, 58), (44, 70, 54), (30, 30, 30), (150, 120, 80), (180, 160, 120), (92, 58, 36), (190, 186, 172),
           (168, 60, 40), (70, 86, 110), (120, 110, 90), (210, 196, 160), (60, 80, 70), (150, 40, 50), (200, 170, 70), (60, 36, 26)]
    cw, ch = (W_ // 2) // 32, H_ // 4
    for j in range(4):
        for i in range(32):
            x0, y0 = i * cw, j * ch; c = tuple(int(q * rng.uniform(0.82, 1.1)) for q in pal[int(rng.integers(len(pal)))])
            d.rectangle([x0, y0, x0 + cw - 1, y0 + ch - 1], fill=c); g = (196, 160, 90) if sum(c) < 330 else (40, 30, 24)
            for b in range(int(rng.integers(0, 4))):
                yb = y0 + int(ch * rng.uniform(0.05, 0.95)); d.rectangle([x0 + 2, yb, x0 + cw - 3, yb + int(rng.integers(2, 7))], fill=g)
            d.line([x0, y0, x0, y0 + ch], fill=tuple(int(q * 0.6) for q in c))
    a = np.asarray(B, np.float32) / 255; a[:, W_ // 2:] = np.array([0.9, 0.86, 0.75], np.float32)
    _save(srgb_to_lin(a), f'{out}/books_color.jpg')
    # the woven basket-shield: rings of coiled grass, a zigzag band (mapped 0..1 across it)
    R_ = 512; yy, xx = np.mgrid[0:R_, 0:R_].astype(np.float32) / R_ - 0.5; r = np.hypot(xx, yy) * 2; th = np.arctan2(yy, xx)
    coil = 0.75 + 0.25 * np.sin(r * 90); zig = (np.abs(((th * 12 / np.pi) % 2) - 1) * 0.12 + 0.55 > r) & (r > 0.45)
    bk = lin((168, 132, 84))[None, None] * coil[..., None]; bk[zig] = lin((70, 40, 26)) * coil[zig][..., None]
    _save(bk, f'{out}/basket_color.jpg')

    # three black-and-white photographs (mapped 0..1 across each print): a fighter on a field, a race car, smoke
    def photo(name, draw):
        P = Image.new('L', (512, 400), 0); dd = ImageDraw.Draw(P)
        for y in range(400): dd.line([0, y, 512, y], fill=int(200 - y * 0.25))
        draw(dd); arr = np.asarray(P.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
        arr = arr * (0.9 + 0.1 * rng.random(arr.shape)).astype(np.float32)
        frame = np.ones_like(arr); frame[18:-18, 18:-18] = arr[18:-18, 18:-18]
        _save(srgb_to_lin(np.repeat(np.clip(frame * 0.96, 0, 1)[..., None], 3, 2)), f'{out}/{name}.jpg')

    def fighter(dd):
        dd.rectangle([0, 270, 512, 400], fill=96); dd.polygon([(120, 230), (400, 215), (410, 232), (125, 250)], fill=24)
        dd.polygon([(180, 232), (360, 226), (330, 262), (200, 262)], fill=34); dd.ellipse([388, 205, 420, 245], fill=20)
        dd.line([404, 190, 404, 262], fill=40, width=3); dd.polygon([(110, 228), (140, 196), (150, 232)], fill=26)
        for x in (210, 330): dd.ellipse([x, 258, x + 26, 284], fill=14)
        for k, x in enumerate((60, 90, 440, 470)): dd.rectangle([x, 240, x + 14, 300], fill=40 + 10 * k); dd.ellipse([x, 228, x + 14, 242], fill=50)

    def race(dd):
        dd.rectangle([0, 250, 512, 400], fill=120); dd.rectangle([0, 150, 512, 250], fill=70)
        dd.polygon([(150, 300), (330, 280), (360, 310), (170, 330)], fill=20); dd.ellipse([150, 300, 200, 350], fill=10); dd.ellipse([300, 290, 350, 340], fill=10)
        dd.ellipse([360, 120, 440, 200], fill=16); dd.ellipse([380, 140, 420, 180], fill=90)

    def smoke(dd):
        dd.rectangle([0, 300, 512, 400], fill=150)
        for k in range(14):
            x, y, s = 256 + rng.normal(0, 40), 260 - k * 16, 60 + k * 6; dd.ellipse([x - s, y - s * 0.7, x + s, y + s * 0.7], fill=int(220 - k * 3))
        dd.rectangle([236, 220, 276, 300], fill=200)
        for x in (90, 120, 150): dd.rectangle([x, 300, x + 10, 340], fill=20)
    photo('photo_fighter', fighter); photo('photo_race', race); photo('photo_smoke', smoke)
    # the still life over the mantel: a jug, fruit and a table in bright flat colour, a pale mat round it
    P = Image.new('RGB', (600, 480), (226, 214, 180)); dd = ImageDraw.Draw(P)
    dd.rectangle([40, 40, 560, 440], fill=(60, 120, 120)); dd.polygon([(40, 300), (560, 260), (560, 440), (40, 440)], fill=(190, 70, 40))
    dd.rectangle([40, 40, 220, 300], fill=(220, 180, 60)); dd.ellipse([250, 120, 360, 300], fill=(40, 90, 60)); dd.rectangle([280, 80, 330, 140], fill=(40, 90, 60))
    for k, c in enumerate(((210, 60, 40), (230, 150, 40), (200, 40, 80), (240, 200, 90))):
        dd.ellipse([370 + k * 40, 250 - (k % 2) * 20, 420 + k * 40, 300 - (k % 2) * 20], fill=c)
    dd.polygon([(60, 330), (240, 310), (250, 420), (70, 430)], fill=(236, 230, 210))
    for k in range(6): dd.line([90 + k * 25, 320, 100 + k * 25, 420], fill=(60, 60, 140), width=4)
    _save(srgb_to_lin(np.asarray(P, np.float32) / 255), f'{out}/still_life.jpg')
    # the brick of the light well, seen close through the kitchenette window, a little greyed
    tint(ph('red_brick_03', 'Diffuse'), f'{out}/lightwell_color.jpg', (96, 62, 50), size=512, contrast=1.0)
    # Lisa's skirt: layered white tulle (u round the skirt, v down from the waist), soft folds, the black vine sprays
    # falling from the belt over its upper half
    TW, TH = 2048, 1024; Tl = Image.new('L', (TW, TH), 0); dt = ImageDraw.Draw(Tl)
    for k in range(9):
        x0 = (k + rng.uniform(-0.2, 0.2)) * TW / 9; x = x0; y = 0.0; ang = rng.uniform(-0.15, 0.15)
        for s in range(60):
            x2, y2 = x + math.sin(ang) * 9, y + 9
            dt.line([x, y, x2, y2], fill=255, width=max(2, int(7 - s * 0.1)))
            if s % 6 == 3:
                for side in (-1, 1):
                    lx, ly = x2 + side * rng.uniform(18, 34), y2 + rng.uniform(10, 26)
                    dt.ellipse([lx - 9, ly - 4, lx + 9, ly + 4], fill=255); dt.line([x2, y2, lx, ly], fill=255, width=2)
            x, y = x2, y2; ang += rng.uniform(-0.12, 0.12)
            if y > TH * 0.46: break
    spray = np.asarray(Tl.filter(ImageFilter.GaussianBlur(1.0)), np.float32) / 255
    u = np.arange(TW)[None, :] / TW; fold = 0.9 + 0.1 * np.sin(u * 2 * np.pi * 26)
    tulle = lin((232, 230, 226))[None, None] * fold[..., None] * np.ones((TH, 1, 1), np.float32)
    tulle = tulle * (1 - spray[..., None]) + lin((22, 22, 26))[None, None] * spray[..., None]
    _save(tulle, f'{out}/tulle_color.jpg')
    # the wheelchair's colour map: its teal leather made a worn brown (the chrome and the tyres kept)
    im = np.asarray(Image.open(os.path.join(CACHE, 'polyhaven', 'wheelchair_01', 'textures', 'wheelchair_01_diff_1k.jpg')).convert('RGB'), np.float32) / 255
    mx, mn = im.max(-1), im.min(-1); sat = (mx - mn) / np.maximum(mx, 1e-4)
    teal = (sat > 0.25) & (im[..., 1] + im[..., 2] > 1.6 * im[..., 0]); lum = im @ np.array([0.3, 0.59, 0.11], np.float32)
    k = lum / max(float(lum[teal].mean()), 1e-3); im = im.copy()
    im[teal] = np.clip(np.array([0.42, 0.25, 0.15], np.float32)[None, :] * k[teal][:, None] * 0.55, 0, 1)
    Image.fromarray((im * 255).astype(np.uint8)).save(f'{out}/wheelchair_diff.jpg', quality=92)


def uncut_gems(out):
    """Howard's showroom on 47th Street: dark speckled granite tiles, honey oak panelling, the vestibule's pale mint
    paint, black leather, blue velvet for the busts and trays; the photo wall's snapshots (the store's famous
    customers, posing with the owner), the hanging chains behind the cases, the 'KMH' letters, the vestibule door's
    'WILL RETURN' clock sign."""
    from PIL import ImageDraw, ImageFont
    ph = lambda i, m: os.path.join(CACHE, 'polyhaven', i, f'{m}.png')
    lin = lambda c: srgb_to_lin(np.array(c, np.float32) / 255)
    rng = np.random.default_rng(2012)
    # the floor: polished dark grey granite, a fine salt-and-pepper speck over the tile's own grain
    S = 2048; L = _lum(ph('granite_tile', 'Diffuse'), S); rel = (L / max(L.mean(), 1e-4)) ** 1.1
    sp = rng.random((S, S)).astype(np.float32); speck = np.where(sp > 0.985, 1.9, np.where(sp < 0.02, 0.45, 1.0)).astype(np.float32)
    speck = np.asarray(Image.fromarray((np.clip(speck / 2, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255 * 2
    _save(lin((58, 58, 62))[None, None] * (rel * speck)[..., None], f'{out}/floor_color.jpg')
    copy(ph('granite_tile', 'nor_gl'), f'{out}/floor_normal.jpg', size=1024)
    copy(ph('granite_tile', 'Rough'), f'{out}/floor_rough.jpg', size=1024, mode='L')
    # the panelling: a warm honey oak (the film's wall reads orange-gold under the LEDs)
    tint(ph('oak_veneer_01', 'Diffuse'), f'{out}/oak_color.jpg', (170, 104, 50), size=2048, contrast=1.15)
    copy(ph('oak_veneer_01', 'nor_gl'), f'{out}/oak_normal.jpg', size=1024)
    # the vestibule's walls: a pale mint paint; the showroom's other plaster a warm white
    tint(ph('painted_plaster_wall', 'Diffuse'), f'{out}/mint_color.jpg', (196, 222, 210), size=1024, contrast=0.25)
    tint(ph('painted_plaster_wall', 'Diffuse'), f'{out}/plaster_color.jpg', (226, 222, 214), size=1024, contrast=0.2)
    copy(ph('painted_plaster_wall', 'nor_gl'), f'{out}/plaster_normal.jpg', size=1024)
    tint(ph('brown_leather', 'Diffuse'), f'{out}/leather_color.jpg', (24, 22, 22), size=1024, contrast=1.0)
    copy(ph('brown_leather', 'nor_gl'), f'{out}/leather_normal.jpg', size=512)
    tint(ph('velour_velvet', 'Diffuse'), f'{out}/velvet_color.jpg', (58, 112, 140), size=512, contrast=0.9)
    tint(ph('velour_velvet', 'Diffuse'), f'{out}/tray_color.jpg', (30, 44, 86), size=512, contrast=0.9)
    # the photo wall: 16 framed snapshots in one atlas (4 x 4), each two or three figures posing arm in arm before a
    # bright party backdrop, a white border round the print
    A = 1024; c_ = A // 4; P = Image.new('RGB', (A, A), (240, 238, 232)); d = ImageDraw.Draw(P)
    backs = [(150, 40, 50), (30, 60, 120), (200, 170, 90), (60, 110, 80), (120, 120, 130), (180, 90, 40), (40, 40, 50), (210, 200, 190),
             (90, 40, 110), (160, 30, 30), (20, 90, 140), (200, 120, 140), (70, 70, 60), (230, 210, 120), (110, 160, 190), (50, 30, 20)]
    skins = [(224, 180, 150), (190, 140, 110), (120, 80, 60), (80, 52, 40), (210, 165, 135)]
    suits = [(20, 20, 24), (230, 230, 230), (40, 50, 90), (120, 20, 30), (200, 190, 170), (30, 90, 50), (240, 240, 245)]
    for k in range(16):
        x0, y0 = (k % 4) * c_, (k // 4) * c_; m = 14
        d.rectangle([x0 + m, y0 + m, x0 + c_ - m, y0 + c_ - m], fill=backs[k])
        for j in range(int(rng.integers(5, 12))):                                       # bokeh and party lights
            bx, by, r = x0 + m + rng.integers(0, c_ - 2 * m), y0 + m + rng.integers(0, c_ // 2), int(rng.integers(4, 14))
            d.ellipse([bx - r, by - r, bx + r, by + r], fill=tuple(int(min(255, v * 1.5 + 40)) for v in backs[k]))
        n = int(rng.integers(2, 4)); w = (c_ - 2 * m) / (n + 0.6)
        for j in range(n):
            cx = x0 + m + w * (j + 0.8); top = y0 + m + c_ * rng.uniform(0.22, 0.32); sk = skins[int(rng.integers(len(skins)))]
            su = suits[int(rng.integers(len(suits)))]
            d.rounded_rectangle([cx - w * 0.42, top + w * 0.42, cx + w * 0.42, y0 + c_ - m], radius=int(w * 0.25), fill=su)
            d.ellipse([cx - w * 0.2, top, cx + w * 0.2, top + w * 0.48], fill=sk)
            d.pieslice([cx - w * 0.22, top - w * 0.04, cx + w * 0.22, top + w * 0.3], 180, 360, fill=(30, 22, 18) if rng.random() < 0.7 else (120, 110, 100))
    a = np.asarray(P.filter(ImageFilter.GaussianBlur(1.1)), np.float32) / 255
    _save(srgb_to_lin(a), f'{out}/photos_color.jpg')
    # the chains hung behind the cases: gold and pearl strands on a lilac-lit back (u across, v down)
    W_, H_ = 1024, 1024; I = np.ones((H_, W_, 3), np.float32) * lin((212, 186, 222))
    for x in range(4, W_, 9):
        gold = rng.random() < 0.75; col = lin((214, 170, 80)) if gold else lin((236, 232, 222))
        drop = int(H_ * rng.uniform(0.55, 0.98)); wd = 3 if gold else 4
        v = np.arange(drop)[:, None]; shade = (0.75 + 0.25 * np.sin(v * (1.3 if gold else 0.9) + x))
        I[:drop, x:x + wd] = col[None, None] * shade[..., None]
    _save(I, f'{out}/chains_color.jpg')
    # the letters 'KMH' in silver on the cases' pink frieze (u across, v up)
    F = Image.new('RGB', (1024, 256), (228, 200, 210)); d = ImageDraw.Draw(F)
    try: font = ImageFont.truetype('georgiab.ttf', 150)
    except OSError: font = ImageFont.truetype('arialbd.ttf', 150)
    d.text((512, 128), 'KMH', fill=(150, 150, 160), font=font, anchor='mm')
    d.text((516, 132), 'KMH', fill=(96, 96, 108), font=font, anchor='mm')
    d.text((510, 126), 'KMH', fill=(198, 198, 208), font=font, anchor='mm')
    _save(srgb_to_lin(np.asarray(F, np.float32) / 255), f'{out}/kmh_color.jpg')
    # the vestibule door's sign: a white card, 'WILL RETURN', a clock face with red hands
    C = Image.new('RGB', (256, 320), (236, 236, 236)); d = ImageDraw.Draw(C)
    d.rectangle([6, 6, 249, 313], outline=(30, 60, 150), width=8)
    try: f2 = ImageFont.truetype('arialbd.ttf', 34)
    except OSError: f2 = ImageFont.load_default()
    d.text((128, 46), 'WILL RETURN', fill=(30, 40, 120), font=f2, anchor='mm')
    d.ellipse([38, 86, 218, 266], fill=(250, 250, 250), outline=(30, 60, 150), width=8)
    for k in range(12):
        a_ = k * math.pi / 6; d.line([128 + 70 * math.sin(a_), 176 - 70 * math.cos(a_), 128 + 80 * math.sin(a_), 176 - 80 * math.cos(a_)], fill=(20, 20, 20), width=5)
    d.line([128, 176, 128 + 50, 176 + 20], fill=(200, 30, 30), width=8); d.line([128, 176, 128 - 15, 176 - 60], fill=(200, 30, 30), width=8)
    _save(srgb_to_lin(np.asarray(C, np.float32) / 255), f'{out}/sign_color.jpg')


def twin_peaks(out):
    """The Red Room as dreamt in 1990: scarlet velvet drapes; the zigzag floor, cocoa and cream bands across the room;
    black crushed velvet on the club chairs, a figured damask in it; the chairs' bent wood bands; white marble."""
    ph = lambda i, m: os.path.join(CACHE, 'polyhaven', i, f'{m}.png')
    lin = lambda c: srgb_to_lin(np.array(c, np.float32) / 255)
    tint(ph('velour_velvet', 'Diffuse'), f'{out}/drape_color.jpg', (142, 10, 18), size=1024, contrast=0.8)
    copy(ph('velour_velvet', 'nor_gl'), f'{out}/drape_normal.jpg', size=1024)
    # the floor: one tile of 3.2 m (four zigs of 0.8 m across, ten bands of 0.32 m deep), drawn at twice the size
    # and brought down (the bands' edges smooth), a faint mottle and wear over the paint
    T, S = 3.2, 2048; n = S * 2
    u = (np.arange(n, dtype=np.float32) + 0.5) / n * T
    U, V = np.meshgrid(u, u)
    P, A, Wb = 0.8, 0.34, 0.32
    tri = A * 2 * np.abs((U / P) % 1.0 - 0.5)
    band = np.floor((V - tri) / Wb).astype(np.int32) % 2
    m = np.asarray(Image.fromarray((band * 255).astype(np.uint8)).resize((S, S), Image.LANCZOS), np.float32) / 255
    cream, cocoa = lin((214, 190, 156)), lin((70, 44, 31))
    mott = 0.95 + 0.1 * _noise(S, 40, 7)[..., None]
    wear = 1.0 + 0.05 * (_noise(S, 6, 8)[..., None] - 0.5)
    _save((cocoa[None, None] * (1 - m[..., None]) + cream[None, None] * m[..., None]) * mott * wear, f'{out}/floor_color.jpg')
    # the chairs: near-black crushed velvet, a damask figure showing in its pile
    tint(ph('quatrefoil_jacquard_fabric', 'Diffuse'), f'{out}/chair_color.jpg', (30, 25, 28), size=1024, contrast=1.5)
    copy(ph('velour_velvet', 'nor_gl'), f'{out}/chair_normal.jpg', size=1024)
    tint(ph('rosewood_veneer1', 'Diffuse'), f'{out}/band_color.jpg', (122, 64, 32), size=1024, contrast=1.1)
    tint(ph('marble_01', 'Diffuse'), f'{out}/marble_color.jpg', (226, 222, 214), size=1024, contrast=0.5)


def mr_robot(out):
    """The arcade on the night of the hack: a worn concrete floor; the roll-shutter wall with the old painted CONEY
    letters; skee-ball lanes (maple boards, the target's rings, the lit backglass); the signs (GAMES in three neons,
    TICKETS banners, the CONCESSION board, TICKET CENTER, NO SMOKING); the 00 machine's face; the prize cases'
    shelves; slot and cabinet faces; the two screens on the hackers' table."""
    from PIL import ImageDraw, ImageFont
    ph = lambda i, m: os.path.join(CACHE, 'polyhaven', i, f'{m}.png' if os.path.exists(os.path.join(CACHE, 'polyhaven', i, f'{m}.png')) else f'{m}.jpg')
    def font(name, size):
        for n in (name, 'arialbd.ttf'):
            try: return ImageFont.truetype(n, size)
            except OSError: pass
        return ImageFont.load_default()
    rng = np.random.default_rng(59)
    # the floor: worn concrete, dark and dirty, sealer gone in the walkways
    tint(ph('worn_concrete_floor', 'Diffuse'), f'{out}/floor_color.jpg', (64, 61, 58), size=2048, contrast=0.55)
    copy(ph('worn_concrete_floor', 'nor_gl'), f'{out}/floor_normal.jpg', size=1024)
    copy(ph('worn_concrete_floor', 'Rough'), f'{out}/floor_rough.jpg', size=1024, mode='L')
    # the shutters and the corrugated wall: painted metal, faded
    tint(ph('painted_metal_shutter', 'Diffuse'), f'{out}/shutter_color.jpg', (118, 122, 124), size=1024, contrast=0.9)
    copy(ph('painted_metal_shutter', 'nor_gl'), f'{out}/shutter_normal.jpg', size=1024)
    tint(ph('corrugated_iron_02', 'Diffuse'), f'{out}/iron_color.jpg', (92, 96, 98), size=1024, contrast=0.9)
    copy(ph('corrugated_iron_02', 'nor_gl'), f'{out}/iron_normal.jpg', size=1024)
    # the old CONEY letters painted on the corrugated wall (a 4 x 2 m panel), chipped
    W_, H_ = 2048, 1024
    base = np.asarray(Image.open(f'{out}/iron_color.jpg').resize((1024, 1024)), np.float32) / 255
    base = np.tile(base, (1, 2, 1))[:, :W_]
    P = Image.new('L', (W_, H_), 0); d = ImageDraw.Draw(P)
    d.text((W_ // 2, H_ // 2 + 40), 'CONEY', fill=255, font=font('impact.ttf', 640), anchor='mm')
    m = np.asarray(P, np.float32) / 255 * (_noise(1024, 3, 5)[:, :].repeat(2, 1)[:, :W_] > 0.28)
    paint = np.array([196, 160, 52], np.float32) / 255 * (0.8 + 0.3 * base.mean(-1, keepdims=True))
    out_ = base * (1 - m[..., None]) + paint * m[..., None]
    Image.fromarray((np.clip(out_, 0, 1) * 255).astype(np.uint8)).save(f'{out}/coney_color.jpg', quality=92)
    # the walls: painted block, a dark aubergine; the ceiling (bounce only)
    tint(ph('painted_concrete', 'Diffuse'), f'{out}/wall_color.jpg', (46, 36, 44), size=1024, contrast=0.6)
    copy(ph('painted_concrete', 'nor_gl'), f'{out}/wall_normal.jpg', size=1024)
    tint(ph('plywood', 'Diffuse'), f'{out}/lane_color.jpg', (196, 158, 104), size=1024, contrast=0.8)
    tint(ph('wood_table_worn', 'Diffuse'), f'{out}/table_color.jpg', (40, 34, 30), size=1024, contrast=0.8)

    def neon(draw, xy, text, f, colour, glow=10):
        """Neon tubes drawn as text: a soft wide glow, the tube, its white-hot core."""
        L = Image.new('RGB', draw.im.size if hasattr(draw, 'im') else (1, 1), (0, 0, 0))
        return L

    def neon_board(size, lines, bg=(8, 6, 10), out_name=None):
        """A sign board of neon lines [(text, font, size, colour, y)]: the glow blurred under the tube; written as the
        colour map (also the emission map)."""
        img = Image.new('RGB', size, bg)
        glow = Image.new('RGB', size, (0, 0, 0)); g = ImageDraw.Draw(glow)
        tube = Image.new('RGB', size, (0, 0, 0)); t = ImageDraw.Draw(tube)
        for text, fn, fs, col, y in lines:
            F = font(fn, fs)
            g.text((size[0] // 2, y), text, font=F, fill=col, anchor='mm', stroke_width=fs // 9, stroke_fill=col)
            t.text((size[0] // 2, y), text, font=F, fill=(0, 0, 0), anchor='mm', stroke_width=max(2, fs // 22), stroke_fill=tuple(min(255, int(c * 0.6 + 110)) for c in col))
        gl = np.asarray(glow.filter(ImageFilter.GaussianBlur(size[1] / 40)), np.float32) * 1.3
        tb = np.asarray(tube, np.float32)
        o = np.clip(np.asarray(img, np.float32) + gl * 0.55 + tb, 0, 255)
        Image.fromarray(o.astype(np.uint8)).save(f'{out}/{out_name}', quality=92)
    neon_board((1024, 640), [('GAMES', 'impact.ttf', 190, (255, 40, 60), 130), ('GAMES', 'impact.ttf', 170, (196, 60, 255), 320),
                             ('GAMES', 'impact.ttf', 150, (40, 230, 170), 495)], out_name='sign_games.jpg')
    neon_board((1024, 384), [('Tickets', 'BRUSHSCI.TTF', 240, (255, 214, 40), 190)], bg=(150, 14, 20), out_name='sign_tickets.jpg')
    # CONCESSION: a white light box, black letters, a little horse and rider at the left
    C = Image.new('RGB', (2048, 256), (236, 236, 228)); d = ImageDraw.Draw(C)
    d.text((1100, 128), 'CONCESSION', fill=(18, 18, 20), font=font('impact.ttf', 200), anchor='mm')
    d.ellipse((90, 40, 260, 210), outline=(18, 18, 20), width=10); d.polygon([(130, 170), (170, 80), (220, 100), (200, 175)], fill=(18, 18, 20))
    C.save(f'{out}/sign_concession.jpg', quality=92)
    T = Image.new('RGB', (1024, 384), (24, 18, 40)); d = ImageDraw.Draw(T)
    d.rounded_rectangle((20, 20, 1004, 364), 40, outline=(240, 210, 60), width=14)
    d.text((512, 150), 'TICKET', fill=(255, 226, 90), font=font('BRUSHSCI.TTF', 170), anchor='mm', stroke_width=4, stroke_fill=(150, 40, 20))
    d.text((512, 290), 'CENTER', fill=(255, 255, 255), font=font('impact.ttf', 120), anchor='mm')
    T.save(f'{out}/sign_ticketcenter.jpg', quality=92)
    N = Image.new('RGB', (512, 256), (236, 232, 226)); d = ImageDraw.Draw(N)
    d.rectangle((6, 6, 506, 250), outline=(180, 20, 24), width=10)
    d.text((256, 90), 'NO', fill=(180, 20, 24), font=font('arialbd.ttf', 90), anchor='mm'); d.text((256, 180), 'SMOKING', fill=(180, 20, 24), font=font('arialbd.ttf', 80), anchor='mm')
    N.save(f'{out}/sign_nosmoking.jpg', quality=90)
    # a skee-ball lane's target, seen from the player: the white board, the yellow rings, the black holes and numbers
    S = 1024; Tg = Image.new('RGB', (S, S), (232, 226, 210)); d = ImageDraw.Draw(Tg)
    cx, cy = S // 2, int(S * 0.62)
    for r, c in ((470, (240, 196, 40)), (430, (232, 226, 210)), (340, (240, 196, 40)), (300, (232, 226, 210)), (220, (240, 196, 40)), (180, (232, 226, 210)),
                 (110, (240, 196, 40)), (74, (16, 16, 18))):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=c)
    for (dx, dy) in ((-320, -330), (320, -330)):
        d.ellipse((cx + dx - 56, cy + dy - 56, cx + dx + 56, cy + dy + 56), fill=(16, 16, 18))
    F = font('impact.ttf', 60)
    for txt, y in (('10', 450), ('20', 320), ('30', 200), ('40', 92)):
        d.text((cx, cy + y - 20 if y > 100 else cy - 160), txt, fill=(170, 24, 28), font=F, anchor='mm')
    Tg.save(f'{out}/lane_target.jpg', quality=92)
    # the backglass over each lane, lit: THUNDER BALL in red and yellow on a pale ground, stars, the score
    Bg = Image.new('RGB', (1024, 512), (238, 232, 214)); d = ImageDraw.Draw(Bg)
    d.text((512, 70), '* FUN FOR ALL! *', fill=(196, 30, 36), font=font('BRUSHSCI.TTF', 70), anchor='mm')
    d.text((512, 200), 'THUNDER BALL', fill=(214, 150, 20), font=font('impact.ttf', 150), anchor='mm', stroke_width=6, stroke_fill=(30, 40, 120))
    d.rectangle((362, 300, 662, 420), fill=(14, 12, 12)); d.text((512, 360), '888 8', fill=(240, 30, 30), font=font('consolab.ttf', 92), anchor='mm')
    for k in range(10): x = 40 + 105 * k; d.regular_polygon((x, 470, 18), 5, fill=(40, 60, 170))
    Bg.save(f'{out}/lane_backglass.jpg', quality=92)
    # the 00 machine's face: red, two big rings with white rims and lamps, an ADC-ish name across the top
    O = Image.new('RGB', (1024, 1024), (150, 18, 22)); d = ImageDraw.Draw(O)
    d.text((512, 150), 'A.D.C.', fill=(250, 214, 60), font=font('impact.ttf', 210), anchor='mm', stroke_width=8, stroke_fill=(60, 10, 10))
    for cx_ in (300, 724):
        d.ellipse((cx_ - 200, 360, cx_ + 200, 760), fill=(240, 236, 228)); d.ellipse((cx_ - 168, 392, cx_ + 168, 728), fill=(120, 14, 18))
        d.ellipse((cx_ - 60, 500, cx_ + 60, 620), fill=(30, 6, 8))
        for k in range(16):
            a = k / 16 * 6.283; d.ellipse((cx_ + 184 * np.cos(a) - 10, 560 + 184 * np.sin(a) - 10, cx_ + 184 * np.cos(a) + 10, 560 + 184 * np.sin(a) + 10), fill=(255, 236, 170))
    d.rectangle((120, 840, 904, 980), fill=(20, 16, 16)); d.text((512, 910), 'WIN TICKETS', fill=(250, 214, 60), font=font('impact.ttf', 90), anchor='mm')
    O.save(f'{out}/machine_00.jpg', quality=92)
    # the prize cases behind the counter's glass: shelves of plush, toys and candy, in colour, lit from above
    A = 1024; Pz = Image.new('RGB', (A * 2, A), (30, 26, 30)); d = ImageDraw.Draw(Pz)
    for s_, y0 in enumerate((40, 360, 690)):
        d.rectangle((0, y0 + 280, A * 2, y0 + 300), fill=(190, 186, 176))
        x = 10
        while x < A * 2 - 60:
            w = int(rng.integers(40, 120)); h = int(rng.integers(80, 260)); c = tuple(int(v) for v in rng.integers(40, 255, 3))
            if rng.random() < 0.5: d.ellipse((x, y0 + 280 - h, x + w, y0 + 280), fill=c)
            else: d.rounded_rectangle((x, y0 + 280 - h, x + w, y0 + 280), 12, fill=c)
            x += w + int(rng.integers(4, 20))
    Pz.save(f'{out}/prizes.jpg', quality=90)
    # slot machines' and cabinets' faces (lit: emission), the change machine
    for k, (title, col) in enumerate((('JACKPOT WINS', (210, 40, 60)), ('LUCKY 7', (40, 90, 200)), ('TRIPLE', (230, 150, 20)))):
        Sl = Image.new('RGB', (512, 1024), col); d = ImageDraw.Draw(Sl)
        d.text((256, 120), title, fill=(255, 240, 140), font=font('impact.ttf', 74), anchor='mm', stroke_width=4, stroke_fill=(20, 10, 10))
        d.rectangle((60, 300, 452, 520), fill=(244, 240, 230))
        for j, sym in enumerate(('7', 'BAR', '7')): d.text((125 + j * 131, 410), sym, fill=(200, 20, 30), font=font('impact.ttf', 80), anchor='mm')
        d.rectangle((60, 600, 452, 900), fill=tuple(int(c * 0.5) for c in col)); d.text((256, 750), '$ $ $', fill=(255, 220, 90), font=font('impact.ttf', 90), anchor='mm')
        Sl.save(f'{out}/slot_{k}.jpg', quality=90)
    for k, (title, col) in enumerate((('SUPER ATTACK', (30, 30, 120)), ('ROAD RACER', (20, 110, 60)), ('STAR BLASTER', (110, 20, 110)), ('HOCKEY', (160, 20, 30)))):
        Cb = Image.new('RGB', (512, 1024), (12, 12, 14)); d = ImageDraw.Draw(Cb)
        d.rectangle((0, 0, 512, 200), fill=col); d.text((256, 100), title, fill=(255, 230, 90), font=font('impact.ttf', 70), anchor='mm', stroke_width=4, stroke_fill=(0, 0, 0))
        d.rectangle((50, 260, 462, 600), fill=tuple(int(c * 0.6 + 20) for c in col))
        for j in range(30):
            p_ = rng.integers(60, 440, 2); s_ = rng.integers(10, 40)
            d.rectangle((int(p_[0]), int(p_[1]), int(p_[0] + s_), int(p_[1] + s_)), fill=tuple(int(v) for v in rng.integers(80, 255, 3)))
        Cb.save(f'{out}/cabinet_{k}.jpg', quality=90)
    Ch = Image.new('RGB', (512, 1024), (40, 90, 170)); d = ImageDraw.Draw(Ch)
    d.rectangle((40, 360, 472, 470), fill=(236, 236, 236)); d.text((256, 415), 'CHANGE', fill=(30, 60, 140), font=font('impact.ttf', 90), anchor='mm')
    d.rectangle((150, 140, 362, 300), fill=(20, 20, 24)); d.text((256, 220), '$1 $5 $10 $20', fill=(120, 240, 120), font=font('consolab.ttf', 30), anchor='mm')
    Ch.save(f'{out}/change.jpg', quality=90)
    # the two screens on the hackers' table: the desktop's pale cyan and the terminal running the encryption
    Dk = Image.new('RGB', (1024, 640), (120, 214, 222)); d = ImageDraw.Draw(Dk)
    a_ = np.asarray(Dk, np.float32); yy = np.linspace(0, 1, 640)[:, None, None]
    a_ = a_ * (0.85 + 0.25 * yy) + 18 * (_noise(1024, 40, 9)[:640, :, None] - 0.5)
    Dk = Image.fromarray(np.clip(a_, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(Dk)
    for j in range(6): d.rectangle((20, 30 + j * 80, 70, 80 + j * 80), fill=(236, 240, 244))
    Dk.save(f'{out}/screen_desktop.jpg', quality=92)
    Tm = Dk.copy(); d = ImageDraw.Draw(Tm)
    d.rectangle((150, 60, 760, 560), fill=(46, 50, 56)); d.rectangle((150, 60, 760, 84), fill=(200, 204, 210))
    F = font('consola.ttf', 22); lines = ['Executing FunSociety', 'Loading Source of Entropy', '##################    COMPLETE', '', 'Generating Keys',
                                          '##################    COMPLETE', '', 'Locating target files.', 'Beginning crypto operations',
                                          'Encrypting /bin', 'Encrypting /boot', 'Encrypting /dev', 'Encrypting /etc', 'Encrypting /home', '_']
    for j, ln in enumerate(lines): d.text((166, 96 + j * 30), ln, fill=(222, 226, 222), font=F)
    Tm.save(f'{out}/screen_terminal.jpg', quality=92)


def house_md(out):
    """The Department of Diagnostic Medicine (Princeton-Plainsboro, the third season): sapele panelling read as a warm
    orange-red, sage paint, a charcoal carpet, the corridor's pale tiles; the medical books' spines; the office door's
    frosted lettering; the giant red and white ball on House's desk; the whiteboard's ghosted marker."""
    from PIL import ImageDraw, ImageFont
    ph = lambda i, m: os.path.join(CACHE, 'polyhaven', i, f'{m}.png')
    acg = lambda i, m: os.path.join(CACHE, 'ambientcg', i, f'{i}_2K-JPG_{m}.jpg')
    lin = lambda c: srgb_to_lin(np.array(c, np.float32) / 255)
    rng = np.random.default_rng(2006)
    def font(name, size):
        for n in (name, 'arial.ttf'):
            try: return ImageFont.truetype(n, size)
            except OSError: pass
        return ImageFont.load_default()
    # the carpet: a dense charcoal loop pile
    tint(acg('Carpet013', 'Color'), f'{out}/carpet_color.jpg', (58, 58, 62), contrast=0.7)
    copy(acg('Carpet013', 'NormalGL'), f'{out}/carpet_normal.jpg', size=1024)
    copy(acg('Carpet013', 'Roughness'), f'{out}/carpet_rough.jpg', size=1024, mode='L')
    # the corridor: large pale tiles, warm grey
    tint(ph('large_floor_tiles_02', 'Diffuse'), f'{out}/tile_color.jpg', (184, 178, 166), contrast=0.8)
    copy(ph('large_floor_tiles_02', 'nor_gl'), f'{out}/tile_normal.jpg', size=1024)
    copy(ph('large_floor_tiles_02', 'Rough'), f'{out}/tile_rough.jpg', size=1024, mode='L')
    # the panelling: sapele veneer, the show's orange-red
    tint(ph('sapele_veneer', 'Diffuse'), f'{out}/panel_color.jpg', (124, 50, 30), size=2048, contrast=1.15)
    # outside the office's windows (seen in slivers between the blinds): a pale overcast sky, campus trees, a brick
    # wing across the lawn (u along the wall, v up)
    Wo, Ho = 2048, 512; Y = np.linspace(0, 1, Ho)[:, None, None]
    sky = lin((214, 224, 236)) * (1 - Y) + lin((236, 238, 238)) * Y
    O = np.repeat(sky, Wo, axis=1)
    trees = _noise(Wo, 18, 5)[:Ho] if Ho <= Wo else None
    crown = 0.55 + 0.25 * np.asarray(Image.fromarray((_noise(Wo, 40, 6) * 255).astype(np.uint8)).resize((Wo, 1)), np.float32)[0] / 255
    rows = np.arange(Ho)[:, None] / Ho
    tm = (rows > (1 - crown[None, :])).astype(np.float32)
    leaf = (lin((70, 92, 58)) * (0.7 + 0.5 * trees[..., None]))
    O = O * (1 - tm[..., None]) + leaf * tm[..., None]
    bm_ = ((rows > 0.62) & (rows < 0.9)).astype(np.float32) * (np.sin(np.arange(Wo) / Wo * 6.28 * 3) > -0.2)[None, :]
    O = O * (1 - bm_[..., None]) + lin((150, 82, 60))[None, None] * bm_[..., None]
    _save(O, f'{out}/outside.jpg')
    copy(ph('sapele_veneer', 'nor_gl'), f'{out}/panel_normal.jpg', size=1024)
    # paint: the suite's sage, the corridor's warm white, the soffits
    tint(ph('painted_plaster_wall', 'Diffuse'), f'{out}/sage_color.jpg', (168, 176, 150), size=1024, contrast=0.2)
    tint(ph('painted_plaster_wall', 'Diffuse'), f'{out}/white_color.jpg', (226, 223, 214), size=1024, contrast=0.2)
    copy(ph('painted_plaster_wall', 'nor_gl'), f'{out}/paint_normal.jpg', size=1024)
    # the medical books: 1024 x 512, rows of spines (u across, v up): textbooks in red, green, navy, cream, black,
    # gold bands and titles, a few journals; each row a shelf's worth (u 0..1 = 0.9 m of books)
    W_, H_ = 2048, 1024; B = Image.new('RGB', (W_, H_), (40, 36, 32)); d = ImageDraw.Draw(B)
    cols = [(130, 22, 26), (24, 64, 40), (26, 36, 72), (214, 204, 178), (28, 26, 26), (96, 30, 36), (46, 90, 120), (180, 150, 70),
            (70, 70, 74), (150, 60, 30), (220, 220, 214), (36, 110, 90), (120, 100, 140)]
    rows = 4; rh = H_ // rows
    for r in range(rows):
        x = 0
        while x < W_:
            w = int(rng.integers(26, 70)); h = int(rh * rng.uniform(0.7, 0.98)); c = cols[int(rng.integers(len(cols)))]
            y1 = (r + 1) * rh; y0 = y1 - h
            d.rectangle([x, y0, x + w - 2, y1], fill=c)
            g = (200, 170, 90) if rng.random() < 0.6 else (236, 232, 220)
            for k in range(int(rng.integers(1, 4))):                                   # bands and a title block
                yb = y0 + int(h * rng.uniform(0.08, 0.85)); d.rectangle([x + 3, yb, x + w - 5, yb + int(rng.integers(3, 8))], fill=g)
            ty = y0 + int(h * 0.3); d.rectangle([x + w // 2 - 3, ty, x + w // 2 + 2, ty + int(h * 0.35)], fill=tuple(int(v * 0.85) for v in g))
            d.line([x + w - 2, y0, x + w - 2, y1], fill=(20, 18, 16), width=2)
            x += w
    _save(srgb_to_lin(np.asarray(B.filter(ImageFilter.GaussianBlur(0.6)), np.float32) / 255), f'{out}/spines_color.jpg')
    # the office door's lettering, frosted on the glass (RGBA: the alpha cuts the letters out)
    L = Image.new('RGBA', (2048, 512), (236, 238, 236, 0)); d = ImageDraw.Draw(L)
    d.text((1024, 190), 'GREGORY HOUSE, M.D.', fill=(236, 238, 236, 255), font=font('arialbd.ttf', 150), anchor='mm')
    d.text((1024, 360), 'DEPARTMENT OF DIAGNOSTIC MEDICINE', fill=(236, 238, 236, 255), font=font('arial.ttf', 92), anchor='mm')
    L.save(f'{out}/lettering.png')
    # the ball: an equirectangular map, red and white halves meeting along a tennis ball's seam (the zero set of
    # z - (x^2 - y^2) on the sphere), a pale seam line between
    Wb, Hb = 1024, 512
    u = (np.arange(Wb) + 0.5) / Wb * 2 * np.pi; v = (np.arange(Hb) + 0.5) / Hb * np.pi
    U, V = np.meshgrid(u, v)
    x, y, z = np.sin(V) * np.cos(U), np.sin(V) * np.sin(U), np.cos(V)
    f = z - 0.9 * (x * x - y * y)
    red, white, seam = lin((176, 28, 30)), lin((232, 228, 218)), lin((200, 196, 186))
    m = np.clip(f / 0.02 + 0.5, 0, 1)[..., None]
    I = red * m + white * (1 - m)
    edge = np.exp(-(f / 0.018) ** 2)[..., None]
    I = I * (1 - edge * 0.8) + seam * edge * 0.8
    fuzz = 0.94 + 0.08 * _noise(512, 2, 3)
    fuzz = np.asarray(Image.fromarray((fuzz * 255).astype(np.uint8)).resize((Wb, Hb)), np.float32)[..., None] / 255
    _save(I * fuzz, f'{out}/ball_color.jpg')
    # the whiteboard as baked (the web draws the case's notes over it live): white, a faint ghost of wiped marker
    Wh = Image.new('RGB', (1024, 768), (238, 240, 240)); d = ImageDraw.Draw(Wh)
    for k in range(9):
        y0 = 120 + k * 64; d.line([90, y0, 90 + int(rng.integers(280, 720)), y0 + int(rng.integers(-6, 6))], fill=(222, 226, 228), width=10)
    _save(srgb_to_lin(np.asarray(Wh.filter(ImageFilter.GaussianBlur(6)), np.float32) / 255), f'{out}/board_color.jpg')
    # the framed prints on the office walls: an anatomical plate (warm paper, a red figure) and a guitar print
    P = Image.new('RGB', (512, 640), (226, 214, 188)); d = ImageDraw.Draw(P)
    d.ellipse([206, 60, 306, 170], outline=(150, 40, 30), width=6); d.rectangle([196, 170, 316, 420], outline=(150, 40, 30), width=6)
    for k in range(12): d.line([210 + k * 8, 190, 200 + k * 10, 400], fill=(170, 60, 40), width=2)
    d.line([196, 200, 120, 390], fill=(150, 40, 30), width=8); d.line([316, 200, 392, 390], fill=(150, 40, 30), width=8)
    d.line([226, 420, 210, 600], fill=(150, 40, 30), width=8); d.line([286, 420, 302, 600], fill=(150, 40, 30), width=8)
    _save(srgb_to_lin(np.asarray(P.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255), f'{out}/print_anatomy.jpg')
    # two more for the computer corner: a skeleton plate (dark ground, bone-white figure) and an old botanical chart
    P = Image.new('RGB', (512, 640), (40, 44, 48)); d = ImageDraw.Draw(P); bone = (226, 220, 200)
    d.ellipse([216, 50, 296, 140], outline=bone, width=7); d.line([256, 140, 256, 380], fill=bone, width=8)
    for k in range(7): d.arc([186, 170 + k * 22, 326, 230 + k * 22], 200, 340, fill=bone, width=5)
    d.ellipse([206, 370, 306, 430], outline=bone, width=7)
    for sx in (-1, 1):
        d.line([256 + sx * 40, 160, 256 + sx * 110, 330], fill=bone, width=6); d.line([256 + sx * 110, 330, 256 + sx * 130, 450], fill=bone, width=5)
        d.line([256 + sx * 30, 420, 256 + sx * 40, 600], fill=bone, width=7)
    _save(srgb_to_lin(np.asarray(P.filter(ImageFilter.GaussianBlur(1.0)), np.float32) / 255), f'{out}/print_skeleton.jpg')
    P = Image.new('RGB', (512, 640), (214, 200, 160)); d = ImageDraw.Draw(P)
    for k in range(9):
        cx, cy = 90 + (k % 3) * 166, 110 + (k // 3) * 190
        d.ellipse([cx - 44, cy - 54, cx + 44, cy + 54], outline=(110, 80, 50), width=4); d.line([cx, cy - 54, cx, cy + 70], fill=(70, 100, 60), width=4)
        d.ellipse([cx - 22, cy - 26, cx + 22, cy + 26], fill=(150, 60, 50))
    _save(srgb_to_lin(np.asarray(P.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255), f'{out}/print_plates.jpg')
    # four black-and-white photographs for the computer corner (old hospital buildings, a lecture theatre): in one
    # 2 x 2 atlas, each print with its white mount
    A = 1024; c_ = A // 2; Ph = Image.new('L', (A, A), 236); d = ImageDraw.Draw(Ph)
    for k in range(4):
        x0, y0 = (k % 2) * c_ + 40, (k // 2) * c_ + 40; w = c_ - 80
        g = Image.new('L', (w, w), int(rng.integers(150, 200))); gd = ImageDraw.Draw(g)
        for j in range(int(rng.integers(3, 6))):                                   # building masses, windows in rows
            bx = int(rng.integers(0, w - 80)); bw = int(rng.integers(80, 220)); bh = int(rng.integers(120, 300))
            tone = int(rng.integers(40, 120)); gd.rectangle([bx, w - bh, bx + bw, w], fill=tone)
            for yy in range(w - bh + 14, w - 10, 26):
                for xx in range(bx + 10, bx + bw - 10, 22): gd.rectangle([xx, yy, xx + 10, yy + 14], fill=min(255, tone + 70))
        gd.rectangle([0, int(w * 0.86), w, w], fill=60)
        Ph.paste(g.filter(ImageFilter.GaussianBlur(1.4)), (x0, y0))
    _save(srgb_to_lin(np.repeat(np.asarray(Ph, np.float32)[..., None], 3, -1) / 255), f'{out}/photos_bw.jpg')
    # the wall clock's face
    C = Image.new('RGB', (512, 512), (240, 240, 236)); d = ImageDraw.Draw(C)
    for k in range(12):
        a_ = k * math.pi / 6; d.line([256 + 200 * math.sin(a_), 256 - 200 * math.cos(a_), 256 + 236 * math.sin(a_), 256 - 236 * math.cos(a_)], fill=(20, 20, 20), width=12 if k % 3 == 0 else 6)
    _save(srgb_to_lin(np.asarray(C, np.float32) / 255), f'{out}/clock_face.jpg')


if __name__ == '__main__':
    room = sys.argv[1]
    out = os.path.join(ROOT, 'pipeline', 'out', 'textures', room); os.makedirs(out, exist_ok=True)
    globals()[room.replace('-', '_')](out)   # room ids may have hyphens (the-matrix)
    print('ok', sorted(os.listdir(out)))
