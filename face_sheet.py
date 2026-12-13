"""python face_sheet.py -- OUT.jpg [t]   bear head check sheet: front / 3/4 / side of the bear's face (cloud only).
Renders with the show's own look (toon + ink) at the given time (default 88.0 s: the bear standing, Idle)."""
import sys, os, math, tempfile
ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ROOT)
A_ = sys.argv[sys.argv.index('--') + 1:]
out = A_[0]; t = float(A_[1]) if len(A_) > 1 else 88.0
import bpy, scene as S, anim as AN, toon as T
from mathutils import Vector
from PIL import Image, ImageDraw
sc = S.build(); O = T.O
shot = AN.shot_of(t)[0]
AN.apply(shot, t); bpy.context.view_layer.update()
F = O['F_bear']; nose = F['parts']['nose'].matrix_world.translation.copy(); fc = F['root'].matrix_world.translation.copy()
sn = Vector(AN.bear_snout()); f = Vector((sn.x, sn.y, 0)).normalized(); sd = Vector((-f.y, f.x, 0))
tgt = fc.lerp(nose, 0.45)
sc.render.resolution_x = sc.render.resolution_y = 600; sc.render.resolution_percentage = 100
sc.eevee.taa_render_samples = 16
for o in bpy.data.objects:                              # the sky stages (x = 600, the fur block costs GBs) + loose particles off
    if o.matrix_world.translation.x > 450 or o.name.startswith(('snowfall', 'breath', 'sniff')): o.hide_render = True
ims = []
tmp = tempfile.mkdtemp()
for name, a in (('front', 0), ('3/4', 40), ('side', 90)):
    r = math.radians(a); d = f * math.cos(r) + sd * math.sin(r)
    loc = tgt + d * 1.7 + Vector((0, 0, 0.12))
    T.look(sc.camera, tuple(loc), tuple(tgt), 50)
    p = os.path.join(tmp, f'{a}.png'); sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    im = Image.open(p).convert('RGB'); ImageDraw.Draw(im).text((12, 10), f'{name}  t={t}', fill=(20, 20, 30)); ims.append(im)
sheet = Image.new('RGB', (1800, 600), (255, 255, 255))
for i, im in enumerate(ims): sheet.paste(im, (600 * i, 0))
sheet.save(out, quality=90); print('SHEET', out)
