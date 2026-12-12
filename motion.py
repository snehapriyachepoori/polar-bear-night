"""bru3D 'everything happens by itself' moves, measured frame by frame on the cattle / ferret / CCTV references.
Every move is a PURE FUNCTION OF TIME t (seconds): anim.apply(shot, t) calls them every frame, so any frame
renders on its own (crash-safe workers, key-frame checks, cut.py all keep working). Nothing is physics.

Measured timings (references are 60 fps):
  drop      animal/part appears ~6 m up, falls in 0.10-0.15 s (accelerating), lands with a dust ring
            that puffs out and fades in ~0.6 s; one drop per spoken word, 0.2-0.3 s apart
  fly_in    part enters from off-screen spinning, lands in ~0.33 s, fast then a gentle stop (ease-out)
  swing_up  post arrives tilted ~30 deg and rotates upright around its base in ~0.3 s
  grow      cage stretches 1 -> 3 levels in ~0.3 s from the floor (scale from the base), sparkles after
  pop       sticker-like 3D pop: scale 0 -> 112 % -> 100 % in ~0.25 s
  rewind    red X -> pause icon 0.3 s (scene frozen) -> the scene plays BACKWARDS ~3x with white streak lines
  camera    ONE continuous camera: 0 hard cuts in the cattle and ferret videos; it glides between key
            poses without ever stopping (Catmull-Rom path, cam_path)

Usage in scene.py (build once):
    import toon as T, motion as M
    cow = M.quadruped('cow1', T.toon('cowblack', (0.22, 0.22, 0.24)), T.toon('white', (0.97, 0.96, 0.92)))
    M.dust_ring('dust1', (1.0, 0.5, 0))                    # hidden until its landing time
    post = M.pivot(T.ink(T.box('post2', (0.15, 0.15, 1.6), (0, 0, 0.8), wood)), base=(0, 0, 0))
Usage in anim.py (every frame):
    st = M.rewind_time(t, REWINDS)                         # freeze + play backwards (st == t otherwise)
    M.drop(T.O['cow1'], st, 0.50, home=(1.0, 0.5, 0)); M.dust(T.O['dust1'], st, 0.50 + M.DROP_DUR)
    M.walk(T.O['cow1'], st, [(1.0, 0.5), (2.0, 1.4)], 2.0, 5.0)
    M.swing_up(T.O['post2_pivot'], st, 7.3)
    M.cam_path(T.O['cam'], t, CAM_KEYS)                    # whole-video camera, no cuts
"""
import math
from mathutils import Vector, Euler, Quaternion

try:
    import bpy
    import toon as T
except ImportError:          # lets the pure timing maths be unit-tested without Blender
    bpy = None; T = None

DROP_DUR = 0.14
FLY_DUR = 0.33
SWING_DUR = 0.30
GROW_DUR = 0.30
POP_DUR = 0.25
DUST_DUR = 0.60


# ------------------------------------------------------------------ easing (all clamp to 0..1)
def clamp01(x): return max(0.0, min(1.0, x))
def ease_in(x): x = clamp01(x); return x * x                       # falling: speeds up
def ease_out(x): x = clamp01(x); return 1 - (1 - x) ** 3            # fly-in: fast then gentle stop
def smooth(x): x = clamp01(x); return x * x * (3 - 2 * x)


def back_out(x, s=1.70158):
    """overshoot then settle (pop, grow): peaks ~110 % around x = 0.6"""
    x = clamp01(x) - 1; return 1 + x * x * ((s + 1) * x + s)


def squash(t, t_land, dur=0.16, amount=0.16):
    """landing squash: returns (xy_scale, z_scale). 0 before landing, wobbles back to 1 over dur."""
    u = (t - t_land) / dur
    if u < 0 or u > 1: return 1.0, 1.0
    k = amount * math.sin(u * math.pi) * (1 - u * 0.5)
    return 1 + k * 0.6, 1 - k


# ------------------------------------------------------------------ visibility helper
def _vis(o, on):
    o.hide_render = not on
    for c in getattr(o, 'children_recursive', o.children):
        c.hide_render = not on


# ------------------------------------------------------------------ the moves
def drop(o, t, t0, home, h=6.0, dur=DROP_DUR, until=None):
    """Falls from h metres above home, starting at t0, lands at t0+dur with a squash. Hidden before t0
    (and after `until`, for a failed attempt removed by a rewind). Returns landing time."""
    on = t >= t0 and (until is None or t < until); _vis(o, on)
    if not on: return t0 + dur
    k = ease_in((t - t0) / dur)
    o.location = (home[0], home[1], home[2] + h * (1 - k))
    sxy, sz = squash(t, t0 + dur)
    base = o.get('base_scale', (1.0, 1.0, 1.0))
    o.scale = (base[0] * sxy, base[1] * sxy, base[2] * sz)
    return t0 + dur


def fly_in(o, t, t0, home, home_rot=(0, 0, 0), frm=(-4.0, 0.0, 4.0), spin=(0, 0, 540), dur=FLY_DUR, until=None):
    """Enters from home+frm (metres), spinning by spin (degrees, xyz) less and less, lands on home with
    ease-out. Put frm off-screen (top-left in the references)."""
    on = t >= t0 and (until is None or t < until); _vis(o, on)
    if not on: return t0 + dur
    k = ease_out((t - t0) / dur); r = 1 - k
    o.location = tuple(h + f * r for h, f in zip(home, frm))
    o.rotation_euler = Euler(tuple(hr + math.radians(s) * r for hr, s in zip(home_rot, spin)))
    return t0 + dur


def swing_up(pv, t, t0, tilt=(0, -32, 0), dur=SWING_DUR, home_rot=(0, 0, 0), arrive=0.12, until=None):
    """For a part on a pivot empty at its BASE (see pivot()): appears tilted by `tilt` degrees, slides the
    last bit in (arrive s) and rotates upright with a tiny overshoot."""
    on = t >= t0 and (until is None or t < until); _vis(pv, on)
    if not on: return t0 + dur
    k = back_out((t - t0) / dur, 1.2)
    pv.rotation_euler = Euler(tuple(h + math.radians(a) * (1 - k) for h, a in zip(home_rot, tilt)))
    return t0 + dur


def grow(pv, t, t0, axis='z', dur=GROW_DUR, frm=0.0, until=None):
    """Scale from the BASE (pivot empty) along axis 'x', 'y', 'z' or 'xyz', with overshoot.
    frm = starting size (e.g. 0.33 to stretch a 1-level cage into 3 levels)."""
    on = t >= t0 - 1e-6 or frm > 0
    on = on and (until is None or t < until); _vis(pv, on)
    if not on: return t0 + dur
    k = frm + (1 - frm) * (back_out((t - t0) / dur, 1.3) if t >= t0 else 0.0)
    s = [1.0, 1.0, 1.0]
    for a in axis: s['xyz'.index(a)] = max(k, 0.001)
    pv.scale = s
    return t0 + dur


def pop(o, t, t0, dur=POP_DUR, until=None):
    """3D pop-in around the object's origin: 0 -> 112 % -> 100 %."""
    on = t >= t0 and (until is None or t < until); _vis(o, on)
    if not on: return t0 + dur
    k = max(back_out((t - t0) / dur), 0.001)
    base = o.get('base_scale', (1.0, 1.0, 1.0))
    o.scale = tuple(b * k for b in base)
    return t0 + dur


def show_between(o, t, a, b=None):
    """Plain cut-in / cut-out (parts that just stay)."""
    _vis(o, t >= a and (b is None or t < b))


# ------------------------------------------------------------------ rewind ("that won't work" -> back up)
def rewind_windows(rewinds):
    """rewinds = [(t_pause, hold, back_to, speed)] in REAL seconds.
    Returns [(pause_start, rewind_start, rewind_end)] for stickers: cross before pause_start,
    {"kind":"pause"} on [pause_start, rewind_start], {"kind":"rewind"} on [rewind_start, rewind_end]."""
    return [(tp, tp + h, tp + h + (tp - back) / sp) for tp, h, back, sp in sorted(rewinds)]


def rewind_time(t, rewinds):
    """The time every STATE function uses (camera keeps real t). Freezes at t_pause for `hold` s, then
    plays backwards at `speed` until back_to, then jumps back to real time.
    - Parts of the failed attempt: pass until=rewind_end, so they vanish when the rewind is over.
    - Actors (animals) keyed in real time: give them a key at rewind_end equal to their pose at back_to,
      so nothing jumps when real time resumes."""
    for (tp, h, back, sp), (p0, r0, r1) in zip(sorted(rewinds), rewind_windows(rewinds)):
        if p0 <= t < r0: return tp
        if r0 <= t < r1: return tp - (t - r0) * sp
    return t


def in_rewind(t, rewinds):
    return any(r0 <= t < r1 for _, r0, r1 in rewind_windows(rewinds))


# ------------------------------------------------------------------ continuous camera
def _cr(p0, p1, p2, p3, u):
    """centripetal-ish Catmull-Rom: passes through every key, no stops at keys"""
    u2, u3 = u * u, u * u * u
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u3)


def path_value(t, keys, idx):
    """keys = [(time, loc(xyz), target(xyz), lens)]; idx 1 = loc, 2 = target, 3 = lens"""
    if t <= keys[0][0]: return keys[0][idx]
    if t >= keys[-1][0]: return keys[-1][idx]
    for i in range(len(keys) - 1):
        if keys[i][0] <= t <= keys[i + 1][0]: break
    u = (t - keys[i][0]) / (keys[i + 1][0] - keys[i][0])
    g = lambda j: keys[max(0, min(len(keys) - 1, j))][idx]
    if idx == 3: return _cr(g(i - 1), g(i), g(i + 1), g(i + 2), u)
    return tuple(_cr(Vector(g(i - 1)), Vector(g(i)), Vector(g(i + 1)), Vector(g(i + 2)), u))


def cam_path(cam, t, keys):
    """Camera path inside ONE shot (screenplay-guide.md: one shot per sentence, hard cuts, style.json "xf": 0).
    Old single-take note: Put a key every 2-4 s on the word that motivates the move
    (close on the problem, wide when the fix lands, top-down for layouts). The spline never stops at a
    key, so there are no 'brakes'. Keep neighbouring keys < ~6 m apart or the glide feels like a whip.
    Use SHOTS = [('A', 0, END)] in anim.py so render/post do no dissolves."""
    T.look(cam, path_value(t, keys, 1), path_value(t, keys, 2), path_value(t, keys, 3))


# ------------------------------------------------------------------ build helpers (scene.py)
def pivot(o, base):
    """Parent o to an empty at `base` (world xyz) so swing_up / grow turn and scale around that point.
    Returns the empty (named <o.name>_pivot, also in T.O)."""
    e = bpy.data.objects.new(o.name + '_pivot', None); bpy.context.scene.collection.objects.link(e)
    e.location = base; T.O[e.name] = e
    o.parent = e; o.location = tuple(a - b for a, b in zip(o.location, base))
    return e


def group(name, objs, loc=(0, 0, 0)):
    """Empty that moves several parts as one (a whole cow, a gate with its hinges)."""
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.location = loc
    T.O[name] = e
    for o in objs: o.parent = e
    return e


def dust_ring(name, loc, r=0.45, n=9, col=(0.90, 0.85, 0.72)):
    """Cartoon landing puffs: n flattened spheres in a ring, ink-outlined. Animate with dust()."""
    m = T.toon(name + '_m', col, shade=0.85)
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.location = loc
    T.O[name] = e
    for i in range(n):
        a = 2 * math.pi * i / n
        s = T.sphere(f'{name}_{i}', 0.12 + 0.05 * (i % 3) / 2, (math.cos(a) * r, math.sin(a) * r, 0.08), m,
                     parent=e, scale=(1.2, 1.2, 0.7))
        T.ink(s, 0.006); s.visible_shadow = False
    e.hide_render = True
    return e


def dust(e, t, t_land, dur=DUST_DUR):
    """puffs push outwards and shrink away (no transparency needed)"""
    u = (t - t_land) / dur
    on = 0 <= u <= 1; _vis(e, on)
    if not on: return
    e.scale = (0.6 + 0.8 * ease_out(u),) * 2 + (1.0,)
    k = 1 - ease_in(max(0.0, (u - 0.35) / 0.65))
    for c in e.children: c.scale = (1.2 * k + 0.001, 1.2 * k + 0.001, 0.7 * k + 0.001)


def quadruped(name, body_m, accent_m=None, size=1.0, loc=(0, 0, 0), proportions='cow'):
    """Simple toy animal from primitives with leg pivots, so walk()/graze() can move it.
    proportions: 'cow' (deep body, short neck), 'ferret' (long low body), 'dog', 'rabbit'.
    Returns the root empty (feet at z=0, facing +X). Legs are T.O[f'{name}_leg{i}'] pivots at the hips."""
    P = {'cow': (1.6, 0.6, 0.62, 0.75, 0.32), 'ferret': (1.5, 0.28, 0.26, 0.16, 0.18),
         'dog': (1.0, 0.36, 0.42, 0.45, 0.26), 'rabbit': (0.7, 0.4, 0.42, 0.14, 0.22)}[proportions]
    L, Wd, Hb, leg, head = (v * size for v in P)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    root.location = loc; T.O[name] = root
    body = T.ink(T.sphere(name + '_body', 0.5, (0, 0, leg + Hb * 0.5), body_m, parent=root, scale=(L, Wd, Hb)), 0.012 * size)
    hp = bpy.data.objects.new(name + '_head', None); bpy.context.scene.collection.objects.link(hp)
    hp.parent = root; hp.location = (L * 0.48, 0, leg + Hb * 0.75); T.O[name + '_head'] = hp
    T.ink(T.sphere(name + '_skull', head * 0.5, (head * 0.35, 0, 0), accent_m or body_m, parent=hp, scale=(1.4, 0.95, 0.95)), 0.008 * size)
    for s in (-1, 1):
        T.ink(T.sphere(f'{name}_ear{s}', head * 0.16, (head * 0.15, s * head * 0.42, head * 0.32), body_m, parent=hp, scale=(0.6, 1.4, 0.5)), 0.005 * size)
    for i, (fx, sy) in enumerate([(0.32, -1), (0.32, 1), (-0.32, -1), (-0.32, 1)]):
        pv = bpy.data.objects.new(f'{name}_leg{i}', None); bpy.context.scene.collection.objects.link(pv)
        pv.parent = root; pv.location = (L * fx, sy * Wd * 0.28, leg); T.O[pv.name] = pv
        T.ink(T.cyl(f'{name}_shin{i}', 0.07 * size if proportions == 'cow' else 0.045 * size, leg,
                    (0, 0, -leg / 2), body_m, parent=pv, seg=12), 0.006 * size)
    tp = bpy.data.objects.new(name + '_tail', None); bpy.context.scene.collection.objects.link(tp)
    tp.parent = root; tp.location = (-L * 0.5, 0, leg + Hb * 0.8); T.O[tp.name] = tp
    T.ink(T.cyl(name + '_tailm', 0.025 * size, L * 0.35, (0, 0, -L * 0.17), body_m, parent=tp, seg=8,
                rot=(0, math.radians(25), 0)), 0.004 * size)
    root['stride'] = leg * 0.9
    return root


def legs(name, phase, amp=28):
    """walk cycle: diagonal legs swing together. phase in cycles (1.0 = one full step pair)."""
    for i, off in enumerate((0, 0.5, 0.5, 0)):
        o = T.O.get(f'{name}_leg{i}')
        if o: o.rotation_euler = (0, math.radians(amp) * math.sin(2 * math.pi * (phase + off)), 0)


def walk(root, t, pts, t0, t1, bob=0.03, steps_per_m=1.6, until=None):
    """Walk along a 2D polyline pts [(x, y), ...] between t0 and t1 at constant speed, facing the way it
    goes, legs cycling, a small body bob. Before t0 it stands at pts[0]; after t1 at pts[-1] (legs still)."""
    name = root.name
    seg = [(Vector(a), Vector(b)) for a, b in zip(pts, pts[1:])]
    tot = sum((b - a).length for a, b in seg) or 1e-6
    k = clamp01((t - t0) / max(1e-6, t1 - t0)); d = k * tot
    for a, b in seg:
        l = (b - a).length
        if d <= l or (a, b) == seg[-1]:
            p = a + (b - a) * (min(d, l) / max(l, 1e-6)); heading = math.atan2((b - a).y, (b - a).x); break
        d -= l
    moving = t0 < t < t1
    z = root.location.z
    root.location = (p.x, p.y, z)
    root.rotation_euler = (0, 0, heading)
    ph = k * tot * steps_per_m if moving else 0.0
    legs(name, ph, 28 if moving else 0)
    body = T.O.get(name + '_body')
    if body:
        if 'z0' not in body: body['z0'] = body.location.z
        body.location.z = body['z0'] + (abs(math.sin(2 * math.pi * ph)) * bob if moving else 0)


def graze(root, t, t0, t1, dip=35):
    """head goes down to eat between t0 and t1 (eased 0.3 s), small chewing nod while down"""
    hp = T.O.get(root.name + '_head')
    if not hp: return
    k = min(smooth((t - t0) / 0.3), smooth((t1 - t) / 0.3)) if t0 <= t <= t1 else 0.0
    nod = 4 * math.sin(t * 9) * k
    hp.rotation_euler = (0, math.radians(dip * k + nod), 0)


def idle(root, t, seed=0.0):
    """alive while standing: tail swish + slow head look. Call every frame for animals not walking."""
    tp = T.O.get(root.name + '_tail'); hp = T.O.get(root.name + '_head')
    if tp: tp.rotation_euler = (math.radians(14) * math.sin(t * 3.1 + seed), 0, 0)
    if hp: hp.rotation_euler.z = math.radians(10) * math.sin(t * 0.8 + seed * 2)


# ------------------------------------------------------------------ signboard names in the world
def sign3d(name, text, loc, rot=(90, 0, 0), size=0.35, col=(0.55, 0.85, 0.45), extrude=0.01):
    """The part name painted in perspective on/near the part ("the shade structure" on the roof),
    like the references. rot in degrees: (90,0,0) stands up facing -Y; (0,0,0) lies flat on the ground.
    Pop it in on "That's the ___" with M.pop(T.O[name], t, t0). Toon fill + ink outline."""
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = text; cu.size = size; cu.extrude = extrude
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    try:
        import os
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'Poppins-Bold.ttf')
        if not os.path.exists(f): f = os.path.join(os.getcwd(), 'assets', 'Poppins-Bold.ttf')
        if os.path.exists(f): cu.font = bpy.data.fonts.load(f)
    except Exception:
        pass
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = Euler(tuple(math.radians(a) for a in rot))
    cu.materials.append(T.toon(name + '_m', col, shade=0.9)); T.O[name] = o
    o.visible_shadow = False; o.hide_render = True
    return o
