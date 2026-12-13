"""python sheets.py -- OUTDIR      model check sheets, rendered in the cloud with the show's own toon look:
  face_sheet.jpg  every head (bear, fox, seal, arjun, meera, sam): front / 3/4 / side x every expression in arctic.EXPR
  prop_sheet.jpg  every prop, copied onto a clean patch of snow, seen 3/4 from above
  size_lineup.jpg everyone side by side, orthographic at one scale (100 px = 1 m) with a 1 m bar
Check these BEFORE the scene stills: a wrong eye, colour or size shows here first."""
import sys, os, math, tempfile
ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ROOT)
OUT = sys.argv[sys.argv.index('--') + 1:][0]; os.makedirs(OUT, exist_ok=True)
import bpy, scene as S, anim as AN, toon as T, arctic as A
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw
sc = S.build(); O = T.O; TMP = tempfile.mkdtemp()
sc.eevee.taa_render_samples = 8; sc.render.use_freestyle = False; sc.render.resolution_percentage = 100
STAGE = Vector((100.0, 100.0, 0.0))                     # an empty patch of snow inside the horizon ring
A.blinks = lambda t, seed=0, every=None, dur=None: 0.0  # no random blinks on a check sheet


def hide_far():
    for o in bpy.data.objects:                         # sky stages (the fur block costs GBs) + loose particles
        if o.matrix_world.translation.x > 450 or o.name.startswith(('snowfall', 'breath', 'sniff', 'flake')):
            o.hide_render = True


def shoot(path, loc, tgt, lens=50, res=(200, 200)):
    sc.render.resolution_x, sc.render.resolution_y = res
    T.look(sc.camera, tuple(loc), tuple(tgt), lens); sc.render.filepath = path
    bpy.ops.render.render(write_still=True); return Image.open(path).convert('RGB')


# ------------------------------------------------------------------ faces
HEADS = [('bear', 's33', 88.0), ('fox', 's07', 13.2), ('seal', 's07', 13.2), ('arjun', 's27', 65.8), ('meera', 's27', 65.8), ('sam', 's27', 65.8)]
EX = list(A.EXPR); TS = 160
rows = []
SAVED = {o.name: o.hide_render for o in bpy.data.objects}
def keep_near(c, R=10.0):                               # only what is near the head is synced: ~10x faster tiles
    for o in bpy.data.objects:
        if o.type in ('MESH', 'CURVE', 'LIGHT') and o.type != 'LIGHT' and (o.matrix_world.translation - c).length > R:
            o.hide_render = True
ONLY = os.environ.get('SHEET_HEADS')
for nm, shot, t in [h for h in HEADS if not ONLY or h[0] in ONLY.split(',')]:
    for o in bpy.data.objects: o.hide_render = SAVED.get(o.name, o.hide_render)
    AN.apply(shot, t); hide_far(); bpy.context.view_layer.update()
    F = O['F_' + nm]; c = F['root'].matrix_world.translation.copy(); r = F['r']
    keep_near(c); print('HEAD', nm, flush=True)
    for other, root in O['humans'].items():            # a neighbour's parka filled meera's side tile: hide the others
        if other != nm:
            for o in root.children_recursive: o.hide_render = True
    if 'nose' in F['parts']: c = c.lerp(F['parts']['nose'].matrix_world.translation, 0.5)   # frame the face, not the skull
    if 'nose' in F['parts']:
        f = F['parts']['nose'].matrix_world.translation - c
    else:
        f = F['root'].matrix_world.col[0].xyz
    f = Vector((f.x, f.y, 0)).normalized(); sd = Vector((-f.y, f.x, 0))
    for vname, a in (('front', 0), ('3/4', 40), ('side', 90)):
        ra = math.radians(a); d = f * math.cos(ra) + sd * math.sin(ra)
        tiles = []
        for e in EX:
            A.face(F, 5.0, [(0.0, e)], seed=1); bpy.context.view_layer.update()
            tiles.append(shoot(os.path.join(TMP, 'f.png'), c + d * r * 8.5 + Vector((0, 0, r * 0.6)), c, 50, (TS, TS)))
        rows.append((f'{nm} {vname}', tiles))
W = 110 + TS * len(EX); H = 24 + TS * len(rows)
sheet = Image.new('RGB', (W, H), (255, 255, 255)); dr = ImageDraw.Draw(sheet)
for j, e in enumerate(EX): dr.text((110 + j * TS + 4, 6), e, fill=(0, 0, 0))
for i, (lab, tiles) in enumerate(rows):
    dr.text((6, 24 + i * TS + TS // 2), lab, fill=(0, 0, 0))
    for j, im in enumerate(tiles): sheet.paste(im, (110 + j * TS, 24 + i * TS))
if rows: sheet.save(os.path.join(OUT, 'face_sheet.jpg'), quality=88); print('FACES done', flush=True)   # SHEET_HEADS=none: props + lineup only
if os.environ.get('SHEET_FACES_ONLY'): sys.exit(0)

for o in bpy.data.objects: o.hide_render = SAVED.get(o.name, o.hide_render)
# ------------------------------------------------------------------ props
AN.apply('s30', 78.5)
PROPS = [('tent', O['tent']), ('stove + pot', O['stove']), ('cooler', O['foodbox']), ('sled', bpy.data.objects['sled0']),
         ('flare gun', O['flaregun']), ('bag', O['bag']), ('notebook', O['notebook']), ('binoculars', O['bino']), ('phone', O['phone'])]
tiles = []
for k, (lab, src) in enumerate(PROPS):
    objs = [src] + list(src.children_recursive); cp = {}
    for o in objs:
        n = o.copy(); bpy.context.scene.collection.objects.link(n); cp[o] = n
    for o, n in cp.items():
        if o.parent in cp: n.parent = cp[o.parent]; n.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    root = cp[src]; s_ = src.matrix_world.to_scale(); root.parent = None
    pos = STAGE + Vector((k * 6.0, 0, 0))
    root.matrix_world = Matrix.Translation(pos) @ Matrix.Diagonal((*s_, 1.0))
    bpy.context.view_layer.update()
    for n in cp.values(): n.hide_render = n.name.find('_glow') >= 0
    if lab.startswith('icon'): root.matrix_world = Matrix.Translation(pos + Vector((0, 0, 0.4)))   # the ring is scaled to ~0 off-shot: unit scale
    bpy.context.view_layer.update()
    ps = [n.matrix_world @ Vector(b) for n in cp.values() if n.type in ('MESH', 'CURVE') for b in n.bound_box]
    lo = Vector([min(p[i] for p in ps) for i in range(3)]); hi = Vector([max(p[i] for p in ps) for i in range(3)])
    ctr = (lo + hi) / 2; size = max((hi - lo).length, 0.15)
    az = math.radians(-70 if lab.startswith('icon') else -55); el = math.radians(8 if lab.startswith('icon') else 30)
    d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
    hide_far()
    im = shoot(os.path.join(TMP, 'p.png'), ctr + d * size * 1.7, ctr, 50, (300, 300))
    ImageDraw.Draw(im).text((6, 6), lab, fill=(0, 0, 0)); tiles.append(im)
    for n in cp.values(): n.hide_render = True
AN.apply('s32', 85.0); hide_far(); bpy.context.view_layer.update(); cam32 = sc.camera.matrix_world.translation.copy()   # the 5 rule icons, shot in place (popped, facing the camera)
for i, c in enumerate(sorted(O['rules'].children, key=lambda o: o.name)):
    ms = [o for o in c.children_recursive if o.type == 'MESH' and not o.hide_render]
    ps = [o.matrix_world @ Vector(b) for o in ms for b in o.bound_box] or [c.matrix_world.translation]
    ctr = sum(ps, Vector()) / len(ps); n = (cam32 - ctr).normalized()   # the card's own centre, seen from the s32 camera
    print('ICON', i, c.name, tuple(round(x, 2) for x in ctr), len(ms), flush=True)
    im = shoot(os.path.join(TMP, 'i.png'), ctr + n * 1.1 + Vector((0, 0, 0.1)), ctr, 50, (300, 300))
    ImageDraw.Draw(im).text((6, 6), f'rule icon {i + 1}', fill=(0, 0, 0)); tiles.append(im)
cols = 5; sheet = Image.new('RGB', (300 * cols, 300 * math.ceil(len(tiles) / cols)), (255, 255, 255))
for i, im in enumerate(tiles): sheet.paste(im, (300 * (i % cols), 300 * (i // cols)))
sheet.save(os.path.join(OUT, 'prop_sheet.jpg'), quality=88); print('PROPS done', flush=True)

# ------------------------------------------------------------------ size lineup (orthographic, 100 px = 1 m)
cam = sc.camera; cam.data.type = 'ORTHO'
def lineup(shot, t, names, x0, width):
    AN.apply(shot, t); hide_far()
    for i, (nm, dx) in enumerate(names):
        root = O[nm] if nm in O and not isinstance(O[nm], dict) else O['humans'][nm]
        root.location = (STAGE.x + x0 + dx, STAGE.y, root.location.z if root.location.z > -50 else 0.0)
        root.rotation_euler = (0, 0, math.radians(root.get('face_deg', 0.0)))
    bpy.context.view_layer.update()
    sc.render.resolution_x, sc.render.resolution_y = int(width * 100), 450
    cam.data.ortho_scale = width
    cam.location = (STAGE.x + x0 + width / 2 - 0.5, STAGE.y - 25, 1.8); cam.rotation_euler = (math.radians(90), 0, 0)
    p = os.path.join(TMP, f'l{x0}.png'); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    return Image.open(p).convert('RGB')
ia = lineup('s27', 65.8, [('bear', 1.0), ('arjun', 3.6), ('meera', 4.6), ('sam', 5.6)], 0.0, 7.0)
ib = lineup('s07', 13.2, [('fox', 1.0), ('seal', 2.6)], 20.0, 4.0)
sheet = Image.new('RGB', (ia.width + ib.width + 10, 500), (255, 255, 255)); sheet.paste(ia, (0, 0)); sheet.paste(ib, (ia.width + 10, 0))
dr = ImageDraw.Draw(sheet); dr.rectangle((20, 470, 120, 478), fill=(0, 0, 0)); dr.text((130, 466), '1 m (100 px = 1 m in both panels)', fill=(0, 0, 0))
dr.text((20, 455), 'bear, arjun, meera, sam (t=65.8)', fill=(0, 0, 0)); dr.text((ia.width + 30, 455), 'fox, seal (t=13.2)', fill=(0, 0, 0))
sheet.save(os.path.join(OUT, 'size_lineup.jpg'), quality=88); print('LINEUP done', flush=True)
