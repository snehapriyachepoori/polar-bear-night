"""Local dry run of anim.py WITHOUT Blender (run on the laptop before pushing to the cloud):
    python sim_test.py [step]        (inside the project folder; step = every Nth frame, default 1)
Stubs bpy / mathutils / toon, runs anim.apply() for every frame and reports:
  - Python errors (with the time of the first failing frame)
  - camera speed: max m/s (approved rabbit: 5.7 at the loop fly-back; keep < ~6, no whips) and near-stopped frames (brakes) outside the rewind pauses
  - actor root positions (so you can eyeball that nobody leaves its area)
Functions that need real meshes (posed-body settle, BVH) are skipped here; clip_audit.py checks them in the cloud."""
import sys, types, math, random, os
sys.path.insert(0, os.getcwd())
mu = types.ModuleType('mathutils')


class V(list):
    def __init__(s, v=(0, 0, 0)): super().__init__(v)
    x = property(lambda s: s[0], lambda s, v: s.__setitem__(0, v))
    y = property(lambda s: s[1], lambda s, v: s.__setitem__(1, v))
    z = property(lambda s: s[2], lambda s, v: s.__setitem__(2, v))
    def __sub__(s, o): return V([a - b for a, b in zip(s, o)])
    def __add__(s, o): return V([a + b for a, b in zip(s, o)])
    def __mul__(s, k): return V([a * k for a in s])
    __rmul__ = __mul__
    def __neg__(s): return V([-a for a in s])
    @property
    def length(s): return math.sqrt(sum(a * a for a in s))
    def normalized(s): L = s.length or 1.0; return V([a / L for a in s])
    def copy(s): return V(s)


mu.Vector = V; mu.Euler = lambda v, *a: V(v); mu.Quaternion = tuple
sys.modules['mathutils'] = mu
bpy = types.ModuleType('bpy'); sys.modules['bpy'] = bpy; sys.modules['bmesh'] = types.ModuleType('bmesh')
bpy.context = types.SimpleNamespace(view_layer=types.SimpleNamespace(update=lambda: None))
bvh = types.ModuleType('mathutils.bvhtree'); sys.modules['mathutils.bvhtree'] = bvh
R = random.Random(1)


class Ob(dict):
    def __init__(s, n):
        super().__init__(); s.name = n; s.children = []; s.parent = None
        s._loc = V(); s._rot = V(); s._sc = V((1, 1, 1)); s.hide_render = False; s.hide_viewport = False
    location = property(lambda s: s._loc, lambda s, v: setattr(s, '_loc', V(v)))
    rotation_euler = property(lambda s: s._rot, lambda s, v: setattr(s, '_rot', V(v)))
    scale = property(lambda s: s._sc, lambda s, v: setattr(s, '_sc', V(v)))
    def __missing__(s, k): return R.random()
    def get(s, k, d=None): return dict.get(s, k, d)
    children_recursive = property(lambda s: [])


class OD(dict):
    def __missing__(s, k): o = Ob(k); s[k] = o; return o


tn = types.ModuleType('toon'); tn.O = OD()
tn.ghost = lambda *a, **k: 'g'; tn.set_ghost = lambda *a, **k: None; tn.ease = lambda x: max(0.0, min(1.0, x))
CAMLOG = []
tn.look = lambda cam, loc, tgt, lens=None: CAMLOG.append((tuple(loc), tuple(tgt), lens))
sys.modules['toon'] = tn
import scene as _S  # noqa: layout constants (scene.py must not touch bpy at import time, only inside build())
import anim as A, motion as M
from timing import END
for fn in ('settle', 'separate_posed', 'ears_under'):    # need real posed meshes: checked by clip_audit.py in the cloud
    if hasattr(A, fn): setattr(A, fn, lambda *a, **k: None)
if hasattr(A, 'posed'):                     # posed-mesh vertices: one dummy point on the floor
    import numpy as np
    A.posed = lambda n: [(n, np.zeros((1, 3)))]

step = int(sys.argv[1]) if len(sys.argv) > 1 else 1
FPS = getattr(A, 'FPS', 30); N = int(END * FPS)
errors = 0
for f in range(0, N, step):
    try:
        A.apply('A', f / FPS)
    except Exception as e:
        errors += 1
        if errors <= 5: print(f'ERROR at t={f / FPS:.2f}s:', type(e).__name__, e)
print(f'{N // step} frames, {errors} errors')
if len(CAMLOG) > 1:
    pauses = []
    if hasattr(M, 'rewind_windows') and hasattr(A, 'REWINDS'):
        pauses = [(a, c) for a, b, c in M.rewind_windows(A.REWINDS)]
    sp = []
    for i in range(1, len(CAMLOG)):
        t = i * step / FPS
        d = math.dist(CAMLOG[i][0], CAMLOG[i - 1][0]) + 0.5 * math.dist(CAMLOG[i][1], CAMLOG[i - 1][1])
        sp.append((d * FPS / step, t))
    mx = max(sp)
    stops = [t for v, t in sp if v < 0.05 and not any(a <= t <= c for a, c in pauses) and 0.5 < t < END - 0.5]
    print(f'camera max speed {mx[0]:.2f} m/s at t={mx[1]:.2f}s (approved rabbit: 5.7 at the loop fly-back; keep < ~6)')
    print(f'near-stopped camera frames outside rewinds: {len(stops)}', ('first at %.2fs' % stops[0]) if stops else '')
for n in ('bun', 'pip', 'fox'):
    if n in tn.O:
        o = tn.O[n]; print(f'{n:5s} last position', tuple(round(v, 2) for v in o.location))
