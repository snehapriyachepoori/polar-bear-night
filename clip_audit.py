"""Clipping audit: does any animal pass through anything? (no rendering)
python clip_audit.py [step_s=0.1] [t0] [t1]  ->  prints merged time ranges per (actor part, obstacle) pair

Checks, for every sampled time:
  1. sinking: an animal part's lowest point is below the surface it stands on
     (lawn z=0, hutch floor, raised platform, dig box soil) by more than TOL
  2. passing through: an animal part's mesh overlaps another solid object's mesh
     (walls, posts, rails, wire panels, roofs, boxes, bowls, the other animals ...)
Animal parts are shrunk by SHRINK around their centres so plain touching is not reported."""
import sys, os, math
ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ROOT)
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import scene as S, anim as AN, toon as T

A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
STEP = float(A[0]) if A else 0.1
T0 = float(A[1]) if len(A) > 1 else 0.0
T1 = float(A[2]) if len(A) > 2 else AN.END
TOL = 0.01          # 1 cm below a floor counts as sinking
SHRINK = 0.93

S.build()
ACTORS = ('bun', 'pip', 'fox', 'hand')
SKIP = ('lawn', 'stripe', 'hsh', 'tufts', 'clov', 'step', 'pebble', 'dust', 'rain', 'mud', 'chip', 'dirt', 'fly', 'foxhole', 'dhole', 'cloud', 'sun_disc', 'moon',
        'hawk', 'ext', 'sky', 'tornbit', 'grass', 'daisy', 'clover', 'flower', 'house', 'hwin', 'leaf', 'crown', 'trunk')


def actor_of(o):
    p = o
    while p is not None:
        if p.name in ACTORS: return p.name
        p = p.parent
    return None


meshes = [o for o in bpy.data.objects if o.type == 'MESH']
parts = [o for o in meshes if actor_of(o)]
obst = [o for o in meshes if not actor_of(o) and not o.name.startswith(SKIP) and not o.name.endswith('_ghost')]
LOCAL = {o.name: ([v.co.copy() for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]) for o in parts + obst}
# surfaces an animal may stand on: (object name, top z in world space computed per frame from its bbox)
FLOORS = ('hfloor', 'platform', 'digsoil', 'runfloor')


def world(o, shrink=1.0):
    vs, ps = LOCAL[o.name]; M = o.matrix_world
    if shrink != 1.0:
        c = sum(vs, Vector()) / max(1, len(vs)); vs = [c + (v - c) * shrink for v in vs]
    return [M @ v for v in vs], ps


def aabb(ws):
    xs = [v.x for v in ws]; ys = [v.y for v in ws]; zs = [v.z for v in ws]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def hit(a, b):
    return a[0] < b[1] and b[0] < a[1] and a[2] < b[3] and b[2] < a[3] and a[4] < b[5] and b[4] < a[5]


def visible(o):
    return not o.hide_render


hits = {}
moves = {}          # animal -> [(t, metres the solver moved it away from its keyed path)]
n = int(round((T1 - T0) / STEP)) + 1
for i in range(n):
    t = T0 + i * STEP
    AN.apply('A', t); bpy.context.view_layer.update()
    vp = [o for o in parts if visible(o)]
    for nm, keys in (('bun', getattr(AN, 'BUN', None)), ('pip', getattr(AN, 'PIP', None))):
        if keys and not T.O[nm].hide_render:
            st = AN.M.rewind_time(t, AN.REWINDS); kp = AN.track(keys, st)[0]; L = T.O[nm].location
            d = math.hypot(L.x - kp[0], L.y - kp[1])
            if d > 0.08: moves.setdefault(nm, []).append((t, d))
    vo = [o for o in obst if visible(o)]
    W = {o.name: world(o, SHRINK) for o in vp}
    WO = {o.name: world(o) for o in vo}
    BA = {k: aabb(v[0]) for k, v in W.items() if v[0]}
    BO = {k: aabb(v[0]) for k, v in WO.items() if v[0]}
    bvh = {}

    def tree(name, src):
        if name not in bvh: bvh[name] = BVHTree.FromPolygons(*src[name])
        return bvh[name]
    floors = [BO[f] for f in FLOORS if f in BO]
    for p in vp:
        if p.name not in BA: continue
        a = BA[p.name]; act = actor_of(p)
        # 1. sinking: lowest point below the highest floor under the part's centre
        cx, cy = (a[0] + a[1]) / 2, (a[2] + a[3]) / 2
        ground = 0.0
        for f in floors:
            if f[0] <= cx <= f[1] and f[2] <= cy <= f[3] and f[5] <= a[5]: ground = max(ground, f[5])
        if a[4] < ground - TOL:
            hits.setdefault((p.name, f'SINKS {ground - a[4]:.2f}m' if False else 'SINKS below floor'), []).append(t)
        # 2. passing through solid objects
        for o in vo:
            if o.name not in BO or o.name in FLOORS and False: continue
            if not hit(a, BO[o.name]): continue
            if tree(p.name, W).overlap(tree(o.name, WO)): hits.setdefault((p.name, o.name), []).append(t)
        # 3. animal through another animal
        for q in vp:
            if actor_of(q) == act or q.name not in BA or q.name < p.name: continue
            if hit(a, BA[q.name]) and tree(p.name, W).overlap(tree(q.name, W)): hits.setdefault((p.name, q.name), []).append(t)
    if i % 100 == 0: print(f'.. t={t:.1f}', flush=True)


def ranges(ts):
    out = []; s = p = ts[0]
    for t in ts[1:]:
        if t - p > STEP * 1.5: out.append((s, p)); s = t
        p = t
    out.append((s, p)); return out


print('\nCLIPS (actor part, obstacle): time ranges')
for (a, b), ts in sorted(hits.items(), key=lambda kv: kv[1][0]):
    print(f'{a:>14}  x  {b:<20} ' + ', '.join(f'{s:.1f}-{e:.1f}' for s, e in ranges(ts)))
print('TOTAL pairs', len(hits))
print('\nBIG SOLVER MOVES (> 8 cm from the keyed path: fix the keys there)')
for nm, v in moves.items():
    print(f'{nm:>5}: ' + ', '.join(f'{s:.1f}-{e:.1f}' for s, e in ranges([t for t, _ in v])) + f'   (max {max(d for _, d in v):.2f} m)')
