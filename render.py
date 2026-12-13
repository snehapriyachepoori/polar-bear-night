"""python render.py -- OUTDIR start end step [scale] [times]      (bpy package; or blender -b --python render.py -- ...)
Renders every (frame, shot) image the dissolve plan needs -> OUTDIR/{f:04d}_{shot}.png
- step must be 1 for the final render (every frame at 60 fps; never render every 2nd frame and double it).
- Skips images already on disk, so a crashed worker can simply be started again.
- If cut.py exists (a shortened version of a finished video), frames are on the NEW timeline and each shot
  is rendered at its ORIGINAL time (anim.py never changes). times = comma list of NEW-timeline seconds."""
import sys, os, time
ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ROOT)
A = sys.argv[sys.argv.index('--') + 1:]
import bpy, scene as S, anim as AN
try:
    import cut as C
    if not C.CUTS: C = None
except ImportError:
    C = None
FPS = C.FPS if C else AN.FPS
out = os.path.abspath(A[0]); a, b, st = int(A[1]), int(A[2]), int(A[3])
scale = float(A[4]) if len(A) > 4 else 1.0
os.makedirs(out, exist_ok=True)
sc = S.build()
sc.render.resolution_percentage = int(100 * scale); sc.eevee.taa_render_samples = 16
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
# The sky stages (x = 600) are beyond the camera's clip_end from the ice and vice versa. Leave out of each render
# what the camera cannot see: on the ice no sky stage; on a stage the ice world and the other stages (60 m apart).
# Freestyle keeps all rendered geometry in memory: with everything in, one frame needed more than 15 GB of RAM.
from mathutils import Vector
KINDS = ('MESH', 'CURVE', 'FONT', 'LIGHT', 'CURVES', 'POINTCLOUD', 'VOLUME')
ALL = [o for o in bpy.data.objects if o.type in KINDS]
HIDE0 = {o.name: o.hide_render for o in ALL}


def _box(o):
    ps = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector([min(p[i] for p in ps) for i in range(3)]), Vector([max(p[i] for p in ps) for i in range(3)])


FARBOX = {o.name: _box(o) for o in ALL if o.matrix_world.translation.x > 450}   # sky-stage objects are static


def _dist(lo, hi, c):                                   # camera -> nearest point of a box
    return (Vector([min(max(c[i], lo[i]), hi[i]) for i in range(3)]) - c).length


def apply(shot, t):
    for o in ALL: o.hide_render = HIDE0[o.name]          # anim.apply sets per-frame visibility from the built state
    AN.apply(shot, t)
    bpy.context.view_layer.update()                     # camera matrix_world must be current before the test
    c = sc.camera.matrix_world.translation.copy()
    for o in ALL:
        if o.name in FARBOX:
            if c.x < 450 or _dist(*FARBOX[o.name], c) > 40: o.hide_render = True
        elif c.x > 450 and o.matrix_world.translation.x < 450 and o.type != 'LIGHT':
            o.hide_render = True                        # camera on a sky stage: the ice world is 600 m away


frames = range(a, b, st)
if len(A) > 5: frames = [int(round(float(x) * FPS)) for x in A[5].split(',')]


def plan(f):
    if C: return C.plan(f)                              # [(shot, weight, original_time)]
    t, pl = AN.plan(f); return t, [(s, w, t) for s, w in pl]


t0 = time.time(); n = 0
for f in frames:
    t, pl = plan(f)
    for shot, wgt, t_shot in pl:
        p = os.path.join(out, f'{f:04d}_{shot}.png')
        if os.path.exists(p): continue
        apply(shot, t_shot)
        sc.render.filepath = p + '.tmp.png'
        bpy.ops.render.render(write_still=True); os.replace(p + '.tmp.png', p); n += 1   # never leave a half-written frame
        print(f'RENDERED {f} {shot} {time.time()-t0:.1f}s', flush=True)
print('DONE', n, round(time.time() - t0, 1))
