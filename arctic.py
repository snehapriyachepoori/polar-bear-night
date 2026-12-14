"""arctic.py - the new tools for "Could You Survive One Night Next to a Polar Bear?" (Blender 5.3, EEVEE).
Everything that animates is a PURE FUNCTION OF TIME t (seconds), like motion.py / nature.py, so any frame renders alone.

  NATURAL MOVEMENT   travel()        move a root along a path at the CLIP's stride speed, with heavy start/stop ramps,
                                     smooth turning (no foot sliding, no snapping)
                     breath()        chest swell + breath-cloud puffs (alive even when still)
                     look_at_bone()  head turns toward what the character notices
                     find_bone()     bone by a list of candidate names (rigs name bones differently)
  CARTOON FACE       face_rig()      eyes, pupils, lids, brows, 6 mouths, blush, pale, sweat on a human head bone
                     face()          expression keys [(t, 'happy'), ...] with 0.12 s blends + automatic blinks
  WORLD              sea_ice()       big flat sea-ice set: snow ground (with the cut-away corridor), ridges, leads,
                                     breathing holes, ice slab + open water box for the side cut-away
                     sky_time()      sky colour + sun angle keys (day -> dusk -> night -> dawn)
                     aurora()        3 waving green ribbons
  EFFECTS            snow_pile()     snow cap on the bear's back growing in steps (the 1h/2h/3h hook)
                     snow_burst()    snow spray (lunge, skid, paw hits)
                     puffs()         rising soft puffs: steam, smell clouds, breath, smoke
                     xray()          see-through glowing copy of the body, yellow -> red heat
                     frost()         frost crystals growing on a bone (the bare hand)
                     footprints()    paw prints along a path, appearing as the walker passes
                     flare()         flare: red light + spark head + smoke trail on a throw arc, burst on landing
                     wobble()        tent flapping in the wind
  PROPS              tent(), stove(), food_box(), snow_house(), air_arrow(), icon props
"""
import math, random

try:
    import bpy, bmesh
    from mathutils import Vector, Euler, Matrix, Quaternion
except ImportError:                       # maths below can be tested without Blender
    bpy = bmesh = None
    Vector = Euler = Matrix = None
try:
    import toon as T
except Exception:
    T = None

O = T.O if T is not None and hasattr(T, 'O') else {}


# ================================================================== small maths (no bpy)
def clamp01(x): return max(0.0, min(1.0, x))
def smooth(x): x = clamp01(x); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * k
def lerp3(a, b, k): return tuple(lerp(a[i], b[i], k) for i in range(3))


def keys_value(t, keys):
    """[(t, value), ...] smooth between keys; holds outside. value may be a number or a tuple."""
    if t <= keys[0][0]: return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            k = smooth((t - t0) / max(1e-6, t1 - t0))
            return tuple(lerp(a, b, k) for a, b in zip(v0, v1)) if isinstance(v0, (tuple, list)) else lerp(v0, v1, k)
    return keys[-1][1]


def _seglens(pts):
    return [math.dist(a, b) for a, b in zip(pts, pts[1:])]


def path_point(pts, s):
    """point and heading (radians) at distance s along a 2D/3D polyline"""
    L = _seglens(pts)
    if s <= 0 or not L: a, b = pts[0], pts[1] if len(pts) > 1 else pts[0]; s = 0; i = 0
    for i, l in enumerate(L):
        if s <= l or i == len(L) - 1:
            u = clamp01(s / max(1e-9, l)); a, b = pts[i], pts[i + 1]
            p = tuple(lerp(a[j], b[j], u) for j in range(len(a)))
            return p, math.atan2(b[1] - a[1], b[0] - a[0])
        s -= l
    return pts[-1], 0.0


def travel_s(t, t0, length, speed, accel=0.6, decel=0.6):
    """Distance covered at time t when starting at t0, going `length` metres at top `speed` m/s,
    reaching it after `accel` s and stopping over `decel` s (constant acceleration, so no jerky start).
    Returns (s, moving_speed, t_end)."""
    a1 = max(1e-6, accel); d1 = max(1e-6, decel)
    s_acc = 0.5 * speed * a1; s_dec = 0.5 * speed * d1
    if s_acc + s_dec > length:                        # short move: never reaches top speed
        k = math.sqrt(length / (s_acc + s_dec)); a1 *= k; d1 *= k; speed *= k
        s_acc = 0.5 * speed * a1; s_dec = 0.5 * speed * d1
    cruise = (length - s_acc - s_dec) / max(1e-6, speed)
    t_end = t0 + a1 + cruise + d1
    u = t - t0
    if u <= 0: return 0.0, 0.0, t_end
    if u < a1: v = speed * u / a1; return 0.5 * v * u, v, t_end
    u -= a1
    if u < cruise: return s_acc + speed * u, speed, t_end
    u -= cruise
    if u < d1: v = speed * (1 - u / d1); return s_acc + speed * cruise + (speed + v) / 2 * u, v, t_end
    return length, 0.0, t_end


def turn_heading(prev, new, k):
    d = (new - prev + math.pi) % math.tau - math.pi
    return prev + d * k


def blinks(t, seed=0, every=(2.4, 4.2), dur=0.14):
    """0..1 lid closing at time t: a blink every 2.4-4.2 s (seeded, so the same every render)"""
    R = random.Random(seed); s = R.uniform(0.3, 1.5)
    while s < t + 1:
        if s <= t <= s + dur: return math.sin(math.pi * (t - s) / dur)
        s += R.uniform(*every)
    return 0.0


# ------------------------------------------------------------------ expressions (cartoon face)
# eye: open 0..1.2 · pupil: size 0.5..1.6 · look: (x, y) pupils offset · brow: (height, tilt deg; + = worried/sad
# inner up, - = angry V) · mouth: shape · blush/pale 0..1 · sweat 0..1
EXPR = {
    'neutral': dict(eye=1.0, pupil=1.0, look=(0, 0), brow=(0.0, 0), mouth='smile_small', blush=0.3, pale=0, sweat=0),
    'happy':   dict(eye=0.55, pupil=1.1, look=(0, 0.1), brow=(0.15, 0), mouth='D', blush=0.9, pale=0, sweat=0),
    'joy_closed': dict(eye=0.05, pupil=1.0, look=(0, 0), brow=(0.2, 0), mouth='D', blush=1.0, pale=0, sweat=0),
    'wonder':  dict(eye=1.2, pupil=1.4, look=(0, 0.5), brow=(0.35, 8), mouth='o', blush=0.6, pale=0, sweat=0),
    'grin':    dict(eye=0.8, pupil=1.0, look=(0.3, 0), brow=(0.1, -5), mouth='grin', blush=0.6, pale=0, sweat=0),
    'scared':  dict(eye=1.2, pupil=0.5, look=(0, 0), brow=(0.4, 22), mouth='wobble', blush=0, pale=0.8, sweat=1),
    'uhoh':    dict(eye=1.15, pupil=0.55, look=(0, 0.4), brow=(0.35, 18), mouth='o_small', blush=0, pale=0.5, sweat=0.6),
    'panic':   dict(eye=1.25, pupil=0.45, look=(0, 0), brow=(0.45, 25), mouth='scream', blush=0, pale=0.9, sweat=1),
    'brave':   dict(eye=0.9, pupil=1.0, look=(0, 0), brow=(-0.1, -18), mouth='shout', blush=0.4, pale=0, sweat=0.3),
    'focus':   dict(eye=0.7, pupil=1.0, look=(0, -0.3), brow=(-0.05, -10), mouth='flat', blush=0.2, pale=0, sweat=0),
    'proud':   dict(eye=0.6, pupil=1.0, look=(0, 0), brow=(0.1, 0), mouth='smile', blush=0.8, pale=0, sweat=0),
    'cold':    dict(eye=0.35, pupil=1.0, look=(0, 0), brow=(0.2, 15), mouth='chatter', blush=0, pale=0.6, sweat=0),
    'relief':  dict(eye=0.3, pupil=1.0, look=(0, 0), brow=(0.25, 10), mouth='smile', blush=0.7, pale=0, sweat=0.2),
    'sleepy':  dict(eye=0.25, pupil=1.0, look=(0, -0.2), brow=(0.0, 5), mouth='yawn', blush=0.3, pale=0, sweat=0),
    'cheeky':  dict(eye=0.75, pupil=1.0, look=(0, 0), brow=(0.25, -12), mouth='smirk', blush=0.6, pale=0, sweat=0),
    'impressed': dict(eye=1.15, pupil=1.3, look=(0, 0.2), brow=(0.3, 5), mouth='o', blush=0.5, pale=0, sweat=0),
}
MOUTHS = ('smile_small', 'smile', 'D', 'grin', 'o', 'o_small', 'wobble', 'scream', 'shout', 'flat', 'chatter', 'yawn', 'smirk')


def expr_at(t, keys, blend=0.12):
    """Blend the numeric parts of the expressions; the mouth switches at the key (cartoon mouths pop)."""
    if not keys: return dict(EXPR['neutral'])
    cur = keys[0]; nxt = None
    for i, k in enumerate(keys):
        if k[0] <= t: cur = k; nxt = keys[i + 1] if i + 1 < len(keys) else None
    a = EXPR[cur[1]]
    prev = None
    for k in keys:
        if k[0] < cur[0]: prev = k
    if prev and t - cur[0] < blend:
        p = EXPR[prev[1]]; u = smooth((t - cur[0]) / blend)
        out = {}
        for kk, v in a.items():
            pv = p[kk]
            if isinstance(v, str): out[kk] = v
            elif isinstance(v, tuple): out[kk] = tuple(lerp(x, y, u) for x, y in zip(pv, v))
            else: out[kk] = lerp(pv, v, u)
        return out
    return dict(a)


# ================================================================== bpy helpers
def _link(o):
    bpy.context.scene.collection.objects.link(o); O[o.name] = o; return o


def empty(name, loc=(0, 0, 0), parent=None):
    e = _link(bpy.data.objects.new(name, None)); e.location = loc
    if parent: e.parent = parent
    return e


def mesh(name, bm, m, parent=None, loc=(0, 0, 0), smooth_shade=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth_shade:
        for p in me.polygons: p.use_smooth = True
    o = _link(bpy.data.objects.new(name, me))
    for mm in (m if isinstance(m, (list, tuple)) else [m]):
        if mm: me.materials.append(mm)
    o.location = loc
    if parent: o.parent = parent
    return o


def sphere(name, r, loc, m, parent=None, scale=(1, 1, 1), seg=16):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(6, seg // 2), radius=r)
    o = mesh(name, bm, m, parent, loc); o.scale = scale; return o


def torus(name, R, r, loc, m, parent=None, rot=(0, 0, 0), seg=32, seg2=10):
    """ring in the object's XY plane (bmesh: no bpy.ops, whose undo push copied the whole file, ~1.4 GB each)"""
    bm = bmesh.new(); rows = []
    for i in range(seg):
        a = math.tau * i / seg; rows.append([bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a),
                                                            r * math.sin(b))) for b in [math.tau * j / seg2 for j in range(seg2)]])
    for i in range(seg):
        for j in range(seg2):
            bm.faces.new((rows[i][j], rows[(i + 1) % seg][j], rows[(i + 1) % seg][(j + 1) % seg2], rows[i][(j + 1) % seg2]))
    o = mesh(name, bm, m, parent, loc); o.rotation_euler = rot; return o


def box(name, size, loc, m, parent=None, rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    o = mesh(name, bm, m, parent, loc, False); o.rotation_euler = rot; return o


def cyl(name, r, depth, loc, m, parent=None, rot=(0, 0, 0), seg=24, r2=None):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    o = mesh(name, bm, m, parent, loc); o.rotation_euler = rot; return o


def emit_mat(name, col, strength=1.0, alpha=1.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*T.lin(col), 1); em.inputs[1].default_value = strength
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    if alpha < 1.0:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
        mx.inputs[0].default_value = alpha; L(tr.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0])
        for a, v in (('blend_method', 'BLEND'), ('surface_render_method', 'BLENDED')):
            try: setattr(m, a, v)
            except Exception: pass
    else:
        L(em.outputs[0], out.inputs[0])
    return m


def set_emit(m, col=None, strength=None):
    for n in m.node_tree.nodes:
        if n.type == 'EMISSION':
            if col is not None: n.inputs[0].default_value = (*T.lin(col), 1)
            if strength is not None: n.inputs[1].default_value = strength


def show(o, on):
    for x in [o] + list(getattr(o, 'children_recursive', [])):
        x.hide_render = not on; x.hide_viewport = not on


def find_bone(root, names):
    """First pose bone whose name matches one of `names` (exact, then case-insensitive substring)."""
    arm = bpy.data.objects.get(root.get('arm', '')) if root.get('arm') else None
    if not arm: return None, None
    names = [names] if isinstance(names, str) else names
    for n in names:
        if n in arm.pose.bones: return arm, arm.pose.bones[n]
    low = {b.name.lower(): b for b in arm.pose.bones}
    for n in names:
        for k, b in low.items():
            if n.lower() in k: return arm, b
    return arm, None


def bone_world(root, names):
    arm, pb = find_bone(root, names)
    if not pb: return root.matrix_world.translation.copy()
    return arm.matrix_world @ pb.head


def aim_head(root, names, F, target, k=1.0, fwd_local=None, fwd_bone=None):
    """Turn a head bone (world space, about its own joint) so the face frame F looks at `target` and stands upright
    (face up = world up). k blends 0..1. For a lying / curled animal this lifts and turns the head toward the camera."""
    if k <= 0: return
    arm, pb = find_bone(root, names)
    if not pb: return
    bpy.context.view_layer.update()
    fm = F['root'].matrix_world; fw = fm.col[0].xyz.normalized(); up = fm.col[2].xyz.normalized()
    if fwd_local is not None:                            # aim the real snout (bone-local vector), not the face frame
        fb = find_bone(root, fwd_bone)[1] if fwd_bone else pb       # the bone the vector is measured in (the head)
        fw = ((arm.matrix_world @ fb.matrix).to_3x3() @ Vector(fwd_local)).normalized()
        up = (up - fw * up.dot(fw)).normalized()
    d = (Vector(target) - fm.translation).normalized(); z = Vector((0, 0, 1))
    z = (z - d * z.dot(d)).normalized(); y = z.cross(d)
    Tm = Matrix((d, y, z)).transposed(); Cm = Matrix((fw, up.cross(fw), up)).transposed()
    q = (Tm @ Cm.transposed()).to_quaternion(); q = Quaternion().slerp(q, min(1.0, k))
    A3 = arm.matrix_world.to_3x3().normalized(); Ra = (A3.inverted() @ q.to_matrix() @ A3).to_4x4()
    M = pb.matrix.copy(); h = M.translation.copy()
    pb.matrix = Matrix.Translation(h) @ Ra @ Matrix.Translation(-h) @ M
    bpy.context.view_layer.update()


def bone_rot(root, names, rot_deg):
    """Add a rotation (degrees, bone-local XYZ) on top of the clip pose for this frame (call after N.play)."""
    arm, pb = find_bone(root, names)
    if not pb or not any(rot_deg): return
    q = Euler(tuple(math.radians(x) for x in rot_deg)).to_quaternion()
    if pb.rotation_mode == 'QUATERNION': pb.rotation_quaternion = pb.rotation_quaternion @ q
    else: pb.rotation_euler = (pb.rotation_euler.to_quaternion() @ q).to_euler(pb.rotation_mode)


def bone_scale(root, names, s):
    """absolute scale (set every frame; never multiplied, so nothing builds up from frame to frame)"""
    arm, pb = find_bone(root, names)
    if pb: pb.scale = s


def reset_pose(root):
    """Every bone back to rest before a frame is posed (bones a clip does not key would otherwise keep last
    frame's extra rotation)."""
    arm = bpy.data.objects.get(root.get('arm', '')) if root.get('arm') else None
    if not arm: return
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
        pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0)


def pose_clips(root, items, fps=30):
    """Pose a rigged actor from weighted clip samples: items = [(clip, u_seconds, weight, loop), ...].
    u is the time INSIDE the clip, chosen by anim.py: for walking/running it comes from the distance travelled
    (u = metres / clip stride speed), so the feet stay planted however the speed ramps up or down."""
    import nature as N
    bank = N._CLIPS.get(root.get('arm'))
    if not bank: return
    acc = {}; tot = sum(max(w, 0.0) for _, _, w, _ in items) or 1.0
    for clip, u, w, loop in items:
        if w <= 0: continue
        key = next((k for k in bank if k.lower() == clip.lower()), None) or next((k for k in bank if clip.lower() in k.lower()), None)
        if key is None: print('missing clip', clip); continue
        ch, (fa, fb) = bank[key]; L = max(1.0, fb - fa); f = u * fps
        f = fa + (f % L if loop else min(max(f, 0.0), L))
        for owner, attr, i, fc in ch:
            k = (owner.as_pointer(), attr, i); v = fc.evaluate(f) * w / tot   # NOT id(): each clip holds its own wrapper of a bone, so blends never summed (scale 0.1 mid-crossfade)
            if k in acc: acc[k][3] += v
            else: acc[k] = [owner, attr, i, v]
    for owner, attr, i, v in acc.values():
        try: getattr(owner, attr)[i] = v
        except Exception:
            try: setattr(owner, attr, v)
            except Exception: pass
    arm = bpy.data.objects.get(root['arm'])
    for pb in arm.pose.bones:
        if pb.rotation_mode == 'QUATERNION': pb.rotation_quaternion.normalize()


# ================================================================== natural movement
def travel(root, t, pts, t0, speed, accel=0.6, decel=0.6, turn=0.25, z=0.0, face_offset=0.0):
    """Move `root` along pts [(x, y), ...] starting at t0 at the clip's own stride speed (m/s), so the feet never
    slide: walk ~1.2-1.5, trot ~3, bear charge ~9-11 (measure once per clip with stride_test.py in the cloud).
    Heavy animals: accel ~1.0 (3 strides to top speed), stop with decel ~0.5 + snow_burst.
    The body turns smoothly into each new segment (`turn` s look-ahead). Returns (moving_speed, t_end)."""
    L = sum(_seglens(pts)); s, v, t_end = travel_s(t, t0, L, speed, accel, decel)
    p, h = path_point(pts, s)
    _, h2 = path_point(pts, min(L, s + speed * turn))
    root.location = (p[0], p[1], z + root.get('z_foot_offset', 0.0))
    root.rotation_euler = (0, 0, turn_heading(h, h2, 0.5) + math.radians(face_offset))
    return v, t_end


def place(root, xy, heading_deg, z=0.0):
    root.location = (xy[0], xy[1], z + root.get('z_foot_offset', 0.0))
    root.rotation_euler = (0, 0, math.radians(heading_deg))


def breath(root, t, rate=0.35, amount=0.015, bone=('spine1', 'spine', 'chest', 'body'), puff=None, seed=0):
    """Breathing: the chest bone swells `amount` at `rate` breaths/s (bear resting 0.3, panting 1.6).
    puff = a puffs() group in front of the nose: each out-breath releases a small cloud (cold air)."""
    k = 0.5 - 0.5 * math.cos(math.tau * rate * t + seed)
    bone_scale(root, bone, (1 + amount * k, 1 + amount * 0.6 * k, 1 + amount * k))
    return k


def look_at_bone(root, t, keys, bone=('head',)):
    """Head turns (yaw, pitch degrees) toward what the character notices: keys [(t, (pitch, yaw)), ...].
    Write the turn 0.2 s BEFORE the body moves (the eyes lead)."""
    if not keys: return
    p, y = keys_value(t, [(k[0], tuple(k[1])) for k in keys])
    bone_rot(root, bone, (p, 0, y))


# ================================================================== cartoon face on a human head
def _fm(name, col): return T.toon(name, col, shade=0.85)


def strip_teeth(root, x_min=0.90, z_max=0.54, keep=('tongue',)):
    """Delete the mesh teeth of a ready-made animal (cartoon: no fangs, ever). Teeth are loose parts at the snout tip,
    low down: every loose island whose box lies past x_min and below z_max (0-1 of the whole model's box, +X forward)
    goes, unless it is mostly weighted to a 'keep' bone (the tongue). Our own mouth_in + tongue show an open mouth."""
    import bmesh
    for o in [c for c in root.children_recursive if c.type == 'MESH']:
        me = o.data; mw = o.matrix_world
        if len(me.vertices) < 500: continue
        P = [mw @ v.co for v in me.vertices]
        x0 = min(p.x for p in P); x1 = max(p.x for p in P); z0 = min(p.z for p in P); z1 = max(p.z for p in P)
        gi = {g.index: g.name.lower() for g in o.vertex_groups}
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); seen = set(); kill = []
        for v in bm.verts:
            if v.index in seen: continue
            st = [v]; comp = []; seen.add(v.index)
            while st:
                a = st.pop(); comp.append(a)
                for e in a.link_edges:
                    b = e.other_vert(a)
                    if b.index not in seen: seen.add(b.index); st.append(b)
            if len(comp) > 400: continue
            lo = min((P[a.index].x - x0) / (x1 - x0) for a in comp); hi = max((P[a.index].z - z0) / (z1 - z0) for a in comp)
            if lo < x_min or hi > z_max: continue
            w = {}
            for a in comp:
                for g in me.vertices[a.index].groups: w[gi[g.group]] = w.get(gi[g.group], 0) + g.weight
            top = max(w, key=w.get) if w else ''
            if any(k in top for k in keep): continue
            kill += comp
        if kill:
            bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(me); me.update()
            print('strip_teeth', o.name, len(kill), 'verts')
        bm.free()


def flatten(root, col, keep=(), shade=0.72, tint=(0.92, 0.88, 1.0), edge=0.32, fill=0.0):
    """OUR LOOK on a ready-made model: every material (photo textures too) becomes one flat toon colour.
    col = sRGB, or {material-name-substring: sRGB, '*': default}. keep = material substrings left alone."""
    cols = col if isinstance(col, dict) else {'*': col}
    obs = [o for o in root.children_recursive if o.type == 'MESH']   # glTF/Sketchfab meshes sit 4-6 levels deep
    for o in obs:
        for i, sl in enumerate(o.material_slots):
            n = (sl.material.name if sl.material else '').lower()
            if any(k.lower() in n for k in keep): continue
            c = next((v for k, v in cols.items() if k != '*' and k.lower() in n), cols.get('*'))
            if c is not None: sl.material = T.toon(f'{root.name}_flat_{tuple(round(x, 3) for x in c)}', c, shade=shade, shade_tint=tint, edge=edge, fill=fill)


SKIN_BONES = ('head', 'neck')
HAND_BONES = ('hand_', 'thumb', 'index', 'middle', 'ring', 'pinky')
LEG_BONES = ('thigh', 'calf')
FOOT_BONES = ('foot', 'ball')


def dress_human(root, parka, skin=(0.96, 0.78, 0.62), mitten=(0.16, 0.16, 0.2), trousers=(0.2, 0.24, 0.34),
                boots=(0.35, 0.22, 0.14), fur=(0.97, 0.95, 0.9), puff=0.028):
    """The Quaternius mannequin has one body material, so painting it gave 'naked muscle men'.
    Here every face of the body gets a part by its strongest bone: head/neck = skin, hands = mittens, thighs/calves =
    snow trousers, feet = boots, the rest = PARKA; parka (and a bit of trousers) is pushed out along the normals so
    it reads as a puffy jacket, and a hood with a fur ring frames the cartoon face. Returns the head centre/radius."""
    body = max((o for o in root.children_recursive if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
    arm = next(o for o in root.children_recursive if o.type == 'ARMATURE')
    me = body.data; gname = {g.index: g.name.lower() for g in body.vertex_groups}
    def part(v):
        if not v.groups: return 'parka'
        g = max(v.groups, key=lambda x: x.weight); n = gname.get(g.group, '')
        if n.startswith(SKIN_BONES): return 'skin'
        if n.startswith(HAND_BONES): return 'mitten_r' if n.endswith('_r') else 'mitten'
        if n.startswith(LEG_BONES): return 'trousers'
        if n.startswith(FOOT_BONES): return 'boots'
        return 'parka'
    vp = [part(v) for v in me.vertices]
    hb0 = next((b for b in arm.data.bones if b.name.lower().startswith('head')), None)
    if hb0 is not None:                                 # scalp above the brows and the back of the head = HOOD cloth,
        hm = (arm.matrix_world @ hb0.head_local + arm.matrix_world @ hb0.tail_local) / 2   # so no bald crown shows
        for i, v in enumerate(me.vertices):             # above/inside the fur ring (face frame = head-bone midpoint)
            if vp[i] != 'skin' or not v.groups: continue
            if not gname.get(max(v.groups, key=lambda x: x.weight).group, '').startswith('head'): continue
            p = body.matrix_world @ v.co
            if p.z > hm.z + 0.072 or p.x < hm.x + 0.01: vp[i] = 'hood'
    cols = dict(parka=parka, skin=skin, mitten=mitten, mitten_r=mitten, trousers=trousers, boots=boots,
                hood=tuple(x * 0.9 for x in parka))
    order = list(cols); me.materials.clear()
    for k in order: me.materials.append(T.toon(f'{root.name}_{k}', cols[k]))
    root['mitten_r_slot'] = order.index('mitten_r')      # anim swaps this slot to skin while the glove is off
    for poly in me.polygons:
        ps = [vp[i] for i in poly.vertices]; poly.material_index = order.index(max(set(ps), key=ps.count))
    vg = body.vertex_groups.new(name='puffy')
    for i, k in enumerate(vp):
        w = 1.0 if k == 'trousers' else 0.0             # the parka is a separate puffy SHELL now (parka_shell)
        if w: vg.add([i], w, 'REPLACE')
    d = body.modifiers.new('puffy', 'DISPLACE'); d.strength = puff; d.mid_level = 0.0; d.vertex_group = 'puffy'
    ia = next((i for i, m in enumerate(body.modifiers) if m.type == 'ARMATURE'), -1)   # right after the armature: after the
    body.modifiers.move(len(body.modifiers) - 1, ia + 1)        # subsurf it dragged all 65 bone groups along (+1.4 GB a person)
    # head centre + radius from the skin vertices in rest pose
    arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
    parka_shell(root, body, arm, vp, gname, parka)
    hv = [body.matrix_world @ v.co for v, k in zip(me.vertices, vp) if k in ('skin', 'hood') and gname.get(max(v.groups, key=lambda x: x.weight).group, '').startswith('head')]
    c = sum(hv, Vector()) / max(1, len(hv)); r = max(0.06, max((Vector((p.x - c.x, p.y - c.y, 0)).length for p in hv), default=0.1))
    fw = Vector((1, 0, 0)); side = Vector((0, 1, 0)); up = Vector((0, 0, 1))
    hb = next((b for b in arm.data.bones if b.name.lower().startswith('head')), None)
    pm = _fm(root.name + '_hood', tuple(x * 0.9 for x in parka)); fm = _fm(root.name + '_fur', fur)
    hood = sphere(root.name + '_hoodshell', r * 1.25, tuple(c - fw * r * 0.45 - up * r * 0.12), pm, None, (1.0, 1.05, 1.12), 24)
    trim = torus(root.name + '_furring', r * 1.0, r * 0.22, tuple(c + fw * r * 0.58 - up * r * 0.62), fm, rot=(0, math.pi / 2, 0))   # centred on the face (brows..mouth), crown under the hood
    trim['R'] = r * 1.0
    bpy.context.view_layer.update()                    # matrix_world of the new hood/ring must be current before parenting
    for o in (hood, trim):
        mw = o.matrix_world.copy(); o.parent = arm
        if hb: o.parent_type = 'BONE'; o.parent_bone = hb.name
        bpy.context.view_layer.update(); o.matrix_world = mw
        T.ink(o, 0.004)
    arm.data.pose_position = 'POSE'; bpy.context.view_layer.update()
    return c, r


def parka_shell(root, body, arm, vp, gname, parka, puff=0.07):
    """A separate rounded parka over the mannequin (the painted body read as a red muscle suit): the torso + arm
    faces copied, smoothed (no pecs, abs or arm muscles left) and pushed out ~7 cm (arms ~4 cm), 3 dark quilt
    seams round the torso, and a flared hem skirt on the pelvis down to mid-thigh (no hip / crotch outline)."""
    AW = arm.matrix_world; B = {b.name.lower(): b for b in arm.data.bones}
    def bp(n, tail=False):
        b = B.get(n); return (AW @ (b.tail_local if tail else b.head_local)) if b else None
    hip, knee, pel, sho = bp('thigh_l'), bp('calf_l'), bp('pelvis'), bp('upperarm_l')
    sh = body.copy(); sh.data = body.data.copy(); sh.name = root.name + '_parka'
    for c in body.users_collection: c.objects.link(sh)
    sm = sh.data; keep = {i for i, k in enumerate(vp) if k == 'parka'}
    bm = bmesh.new(); bm.from_mesh(sm); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in keep], context='VERTS'); bm.to_mesh(sm); bm.free()
    gn = {g.index: g.name.lower() for g in sh.vertex_groups}
    vg = sh.vertex_groups.get('puffy') or sh.vertex_groups.new(name='puffy')
    for v in sm.vertices:
        n = gn.get(max(v.groups, key=lambda x: x.weight).group, '') if v.groups else ''
        vg.add([v.index], 0.55 if n.startswith(('upperarm', 'lowerarm')) else 1.0, 'REPLACE')
    for m in list(sh.modifiers):
        if m.type != 'ARMATURE': sh.modifiers.remove(m)
    sh.modifiers.new('weld', 'WELD')
    sm_ = sh.modifiers.new('smooth', 'SMOOTH'); sm_.factor = 1.0; sm_.iterations = 14
    d = sh.modifiers.new('puffy', 'DISPLACE'); d.strength = puff; d.mid_level = 0.0; d.vertex_group = 'puffy'
    pm = T.toon(f'{root.name}_parka', parka); seam = T.toon(f'{root.name}_seam', tuple(x * 0.55 for x in parka))
    sm.materials.clear(); sm.materials.append(pm); sm.materials.append(seam)
    W = [sh.matrix_world @ v.co for v in sm.vertices]
    cy = pel.y if pel else 0.0
    hs = [sho.z - f * (sho.z - pel.z) for f in (0.32, 0.6, 0.86)] if (sho and pel) else []
    for poly in sm.polygons:
        zs = [W[i].z for i in poly.vertices]; ys = sum(W[i].y for i in poly.vertices) / len(poly.vertices)
        poly.material_index = 0                       # H2: no seam bands (the jagged polygon strips read as torn cloth)
    for p_ in sm.polygons: p_.use_smooth = True
    T.ink(sh, 0.006); T.noink(sh)                     # hull outline only: Freestyle on the shell cost GBs per frame
    if not (hip and knee and pel): return sh
    hem = hip.z - 0.42 * (hip.z - knee.z); top = pel.z + 0.22       # tucked up under the jacket's waist
    band = [body.matrix_world @ v.co for v, k in zip(body.data.vertices, vp) if k in ('parka', 'trousers')]
    band = [p for p in band if hem <= p.z <= top]
    band = [p for p in band if abs(p.y - pel.y) < 0.22]           # hips/thighs only: the hanging hands made it a barrel
    def q90(vals, dflt):
        vals = sorted(vals); return vals[int(0.9 * (len(vals) - 1))] if vals else dflt
    hw = q90([abs(p.y - pel.y) for p in band], 0.15) + puff * 0.8
    hd = q90([abs(p.x - pel.x) for p in band], 0.11) + puff * 0.8
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=40, radius1=hw * 1.04, radius2=hw * 0.9, depth=top - hem)
    sk = mesh(root.name + '_hem', bm, pm, None, (pel.x, pel.y, (top + hem) / 2)); sk.scale = (hd / hw, 1, 1)
    for f in sk.data.polygons: f.use_smooth = True
    bpy.context.view_layer.update(); mw = sk.matrix_world.copy()
    sk.parent = arm; sk.parent_type = 'BONE'; sk.parent_bone = B['pelvis'].name
    bpy.context.view_layer.update(); sk.matrix_world = mw
    T.ink(sk, 0.006); T.noink(sk)
    return sh


def face_rig(name, root, head_bone=('head', 'Head'), radius=None, forward=(1, 0, 0), up=(0, 0, 1), skin=(0.96, 0.78, 0.62),
             mouths=True, offset=(0.0, 0.0, 0.0), brow=(0.22, 0.14, 0.10), pitch=0.0, body=None, inset=0.05, eye_depth=0.55,
             side_eyes=0.0, eye_scale=1.0, nose=None, ear_bones=None):
    """Build a big readable cartoon face on the head bone of a rigged human (the base characters have no face).
    A face frame (empty) sits at the head centre in REST pose with local X = forward, Y = the character's left,
    Z = up, and is parented to the head bone keeping that placement, so every part follows every clip while
    face() moves the parts in simple face coordinates. forward = the character's front in world space at build
    time (load_animal faces +X with face_deg=0). Returns F for face(). Checked on the first cloud test frame."""
    arm, pb = find_bone(root, head_bone)
    assert pb is not None, 'head bone not found: set rig_map.json "head"'
    arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
    hb = arm.data.bones[pb.name]
    h0 = arm.matrix_world @ hb.head_local; h1 = arm.matrix_world @ hb.tail_local
    if radius is None: radius = max(0.08, (h1 - h0).length * 0.55)
    fw = Vector(forward).normalized(); upv = Vector(up).normalized(); side = upv.cross(fw).normalized()
    if pitch:                                           # tilt the face plane up to follow a sloped forehead (animals)
        q = Matrix.Rotation(-math.radians(pitch), 3, side); fw = (q @ fw).normalized(); upv = (q @ upv).normalized()
    c = (h0 + h1) / 2 + fw * offset[0] + side * offset[1] + upv * offset[2]   # animals: eyes sit ahead of the head bone
    fr = empty(name + '_face')
    fr.matrix_world = Matrix((
        (fw.x, side.x, upv.x, c.x), (fw.y, side.y, upv.y, c.y), (fw.z, side.z, upv.z, c.z), (0, 0, 0, 1)))
    bpy.context.view_layer.update(); mw = fr.matrix_world.copy()
    fr.parent = arm; fr.parent_type = 'BONE'; fr.parent_bone = pb.name
    bpy.context.view_layer.update(); fr.matrix_world = mw
    r = radius; F = {'name': name, 'r': r, 'root': fr, 'parts': {}}; P = F['parts']
    white = _fm('face_white', (1, 1, 1)); black = _fm('face_black', (0.05, 0.04, 0.06))
    skin_m = _fm(name + '_skin', skin); blush = emit_mat('face_blush', (1.0, 0.55, 0.6), 1.0, 0.75)
    pale = emit_mat('face_pale', (0.72, 0.86, 1.0), 1.0, 0.45); brow_m = _fm(name + '_brow', brow)
    mouth_m = _fm('face_mouth', (0.45, 0.10, 0.14)); sweat_m = _fm('face_sweat', (0.62, 0.86, 1.0))
    disc = (0, math.pi / 2, 0)                          # cylinder axis (local Z) -> forward
    es = eye_scale; F_es = es
    if not mouths:                                      # H5: animal lids flat in the lit fur colour (a shaded lid read as a grey patch)
        skin_m = emit_mat(name + '_lidskin', skin)
    if not mouths:                                      # animals: pure white sclera (a toon white shaded lilac), black pupil
        white = emit_mat('face_white_pure', (1, 1, 1)); black = emit_mat('face_black_pure', (0.02, 0.02, 0.03))
    if mouths:                                          # humans too: a clean white eye (the toon white shaded lilac)
        white = emit_mat('face_white_pure', (1, 1, 1))
    pr = 0.14 if mouths else 0.15                      # animals: a big black pupil inside a clear white oval
    for s, tag in ((1, 'L'), (-1, 'R')):
        P['eye' + tag] = sphere(f'{name}_eye{tag}', r * 0.30 * es, (r * 0.80, s * r * 0.36, r * 0.12), white, fr, (0.55, 0.92, 1.18), 20)
        p = sphere(f'{name}_pup{tag}', r * pr * es, (r * 0.97, s * r * 0.36, r * 0.12), black, fr, (0.4, 1, 1), 14); P['pup' + tag] = p
        P['hl' + tag] = sphere(f'{name}_hl{tag}', r * (0.05 if mouths else 0.075) * es, (r * 1.02, s * r * 0.31, r * 0.19), emit_mat('face_hl_pure', (1, 1, 1)), fr, (0.5, 1, 1), 8)
        P['lid' + tag] = sphere(f'{name}_lid{tag}', r * 0.32 * es, (r * 0.81, s * r * 0.36, r * 0.12), skin_m, fr, (0.6, 0.95, 1.2), 20)
        R_ = r * 0.32 * es                              # closed eye: a dark stroke across the lid (joy_closed, sleepy, blinks)
        P['shut' + tag] = sphere(f'{name}_shut{tag}', R_, (R_ * 1.0, 0, -R_ * 0.15), brow_m, P['lid' + tag], (0.14, 0.9, 0.16), 12)
        bt = 1.0 if mouths else 1.3                     # animals: a dark brow stroke right over the eye
        b = box(f'{name}_brow{tag}', (r * 0.06 * bt, r * 0.34 * es, r * 0.07 * bt), (r * 0.92, s * r * 0.36, r * 0.52), brow_m, fr); b['s'] = s
        P['brow' + tag] = b
        bl = cyl(f'{name}_blush{tag}', r * 0.17, r * 0.01, (r * 0.93, s * r * 0.56, -r * 0.22), blush, fr, disc, 16); P['blush' + tag] = bl
    P['pale'] = sphere(f'{name}_pale', r * 1.04, (0, 0, r * 0.1), pale, fr, (1.0, 1.0, 1.05), 20)
    P['sweat'] = sphere(f'{name}_sweat', r * 0.07, (r * 0.7, r * 0.72, r * 0.45), sweat_m, fr, (1, 1, 1.5), 10)
    for mname in (MOUTHS if mouths else ()):         # animals keep their own jaw
        P['m_' + mname] = _mouth_mesh(f'{name}_m_{mname}', mname, r, mouth_m, fr, (r * 0.93, 0, -r * 0.40))
    if not mouths:                                      # animals: nose-wrinkle strokes on the snout bridge (shown by anim)
        for i in range(3):
            P[f'wrk{i}'] = box(f'{name}_wrk{i}', (r * 0.05, r * 0.42, r * 0.045), (r * (1.15 + 0.2 * i), 0, r * 0.3), brow_m, fr)
    F['es'] = F_es
    if ear_bones:                                       # ear bases in the rest pose (world): the eyes are measured from them
        ew = {}
        for nm_ in ear_bones:
            b_ = arm.data.bones.get(nm_)
            if b_: p_ = arm.matrix_world @ b_.head_local; ew['L' if p_.y > c.y else 'R'] = p_
        if len(ew) == 2: F['ears_w'] = ew
    F['inset'] = inset; F['side'] = side_eyes        # animals: eyes on the SIDES of the head (seen in profile and 3/4)
    for tag in 'LR': P['eye' + tag].scale.x = eye_depth          # animals: flatter eyes that stay inside the silhouette
    if body is not None: _snap_face(F, body, mw)
    if body is not None and not mouths: _muzzle(F, body, mw, nose)
    if body is not None and mouths: _human_disc(F, body, mw, root, skin_m, brow_m)
    for o in P.values(): o.visible_shadow = False
    T.noink(P['pale'], P['blushL'], P['blushR'], P['hlL'], P['hlR'])
    arm.data.pose_position = 'POSE'; bpy.context.view_layer.update()
    return F


def _human_disc(F, body, mw, root, skin_m, brow_m):
    """H1: the human face is ONE warm skin disc filling the hood opening, in front of the mannequin head (whose
    scalp triangles read as red hair spikes and whose narrow face read as a brown strip in a white mask).
    Eyes, brows, blush and mouths are re-placed ON the disc; the cream fur ring sits around its rim; a small
    dark-brown fringe at the top. Everything is in face-frame coordinates (x forward, y left, z up)."""
    from mathutils.bvhtree import BVHTree
    P = F['parts']; r = F['r']; fr = F['root']; es = F.get('es', 1.0); R3 = mw.to_3x3(); fw = (R3 @ Vector((1, 0, 0))).normalized()
    vs = [body.matrix_world @ v.co for v in body.data.vertices]
    tree = BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in body.data.polygons])
    xf = None
    for y in (-0.5, -0.25, 0, 0.25, 0.5):              # the most forward point of the face (nose) inside the disc
        for z in (-0.6, -0.3, 0, 0.3, 0.6):
            hit = tree.ray_cast(mw @ Vector((12 * r, y * r, z * r)), -fw, 24 * r)
            if hit[0] is not None:
                x = (mw.inverted() @ hit[0]).x; xf = x if xf is None else max(xf, x)
    if xf is None: xf = r * 0.9
    R = 1.05 * r; DX = 0.30 * r; ZS = 1.08; x0 = xf - 0.05 * r
    disc = sphere(F['name'] + '_disc', R, (x0, 0, 0), skin_m, fr, (DX / R, 1.0, ZS), 32)
    T.ink(disc, 0.004)
    P['disc'] = disc
    def front(y, z):                                   # x of the disc's front surface at (y, z)
        q = 1 - (y / R) ** 2 - (z / (R * ZS)) ** 2
        return x0 + DX * math.sqrt(max(0.0, q))
    for tag, sg in (('L', 1), ('R', -1)):
        y, z = sg * r * 0.36, r * 0.12
        ex = front(y, z) - 0.10 * r
        for k in ('eye', 'lid'): P[k + tag].location = (ex, y, z)
        fx = ex + r * 0.30 * es * P['eye' + tag].scale.x
        P['pup' + tag].location = (fx - 0.03 * r, y, z)
        P['hl' + tag].location = (fx + 0.005 * r, y - sg * 0.05 * r, z + 0.07 * r)
        b = P['brow' + tag]; b.location = (front(b.location.y, b.location.z) + 0.03 * r, b.location.y, b.location.z)
        o = P['blush' + tag]; o.location = (front(o.location.y, o.location.z) + 0.012 * r, o.location.y, o.location.z)
    for k, o in P.items():
        if k.startswith('m_'): o.location = (front(0.0, o.location.z) + 0.02 * r, 0.0, o.location.z)
    o = P['sweat']; o.location = (front(o.location.y, o.location.z) + 0.05 * r, o.location.y, o.location.z)
    hair = _fm(F['name'] + '_hair', (0.30, 0.18, 0.10))       # small dark-brown fringe at the top only
    fz = r * 0.86
    fringe = sphere(F['name'] + '_fringe', r * 0.62, (front(0, fz) - 0.02 * r, 0, fz), hair, fr, (0.32, 1.0, 0.36), 24)
    T.ink(fringe, 0.004); P['fringe'] = fringe
    ring = bpy.data.objects.get(root.name + '_furring')
    if ring is not None:                               # cream fur rim AROUND the disc, never across it
        rh = ring.get('R', None) or max(ring.dimensions) / 2.44
        k = (R * 1.02) / (rh * 0.78)
        bpy.context.view_layer.update()
        ring.parent = fr; ring.parent_type = 'OBJECT'; ring.matrix_parent_inverse = Matrix.Identity(4)
        ring.location = (x0 + 0.04 * r, 0, 0); ring.rotation_euler = (0, math.pi / 2, 0); ring.scale = (k * ZS, k, k)   # local X = face up after the 90 deg turn
    bpy.context.view_layer.update()


def _snap_face(F, body, mw):
    """Rest pose: slide every face part along the face's forward axis onto the body surface, so eyes, brows,
    blush and mouth sit ON the head of any model (not buried inside it, not floating in front of it)."""
    from mathutils.bvhtree import BVHTree
    me = body.data                                     # rest shape = the bind pose (no depsgraph: evaluating it here
    vs = [body.matrix_world @ v.co for v in me.vertices]   # during build kept ~5 GB alive into every render)
    tree = BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in me.polygons])
    P = F['parts']; r = F['r']; R3 = mw.to_3x3(); fw = (R3 @ Vector((1, 0, 0))).normalized()
    def surf(y, z):                                    # forward coordinate of the head surface at (y, z) in face space
        o = mw @ Vector((12 * r, y, z)); hit = tree.ray_cast(o, -fw, 24 * r)
        return (mw.inverted() @ hit[0]).x if hit[0] is not None else None
    a = math.radians(F.get('side', 0.0))
    if a:                                              # animals: eyes measured from the mesh (nose tip -> ear bases)
        Mi = mw.inverted(); Mi3 = Mi.to_3x3(); c0 = mw.translation; es = F.get('es', 1.0)
        near = [v for v in vs if (v - c0).length < 4.5 * r and v.z > c0.z - 2.2 * r]
        nose = max(near, key=lambda v: v.x + 0.35 * v.z) if near else c0 + Vector((2 * r, 0, 0))
        ears = F.get('ears_w') or {}
        lat = F.get('eye_lat', 0.47 * r)               # bear: 0.08 m each side of the midline
        F['nose_w'] = nose.copy()
        for tag, sg in (('L', 1), ('R', -1)):
            ear = ears.get(tag) or (nose + Vector((-3.0 * r, sg * 0.6 * r, 0.9 * r)))
            base = nose.lerp(Vector((ear.x, c0.y, ear.z)), 0.38)                  # 38% of the way nose -> ear, on the midline
            sn = Vector((nose.x - ear.x, 0.0, nose.z - ear.z)).normalized()     # the snout direction (midline plane)
            side = Vector((0, sg, 0))
            dd = (sn * math.cos(math.radians(28)) + side * math.sin(math.radians(28))).normalized()   # forward-out 28 deg
            q = base + side * lat + Vector((0, 0, 0.12 * r))                     # a little above the snout bridge
            hit = tree.ray_cast(q + dd * 6 * r, -dd, 12 * r)
            if hit[0] is None: hit = tree.ray_cast(q + side * 6 * r, -side, 12 * r)
            if hit[0] is None: continue
            hp = Mi @ hit[0]; d = (Mi3 @ dd).normalized()
            rot = d.to_track_quat('X', 'Z').to_euler()
            c = hp - d * F.get('inset', 0.05) * r
            for k in ('eye', 'lid'):
                P[k + tag].location = c; P[k + tag].rotation_euler = rot
            front = c + d * r * 0.30 * es * P['eye' + tag].scale.x
            P['pup' + tag].location = front - d * 0.03 * r; P['pup' + tag].rotation_euler = rot
            up = (Mi3 @ Vector((0, 0, 1))).normalized()
            P['hl' + tag].location = front + d * 0.05 * r + up * 0.07 * r * es; P['hl' + tag].rotation_euler = rot
            b = P['brow' + tag]; b.location = c + d * 0.12 * r + up * 0.36 * r * es; b.rotation_euler = rot   # right over the eye
    for i in range(3):                                 # wrinkle strokes ON the top of the snout (ray straight down)
        o = P.get(f'wrk{i}')
        if o is None: continue
        org = mw @ Vector((o.location.x, 0, 8 * r)); hit = tree.ray_cast(org, (R3 @ Vector((0, 0, -1))).normalized(), 16 * r)
        if hit[0] is not None: o.location = mw.inverted() @ hit[0] + Vector((0, 0, 0.02 * r))
    for tag in ('LR' if not a else ''):
        e0 = P['eye' + tag].location; xs = surf(e0.y, e0.z)
        if xs is not None:                             # eyeball centre `inset` r under the surface: a dome shows
            d = xs - F.get('inset', 0.05) * r - e0.x
            for k in ('eye', 'lid'): P[k + tag].location.x += d
        front = P['eye' + tag].location.x + r * 0.30 * P['eye' + tag].scale.x      # pupil + highlight ON the eye's front
        P['pup' + tag].location.x = front - 0.03 * r; P['hl' + tag].location.x = front + 0.005 * r
        for k, m in (('brow', 0.06), ('blush', 0.03)):
            o = P[k + tag]; xs = surf(o.location.y, o.location.z)
            if xs is not None: o.location.x = xs + m * r
    for k, o in P.items():
        if k.startswith('m_'):
            xs = surf(0.0, o.location.z)
            if xs is not None: o.location.x = xs + 0.03 * r
    o = P['sweat']; xs = surf(o.location.y, o.location.z)
    if xs is not None: o.location.x = xs + 0.05 * r
    bpy.context.view_layer.update()


def _muzzle(F, body, mw, nose_scale=None):
    """Animals: a big glossy black nose at the snout tip (+ white highlight), a black lip line along the snout and a
    dark-red mouth inside + pink tongue that show when the jaw opens. Rest pose: the model faces +X."""
    from mathutils.bvhtree import BVHTree
    me = body.data; vs = [body.matrix_world @ v.co for v in me.vertices]
    tree = BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in me.polygons])
    P = F['parts']; r = F['r']; fr = F['root']; Mi = mw.inverted(); c = mw.translation
    near = [v for v in vs if (v - c).length < 4.5 * r and v.z > c.z - 2.2 * r]
    if not near: return
    tip = max(near, key=lambda v: v.x + 0.35 * v.z)     # the front-top of the snout = the nose
    ns = nose_scale or 1.0
    blk = T.toon('animal_nose', (0.06, 0.06, 0.08), shade=0.6)
    nose = sphere(F['name'] + '_nose', r * 0.2 * ns, Mi @ (tip + Vector((-0.06 * r * ns, 0, 0))), blk, fr, (0.85, 1.25, 0.85), 16)
    nose.rotation_euler = Mi.to_euler(); P['nose'] = nose
    hl = sphere(F['name'] + '_nosehl', r * 0.05 * ns, Mi @ (tip + Vector((0.08 * r * ns, 0.04 * r, 0.1 * r * ns))), emit_mat('face_hl_pure', (1, 1, 1)), fr, (0.6, 1, 0.6), 8)
    P['nosehl'] = hl
    # the mouth line: from under the nose back along both sides (rays from the side onto the snout surface)
    lip_m = T.toon('animal_lip', (0.05, 0.05, 0.07), shade=0.7)
    mz = tip.z - 0.55 * r
    pts = []
    for sg in (1, -1):
        side = []
        for k in range(7):
            x = tip.x - 0.12 * r - k * 0.17 * r; z = mz + (k * 0.02 * r if k < 5 else 0.1 * r - (k - 4) * 0.04 * r)
            o = Vector((x, c.y + sg * 6 * r, z)); h = tree.ray_cast(o, Vector((0, -sg, 0)), 12 * r)
            if h[0] is not None: side.append(h[0] + Vector((0, sg * 0.015 * r, 0)))
        pts.append(side)
    if pts[0] and pts[1]:
        h = tree.ray_cast(Vector((tip.x + 4 * r, c.y, mz)), Vector((-1, 0, 0)), 8 * r)
        front = [h[0] + Vector((0.015 * r, 0, 0))] if h[0] is not None else []
        line = list(reversed(pts[0])) + front + pts[1]
        cu = bpy.data.curves.new(F['name'] + '_lip', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.028 * r; cu.bevel_resolution = 2
        sp = cu.splines.new('POLY'); sp.points.add(len(line) - 1)
        for i, p in enumerate(line): q = Mi @ p; sp.points[i].co = (q.x, q.y, q.z, 1)
        ob = _link(bpy.data.objects.new(F['name'] + '_lip', cu)); ob.data.materials.append(lip_m); ob.parent = fr
        P['lip'] = ob
    if F['name'] == 'F_bear' and pts[0] and pts[1]:
        # cartoon muzzle (L2): a body-coloured cover over the lower snout hides every modelled tooth and jowl fold;
        # one soft curved ink line on it is the closed mouth; the open mouth is a dark-red shape on its front.
        hw = max(abs(p.y - c.y) for p in pts[0] + pts[1]) * 1.08
        cc = Vector((tip.x - 1.0 * r, c.y, mz + 0.02 * r)); Rx, Ry, Rz = 0.85 * r, hw * 0.97, 0.36 * r   # front just under the nose
        bm_ = body.active_material or T.toon('animal_muzzle', (0.957, 0.933, 0.863))
        cov = sphere(F['name'] + '_muzzle', 1.0, Mi @ cc, bm_, fr, (Rx, Ry, Rz), 24); cov.rotation_euler = Mi.to_euler()
        T.noink(cov); P['muzzle'] = cov
        if P.get('lip'):                                   # the side-hugging lip is now inside the cover
            bpy.data.objects.remove(P.pop('lip'), do_unlink=True)
        arc = []
        for k in range(15):
            th = math.radians(-62 + 124 * k / 14); e_ = abs(math.sin(th))
            arc.append(cc + Vector((Rx * math.cos(th) * 1.01, Ry * math.sin(th) * 1.01, -0.08 * r + 0.08 * r * e_ * e_)))
        cu = bpy.data.curves.new(F['name'] + '_lip', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.03 * r; cu.bevel_resolution = 2
        sp = cu.splines.new('NURBS'); sp.points.add(len(arc) - 1); sp.use_endpoint_u = True; sp.order_u = 3
        for i, p in enumerate(arc): q = Mi @ p; sp.points[i].co = (q.x, q.y, q.z, 1)
        ob = _link(bpy.data.objects.new(F['name'] + '_lip', cu)); ob.data.materials.append(lip_m); ob.parent = fr; P['lip'] = ob
        mf = cc + Vector((Rx * 0.93, 0, -0.16 * r))         # open mouth: on the cover's front, under the lip line
        P['mouth_in'] = sphere(F['name'] + '_mouthin', r * 0.5, Mi @ mf, T.toon('animal_mouth', (0.45, 0.06, 0.1), shade=0.8), fr, (0.25, 0.7, 0.42), 14)
        P['tongue'] = sphere(F['name'] + '_tongue', r * 0.3, Mi @ (mf + Vector((0.07 * r, 0, -0.08 * r))), T.toon('animal_tongue', (0.95, 0.5, 0.58), shade=0.8), fr, (0.35, 0.8, 0.35), 12)
        T.noink(P['mouth_in'], P['tongue'], hl, ob)
        return
    # inside of the mouth: dark red, with a pink tongue (hidden inside the closed muzzle)
    mc = Vector((tip.x - 1.05 * r, c.y, mz - 0.05 * r))
    P['mouth_in'] = sphere(F['name'] + '_mouthin', r * 0.5, Mi @ mc, T.toon('animal_mouth', (0.45, 0.06, 0.1), shade=0.8), fr, (0.85, 0.34, 0.18), 14)
    P['tongue'] = sphere(F['name'] + '_tongue', r * 0.36, Mi @ (mc + Vector((0.05 * r, 0, -0.06 * r))), T.toon('animal_tongue', (0.95, 0.5, 0.58), shade=0.8), fr, (1.0, 0.5, 0.18), 12)
    T.noink(*[o for o in (P['mouth_in'], P['tongue'], hl, P.get('lip')) if o is not None])


def _mouth_mesh(name, shape, r, m, parent, loc):
    """Flat mouth shapes drawn in the face frame: x = forward (flat), y = side, z = up."""
    bm = bmesh.new(); w = r * 0.42
    def poly(pts):
        vs = [bm.verts.new((0, x, y)) for x, y in pts]; bm.faces.new(vs)
    def arc(cx, cy, rx, ry, a0, a1, n=14): return [(cx + rx * math.cos(a), cy + ry * math.sin(a)) for a in [a0 + (a1 - a0) * i / n for i in range(n + 1)]]
    th = r * 0.05
    if shape in ('smile_small', 'smile', 'smirk'):
        k = 0.6 if shape == 'smile_small' else 1.0
        top = arc(0, r * 0.1, w * k, r * 0.18 * k, math.pi * 1.1, math.pi * 1.9)
        bot = arc(0, r * 0.1 - th, w * k, r * 0.18 * k, math.pi * 1.9, math.pi * 1.1)
        if shape == 'smirk': top = [(x, y + 0.25 * x) for x, y in top]; bot = [(x, y + 0.25 * x) for x, y in bot]
        poly(top + bot)
    elif shape in ('D', 'grin'):
        ry = (0.30 if shape == 'D' else 0.16) * r; rx = (1.0 if shape == 'D' else 1.15) * w
        poly(arc(0, 0, rx, ry, math.pi, math.tau))
    elif shape in ('shout', 'scream', 'yawn', 'o', 'o_small'):
        ry = {'shout': 0.32, 'scream': 0.42, 'yawn': 0.38, 'o': 0.22, 'o_small': 0.13}[shape] * r
        rx = {'shout': 0.7, 'scream': 0.62, 'yawn': 0.5, 'o': 0.32, 'o_small': 0.2}[shape] * w
        poly(arc(0, 0, rx, ry, 0, math.tau)[:-1])
    elif shape == 'wobble':
        pts = [(-w + 2 * w * i / 12, 0.03 * r * math.sin(i * 1.9)) for i in range(13)]
        poly(pts + [(x, y - th) for x, y in reversed(pts)])
    elif shape == 'flat':
        poly([(-w * 0.7, 0), (w * 0.7, 0), (w * 0.7, -th), (-w * 0.7, -th)])
    elif shape == 'chatter':
        pts = [(-w * 0.8 + 1.6 * w * i / 8, (r * 0.05 if i % 2 else -r * 0.05)) for i in range(9)]
        poly(pts + [(x, y - th) for x, y in reversed(pts)])
    return mesh(name, bm, m, parent, loc, False)


def face(F, t, keys, seed=0, talk=None):
    """Pose the face for time t. keys = [(t, 'happy'), (t, 'scared'), ...] (names in EXPR).
    Automatic blinks; talk = [(t0, t1)] flaps the mouth (only when the character itself speaks)."""
    e = expr_at(t, keys); P = F['parts']; r = F['r']
    eye = clamp01(e['eye'] * (1 - blinks(t, seed)))
    for tag in 'LR':
        lid = P['lid' + tag]                           # skin lid slides down from the top as the eye closes
        lid.hide_render = eye > 0.97
        lid.scale = (0.6, 0.95, max(0.05, 1.2 * (1 - eye)))
        lid.delta_location = (0, 0, r * 0.32 * 1.2 * eye * F.get('es', 1.0))
        if 'shut' + tag in P: P['shut' + tag].hide_render = eye >= 0.15
        s = e['pupil']; pup = P['pup' + tag]
        pup.scale = (0.4, s, s)
        pup.hide_render = P['hl' + tag].hide_render = eye < 0.15
        lx, ly = e['look']; pup.delta_location = (0, lx * r * 0.08, ly * r * 0.07)
        b = P['brow' + tag]; h, tilt = e['brow']
        b.delta_location = (0, 0, h * r * 0.45)
        b.delta_rotation_euler = (math.radians(tilt) * b['s'], 0, 0)
        P['blush' + tag].hide_render = e['blush'] < 0.15
        P['blush' + tag].delta_scale = (max(e['blush'], 1e-3),) * 3
    P['pale'].hide_render = True                     # the see-through 'pale' sphere read as a glass bubble: never shown
    for k, o in P.items():
        if k.startswith('wrk'):                         # nose wrinkle strokes: anim sets F['wrinkle'] = 0..1
            w = F.get('wrinkle', 0.0); o.hide_render = w < 0.05; o.scale = (1, max(w, 1e-3), 1)
    P['sweat'].hide_render = e['sweat'] < 0.4
    P['sweat'].delta_location = (0, 0, -r * 0.3 * ((t * 0.8) % 1.0))
    m = e['mouth']
    if talk and any(a <= t <= b for a, b in talk) and m in ('smile', 'smile_small', 'flat'):
        m = 'o_small' if int(t * 9) % 2 else m
    if m == 'chatter' and int(t * 14) % 2: m = 'flat'
    for mn in MOUTHS:
        if 'm_' + mn in P: P['m_' + mn].hide_render = (mn != m)


# ================================================================== world
SNOW = (0.94, 0.97, 1.0); ICE = (0.74, 0.88, 0.98); SEA = (0.12, 0.45, 0.85); DEEP = (0.06, 0.18, 0.36)


def sea_ice(size=400.0, cut=((-6, 6), (-6, 6)), corridor=((-6, 6), (-26, -6)), seed=3, holes=(), leads=(), ridges=()):
    """The whole set on one big flat sheet of sea ice (z = 0), with:
      - an ICE SLAB (0.8 m thick) over open water at `cut` (the hunting hole, seen from the side in the cut-away)
      - a CORRIDOR south of it with no ground (the camera stands there for the cut-away); 'corridor_lid' covers
        it in every other shot, hide it only in the cut-away shot
      - holes [(x, y, r)] dark breathing holes, leads [((x0, y0), (x1, y1), width)] open water strips,
        ridges [((x0, y0), (x1, y1), height)] pressure ridges of tilted ice blocks
    Returns dict of objects."""
    R = random.Random(seed); W = {}
    snow = T.toon('snow', SNOW, shade=0.84); ice = T.toon('ice', ICE, shade=0.78); sea = T.toon('sea', SEA, shade=0.85)
    deep = emit_mat('deepwater', DEEP, 1.0)
    (cx0, cx1), (cy0, cy1) = cut; (kx0, kx1), (ky0, ky1) = corridor
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=160, y_segments=160, size=size / 2)
    gone = []
    for f in bm.faces:
        p = f.calc_center_median()
        inside = (cx0 < p.x < cx1 and cy0 < p.y < cy1) or (kx0 < p.x < kx1 and ky0 < p.y < ky1)
        if inside: gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context='FACES')
    for v in bm.verts:                                # soft wind-blown drifts, flat where the action is
        x, y = v.co.x, v.co.y
        v.co.z = 0.08 * math.sin(x * 0.21 + seed) * math.cos(y * 0.17) + 0.04 * math.sin(x * 0.7 + y * 0.5)
        if -25 < x < 120 and -85 < y < 40: v.co.z = 0.0          # every place anyone stands is flat: feet never float or sink
    W['ground'] = g = mesh('ice_ground', bm, snow); g.visible_shadow = False
    # slab with the hunting hole
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((cx1 - cx0, cy1 - cy0, 0.8)), verts=bm.verts)
    W['slab'] = slab = mesh('ice_slab', bm, [snow, ice], None, ((cx0 + cx1) / 2, (cy0 + cy1) / 2, -0.4), False)
    for p in slab.data.polygons:                      # top face snow, the sides blue ice
        p.material_index = 0 if p.normal.z > 0.5 else 1
    T.ink(slab, 0.01)
    # open water box under the slab and the corridor: no front (-y) face, so the cut-away camera sees inside
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((cx1 - cx0, (cy1 - ky0), 6.0)), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector((0, 0, -3.8)), verts=bm.verts)
    front = [f for f in bm.faces if f.normal.y < -0.5]; top = [f for f in bm.faces if f.normal.z > 0.5]
    bmesh.ops.delete(bm, geom=front + top, context='FACES')
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    W['water'] = wb = mesh('water_box', bm, deep, None, ((cx0 + cx1) / 2, (ky0 + cy1) / 2, 0), False)
    T.noink(wb); wb.visible_shadow = False
    W['corridor_lid'] = lid = box('corridor_lid', (kx1 - kx0 + 0.2, ky1 - ky0 + 0.2, 0.04), ((kx0 + kx1) / 2, (ky0 + ky1) / 2, -0.02), snow)
    lid.visible_shadow = False
    T.noink(g, slab, wb, lid)                           # their straight edges drew a box outline in the top view (s06)
    W['holes'] = []
    for i, (x, y, r) in enumerate(holes):
        h = cyl(f'hole{i}', r, 0.004, (x, y, 0.006), emit_mat('holewater', (0.043, 0.224, 0.329), 1.0), seg=28)   # dark water,
        T.noink(h); W['holes'].append(h)                                                                         # flush with the snow
        rim = cyl(f'hole{i}_rim', r * 1.16, 0.004, (x, y, 0.003), T.toon('rim', (0.55, 0.95, 1.0), shade=0.85, shade_tint=(0.9, 1.0, 1.0)), seg=28)   # thin icy rim
        rim.scale = (1, 1, 1); W['holes'].append(rim)
    for i, ((x0, y0), (x1, y1), w) in enumerate(leads):
        L = math.dist((x0, y0), (x1, y1)); a = math.atan2(y1 - y0, x1 - x0)
        b = box(f'lead{i}', (L, w, 0.04), ((x0 + x1) / 2, (y0 + y1) / 2, 0.0), sea, rot=(0, 0, a)); T.noink(b)
    iceb = T.toon('ice_block', (0.557, 0.902, 0.941), shade=0.6, shade_tint=(0.6, 1.0, 1.1))   # turquoise #8EE6F0, cyan shade
    for i, ((x0, y0), (x1, y1), hgt) in enumerate(ridges):
        n = int(math.dist((x0, y0), (x1, y1)) / 1.4)
        for j in range(n):
            u = j / max(1, n - 1); x = lerp(x0, x1, u) + R.uniform(-0.6, 0.6); y = lerp(y0, y1, u) + R.uniform(-0.6, 0.6)
            s = R.uniform(0.6, 1.0) * hgt
            blk = box(f'ridge{i}_{j}', (R.uniform(1.0, 2.2), R.uniform(0.3, 0.6), s), (x, y, s * 0.3), iceb if j % 2 else snow,
                      rot=(R.uniform(-0.5, 0.5), R.uniform(-0.6, 0.6), R.uniform(0, math.pi)))
            T.ink(blk, 0.01)
    # far horizon: jagged ice ridges all around (white snow caps on pale-cyan ice), so no shot ever sees an edge
    for i in range(26):
        a = i / 26 * math.tau + R.uniform(-0.05, 0.05); d = size * 0.42
        hgt = R.uniform(3, 8)
        b = jag_ridge(f'horizon{i}', R.uniform(16, 30), R.uniform(5, 10), hgt, R, iceb,
                      T.toon('snow_top', (0.98, 0.99, 1.0), shade=0.95), loc=(math.cos(a) * d, math.sin(a) * d, 0.0),
                      rot=(0, 0, a + math.pi / 2 + R.uniform(-0.3, 0.3)))
        for o in (b, *b.children): o.visible_shadow = False
    return W


def jag_ridge(name, w, dpt, hgt, R, side_m, top_m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    """An irregular, jagged ice ridge (not a box): a saw-tooth prism of pale-cyan ice with a white snow cap
    following its peaks on both long faces. Local X runs along the ridge; base sunk 1 m into the ground."""
    k = max(5, int(w / 2.2)); prof = []
    for j in range(k + 1):
        x = -w / 2 + w * j / k + (R.uniform(-0.6, 0.6) if 0 < j < k else 0.0)
        z = hgt * (R.uniform(0.7, 1.0) if j % 2 == 0 else R.uniform(0.3, 0.55)) if 0 < j < k else hgt * 0.12
        prof.append((x, z))
    bm = bmesh.new()
    def ring(y, sc): return ([bm.verts.new((-w / 2, y, -1.0))] + [bm.verts.new((x, y, z * sc)) for x, z in prof]
                             + [bm.verts.new((w / 2, y, -1.0))])
    fr, bk = ring(-dpt / 2, 1.0), ring(dpt / 2, 0.92)
    bm.faces.new(fr); bm.faces.new(bk); n = len(fr)
    for j in range(n): bm.faces.new((fr[j], fr[(j + 1) % n], bk[(j + 1) % n], bk[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh(name, bm, side_m, parent, loc, False); o.rotation_euler = rot
    for y, sc, nm in ((-dpt / 2 - 0.08, 1.0, 'a'), (dpt / 2 + 0.08, 0.92, 'b')):     # snow caps: the top ~30 % of each peak
        cb = bmesh.new()
        top = [cb.verts.new((x, y, z * sc)) for x, z in prof]
        low = [cb.verts.new((x, y, z * sc - max(0.5, 0.3 * z * sc))) for x, z in reversed(prof)]
        cb.faces.new(top + low)
        mesh(f'{name}_cap{nm}', cb, top_m, o, (0, 0, 0), False)
    return o


def sky_time(t, keys, sun=None):
    """keys = [(t, sky sRGB, sun elevation deg, sun yaw deg), ...] -> sky colour + sun direction.
    (Toon materials are flat, so night darkness comes from the post grade in style.json; this sets the sky and
    the side the shadows fall to.)"""
    col = keys_value(t, [(k[0], tuple(k[1])) for k in keys])
    T.sky(col)
    sun = sun or O.get('sun') or bpy.data.objects.get('sun')
    if sun:
        el = keys_value(t, [(k[0], k[2]) for k in keys]); yaw = keys_value(t, [(k[0], k[3]) for k in keys])
        sun.rotation_euler = Euler((math.radians(90 - el), 0, math.radians(yaw)))


def aurora_mat(name, green=(0.235, 1.0, 0.627), fringe=(0.878, 0.298, 1.0), top=(0.18, 0.9, 0.9), strength=2.4):
    """Aurora curtain: pink/purple fringe at the bottom edge, mostly green, cyan high up, vertical rays,
    fading out upward (Generated coords: X along the curtain, Z up it)."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sx.inputs[0])
    cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    e[0].position = 0.0; e[0].color = (*T.lin(fringe), 1); e[1].position = 0.6; e[1].color = (*T.lin(top), 1)
    g1 = e.new(0.12); g1.color = (*T.lin(green), 1); g2 = e.new(0.4); g2.color = (*T.lin(green), 1)
    L(sx.outputs['Z'], cr.inputs[0])
    ar = nt.nodes.new('ShaderNodeValToRGB'); a = ar.color_ramp.elements          # alpha: solid low, fades upward
    a[0].position = 0.0; a[0].color = (0.85, 0.85, 0.85, 1); a[1].position = 1.0; a[1].color = (0, 0, 0, 1)
    a2 = a.new(0.3); a2.color = (0.7, 0.7, 0.7, 1); L(sx.outputs['Z'], ar.inputs[0])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'     # vertical rays
    wv.inputs['Scale'].default_value = 26.0; wv.inputs['Distortion'].default_value = 7.0; wv.inputs['Detail'].default_value = 2.0
    L(tc.outputs['Generated'], wv.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.4; mr.inputs['To Max'].default_value = 1.0
    L(wv.outputs['Fac'], mr.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L(ar.outputs['Color'], mul.inputs[0]); L(mr.outputs[0], mul.inputs[1])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[1].default_value = strength; L(cr.outputs['Color'], em.inputs[0])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    L(mul.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2])
    out = nt.nodes.new('ShaderNodeOutputMaterial'); L(mx.outputs[0], out.inputs[0])
    for k, v in (('blend_method', 'BLEND'), ('surface_render_method', 'BLENDED')):
        try: setattr(m, k, v)
        except Exception: pass
    return m


def aurora(name='aurora', center=(0, 120, 30), width=160, n=3, col=(0.235, 1.0, 0.627), col2=(0.18, 0.9, 0.9), col3=(0.878, 0.298, 1.0)):
    """Three wavy aurora CURTAINS high in the sky: tall, rippling bottom edge, green with a pink/purple fringe,
    vertical rays, fading upward. aurora_wave() folds them over time."""
    g = empty(name, center)
    for i in range(n):
        bm = bmesh.new(); seg = 120; top = []; bot = []
        for j in range(seg + 1):
            x = -width / 2 + width * j / seg
            zb = 2.5 * math.sin(x * 0.06 + i * 2.1) + 1.2 * math.sin(x * 0.17 + i)
            zt = 30 + 6 * i + 5 * math.sin(x * 0.035 + i * 1.3)
            bot.append(bm.verts.new((x, i * 14, zb))); top.append(bm.verts.new((x, i * 14, zt)))
        for j in range(seg): bm.faces.new((bot[j], bot[j + 1], top[j + 1], top[j]))
        o = mesh(f'{name}{i}', bm, aurora_mat(f'{name}_m{i}', green=col if i != 1 else (0.2, 0.95, 0.75), fringe=col3), g, smooth_shade=True)
        T.noink(o); o.visible_shadow = False; o['seed'] = i * 1.7; o['row'] = i * 14.0
    return g


def aurora_wave(g, t, on=True):
    show(g, on)
    if not on: return
    for o in g.children:
        me = o.data; s = o['seed']
        for v in me.vertices:
            x0 = v.co.x
            v.co.y = o.get('row', 0.0) + 4.0 * math.sin(x0 * 0.05 + t * 0.45 + s) + 2.0 * math.sin(x0 * 0.13 - t * 0.7)


# ================================================================== effects
def snow_pile(name, root, bone=('spine', 'Spine', 'back'), size=(1.0, 0.55, 0.2), offset=(0, 0, 0.32)):
    """Snow cap that sits on the animal's back (parented to a spine bone). snow_pile_level() grows it."""
    arm, pb = find_bone(root, bone)
    m = T.toon('snowcap', (0.98, 0.99, 1.0), shade=0.86)
    o = sphere(name, 0.5, (0, 0, 0), m, seg=20, scale=size)
    if pb:
        o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = pb.name
    o.location = offset; o['full'] = list(size); T.ink(o, 0.006)
    return o


def snow_pile_level(o, t, keys):
    """keys [(t, 0..1)]; steps when keys jump (the time-jump hook), 0 hides it"""
    k = keys_value(t, keys); f = o['full']
    o.hide_render = k < 0.02
    o.scale = (f[0] * (0.6 + 0.4 * k), f[1] * (0.6 + 0.4 * k), max(1e-3, f[2] * k))


def burst_build(name, n=60, col=(1, 1, 1), size=(0.03, 0.08), seed=1):
    """A pool of snow grains for snow_burst()."""
    R = random.Random(seed); g = empty(name)
    m = T.toon(name + '_m', col, shade=0.9)
    for i in range(n):
        p = sphere(f'{name}_{i}', R.uniform(*size), (0, 0, 0), m, g, seg=6)
        p['v'] = (R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(0.6, 1.4)); p['s'] = R.uniform(0.6, 1.4)
        p.visible_shadow = False
    T.noink(*g.children)
    return g


def snow_burst(g, t, t0, loc, power=3.0, dur=0.9, dir=(0, 0, 0)):
    """Snow grains thrown up from loc at t0, falling with gravity, shrinking away (pure function of t)."""
    u = t - t0
    on = 0 <= u <= dur; show(g, on)
    if not on: return
    for p in g.children:
        vx, vy, vz = p['v']
        vx = vx * power * 0.5 + dir[0]; vy = vy * power * 0.5 + dir[1]; vz = vz * power
        z = loc[2] + vz * u - 4.9 * u * u
        p.location = (loc[0] + vx * u, loc[1] + vy * u, max(loc[2], z))
        k = max(0.0, 1 - u / dur) * p['s']; p.scale = (k, k, k)


def puffs_build(name, n=14, col=(1, 1, 1), alpha=0.6, r=0.12, seed=2):
    """Pool of soft puffs (steam, breath, smoke, smell clouds: pass the colour)."""
    R = random.Random(seed); g = empty(name)
    m = emit_mat(name + '_m', col, 1.0, alpha)
    for i in range(n):
        p = sphere(f'{name}_{i}', r, (0, 0, 0), m, g, seg=10)
        p['ph'] = i / n; p['dx'] = R.uniform(-1, 1); p['dy'] = R.uniform(-1, 1); p['s'] = R.uniform(0.7, 1.3)
        p.visible_shadow = False
    T.noink(*g.children)
    return g


def puffs(g, t, loc, on=True, rise=0.6, spread=0.25, life=2.0, grow=2.5, wind=(0, 0, 0), path=None, t0=0.0):
    """Puffs rising from loc and drifting with wind, each born, growing and fading (looping, pure function of t).
    path = [(x, y, z), ...] makes them travel along a curve instead (the smell crossing the ice), life = travel time."""
    show(g, on)
    if not on: return
    for p in g.children:
        u = ((t - t0) / life + p['ph']) % 1.0
        if path:
            L = sum(_seglens(path)); q, _ = path_point(path, u * L)
            x, y, z = q[0] + p['dx'] * spread, q[1] + p['dy'] * spread, q[2] + 0.3 * math.sin(u * 9 + p['ph'] * 6)
        else:
            x = loc[0] + p['dx'] * spread * u + wind[0] * u * life
            y = loc[1] + p['dy'] * spread * u + wind[1] * u * life
            z = loc[2] + rise * u * life + wind[2] * u * life
        p.location = (x, y, z)
        k = p['s'] * (0.3 + grow * u) * math.sin(math.pi * min(1.0, u * 1.15))
        p.scale = (max(k, 1e-3),) * 3


def xray_build(name, root, col=(1.0, 0.85, 0.3)):
    """See-through glowing copy of every body mesh of an animal (shares the armature, so it moves with the clips).
    xray() fades it in and heats it yellow -> orange -> red."""
    m = emit_mat(name + '_m', col, 1.4, 0.7)
    out = []
    for o in [c for c in root.children_recursive if c.type == 'MESH' and not c.hide_render]:
        x = o.copy(); x.data = o.data; x.name = f'{name}_{o.name}'
        bpy.context.scene.collection.objects.link(x)
        x.material_slots and None
        x.data = o.data.copy()
        x.data.materials.clear(); x.data.materials.append(m)
        x.hide_render = True; x.visible_shadow = False; out.append(x); O[x.name] = x
    T.noink(*out)
    return {'objs': out, 'mat': m, 'body': [c for c in root.children_recursive if c.type == 'MESH']}


def xray(X, t, t0, t1, heat_keys=((0, 0.0), (1, 1.0))):
    on = t0 <= t < t1
    for o in X['objs']: o.hide_render = not on
    for o in X['body']:
        if 'hidden_by_x' not in o: o['hidden_by_x'] = bool(o.hide_render)
        o.hide_render = on or o['hidden_by_x']
    if not on: return
    u = clamp01((t - t0) / max(1e-6, t1 - t0)); h = keys_value(u, list(heat_keys))
    col = keys_value(h, [(0.0, (1.0, 0.92, 0.35)), (0.5, (1.0, 0.55, 0.15)), (1.0, (1.0, 0.15, 0.10))])
    set_emit(X['mat'], col, 1.2 + 1.4 * h)


def frost_build(name, root, bone=('hand_r', 'hand.R', 'Hand_R', 'hand'), n=22, seed=4):
    """Frost crystals on a hand (or any bone). frost() grows them."""
    arm, pb = find_bone(root, bone); R = random.Random(seed)
    g = empty(name)
    if pb: g.parent = arm; g.parent_type = 'BONE'; g.parent_bone = pb.name
    m = T.toon(name + '_m', (0.92, 0.97, 1.0), shade=0.9); w = T.toon(name + '_white', (1, 1, 1), shade=0.95)
    cap = sphere(name + '_cap', 0.055, (0, 0.05, 0), w, g, seg=12, scale=(1, 1.4, 0.8)); cap['cap'] = 1
    for i in range(n):
        d = cyl(f'{name}_{i}', 0.006, 0.03, (R.uniform(-0.04, 0.04), R.uniform(0.0, 0.11), R.uniform(-0.03, 0.03)), m, g, seg=4,
                rot=(R.uniform(0, 3), R.uniform(0, 3), R.uniform(0, 3)), r2=0.0)
        d['at'] = R.uniform(0, 1)
    T.noink(*g.children)
    return g


def frost(g, t, t0, t1):
    u = clamp01((t - t0) / max(1e-6, t1 - t0)); show(g, u > 0)
    for c in g.children:
        if c.get('cap'): k = smooth(u) * 0.9; c.scale = (k, 1.4 * k, 0.8 * k); continue
        k = smooth((u - c['at'] * 0.7) / 0.3); c.scale = (max(k, 1e-3),) * 3


def footprints(name, pts, step=0.7, width=0.35, size=0.16, z=0.012):
    """Paw prints along a path (alternating left/right). footprints_upto() shows them as the walker passes."""
    g = empty(name); m = T.toon(name + '_m', (0.70, 0.80, 0.92), shade=0.9)
    L = sum(_seglens(pts)); n = int(L / step)
    for i in range(n):
        p, h = path_point(pts, i * step); s = 1 if i % 2 else -1
        x = p[0] - math.sin(h) * width * 0.5 * s; y = p[1] + math.cos(h) * width * 0.5 * s
        pad = cyl(f'{name}_{i}', size, 0.01, (x, y, z), m, g, seg=14); pad.scale = (1.25, 1, 1); pad.rotation_euler = (0, 0, h)
        pad['s'] = i * step; pad.visible_shadow = False
    T.noink(*g.children)
    g['L'] = L
    return g


def footprints_upto(g, s_done, on=True):
    for c in g.children: c.hide_render = (not on) or c['s'] > s_done


def flare_build(name='flare'):
    g = empty(name)
    head = sphere(name + '_head', 0.08, (0, 0, 0), emit_mat(name + '_hot', (1.0, 0.35, 0.25), 8.0), g, seg=12)
    L = bpy.data.lights.new(name + '_light', 'POINT'); L.color = (1.0, 0.25, 0.2); L.energy = 0
    lo = bpy.data.objects.new(name + '_light', L); bpy.context.scene.collection.objects.link(lo); lo.parent = g; O[lo.name] = lo
    T.noink(head)
    hot = emit_mat(name + '_trail_m', (1.0, 0.42, 0.12), 6.0)          # the bright red-orange streak along the arc
    tr = empty(name + '_trail'); trail = [sphere(f'{name}_tr{i}', 0.075, (0, 0, -50), hot, tr, seg=10) for i in range(36)]
    halo = sphere(name + '_halo', 0.9, (0, 0, -50), emit_mat(name + '_halo_m', (1.0, 0.3, 0.15), 3.0, 0.35), None, seg=20)
    T.noink(halo, *trail); halo.visible_shadow = False
    for o in trail: o.visible_shadow = False
    return {'g': g, 'head': head, 'light': lo, 'trail': trail, 'halo': halo,
            'smoke': puffs_build(name + '_smoke', 18, (1.0, 0.55, 0.45), 0.5, 0.18, 9),
            'sparks': burst_build(name + '_sparks', 40, (1.0, 0.6, 0.3), (0.015, 0.03), 7)}


def throw_pos(t, t0, t1, p0, p1, height=2.5):
    if t < t0: return None
    u = min(1.0, (t - t0) / max(1e-6, t1 - t0))
    return (lerp(p0[0], p1[0], u), lerp(p0[1], p1[1], u), lerp(p0[2], p1[2], u) + 4 * height * u * (1 - u), u)


def flare(Fl, t, t0, t1, p0, p1, height=3.0, burn=4.0):
    """Fired at t0 from p0 (the gun), lands at t1 on p1 (the snow BETWEEN the people and the bear), burns `burn` s:
    bright red light, sparks at landing, smoke rising. Before t0 everything is hidden."""
    on = t0 <= t <= t1 + burn; show(Fl['g'], on)
    n = len(Fl['trail'])
    for i, o in enumerate(Fl['trail']):                # streak: drawn behind the flare, fades 1.2 s after it lands
        k = i / (n - 1); tk = t0 + (t1 - t0) * k
        vis = tk <= t < t1 + 1.2
        o.hide_render = not vis
        if vis:
            o.location = throw_pos(tk, t0, t1, p0, p1, height)[:3]
            f = 1.0 if t < t1 else max(0.05, 1 - (t - t1) / 1.2); o.scale = (f, f, f)
    hv = t1 <= t <= t1 + burn; Fl['halo'].hide_render = not hv
    if hv:
        Fl['halo'].location = (p1[0], p1[1], p1[2] + 0.3); k = min(1.0, (t - t1) / 0.25) * (1 + 0.1 * math.sin(t * 30))
        Fl['halo'].scale = (k, k, k * 0.7)
    if not on:
        show(Fl['smoke'], False); show(Fl['sparks'], False); Fl['light'].data.energy = 0; return
    p = throw_pos(t, t0, t1, p0, p1, height)
    Fl['g'].location = p[:3]
    land = t >= t1
    Fl['light'].data.energy = (4000 if land else 1500) * (1 + 0.15 * math.sin(t * 40))
    trail = [throw_pos(t0 + (t1 - t0) * k, t0, t1, p0, p1, height)[:3] for k in (0, 0.25, 0.5, 0.75, 1.0)]
    if not land: puffs(Fl['smoke'], t, None, True, life=max(0.3, t - t0 + 0.2), path=trail[:max(2, int(1 + 4 * p[3]))], t0=t0, spread=0.15)
    else: puffs(Fl['smoke'], t, p1, True, rise=0.9, spread=0.5, life=2.2, grow=3.0, wind=(0.3, 0, 0))
    snow_burst(Fl['sparks'], t, t1, p1, power=3.0, dur=0.8)


def wobble(o, t, amp=(4, 3, 0.03), hz=2.3, on=True):
    """Tent / flag shaking in the wind (rotation degrees x, y + scale pulse)."""
    if not on: o.delta_rotation_euler = (0, 0, 0); o.delta_scale = (1, 1, 1); return
    n1 = math.sin(t * hz * math.tau) + 0.5 * math.sin(t * hz * 2.7 * math.tau + 1.3)
    n2 = math.sin(t * hz * 1.3 * math.tau + 0.7)
    o.delta_rotation_euler = (math.radians(amp[0] * n1), math.radians(amp[1] * n2), 0)
    o.delta_scale = (1 + amp[2] * n2, 1 - amp[2] * n1, 1)


# ================================================================== props
PAL = dict(orange=(0.949, 0.549, 0.157), teal=(0.122, 0.639, 0.604), mustard=(0.949, 0.761, 0.188), navy=(0.149, 0.196, 0.302),
           wood=(0.541, 0.353, 0.231), steel=(0.604, 0.647, 0.694))     # the fixed prop palette (2-tone toon + ink)


def _arc(name, pts, rad, m, parent):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = rad; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    o = _link(bpy.data.objects.new(name, cu)); o.data.materials.append(m); o.parent = parent; return o


def tent(name, loc, col=PAL['orange'], heading=0.0):
    """Small dome tent (orange), door on the +X side, glowing inside at night (tent_glow())."""
    g = empty(name, loc); g.rotation_euler = (0, 0, math.radians(heading))
    m = T.toon(name + '_m', col); dark = T.toon(name + '_door', (0.62, 0.28, 0.08))
    body = sphere(name + '_body', 1.0, (0, 0, 0), m, g, seg=24, scale=(1.3, 1.1, 0.95))
    T.ink(body, 0.01)
    door = sphere(name + '_dooro', 0.5, (1.2, 0, 0.3), dark, g, seg=16, scale=(0.15, 1, 1.25)); T.ink(door, 0.006)
    pole = T.toon(name + '_pole', PAL['navy'])
    for k, ps in enumerate((math.radians(40), math.radians(-40))):     # 2 crossing poles over the dome
        pts = []
        for i in range(25):
            ph = math.pi * i / 24; cx = math.cos(ph)
            pts.append((1.3 * 1.02 * cx * math.cos(ps), 1.1 * 1.02 * cx * math.sin(ps), 0.95 * 1.02 * math.sin(ph)))
        _arc(f'{name}_pole{k}', pts, 0.022, pole, g)
    rope = T.toon('rope', (0.9, 0.9, 0.85))
    for i, a in enumerate((0.6, 2.5, 3.8, 5.6)):         # guy lines from the dome to pegs in the snow
        top = (math.cos(a) * 1.3 * 0.75, math.sin(a) * 1.1 * 0.75, 0.6); peg = (math.cos(a) * 2.1, math.sin(a) * 1.8, 0.02)
        _arc(f'{name}_guy{i}', [top, peg], 0.008, rope, g)
    glow = sphere(name + '_glow', 1.02, (0, 0, 0), emit_mat(name + '_glowm', (1.0, 0.55, 0.2), 1.6, 0.45), g, seg=24, scale=(1.3, 1.1, 0.95))
    glow.hide_render = True; T.noink(glow); O[name + '_glow'] = glow
    return g


def stove(name, loc):
    """small camp stove (steel, navy legs) with a blue-orange flame ring; a steel pot of yellow noodles + a fork on it"""
    g = empty(name, loc); metal = T.toon('stove_m', PAL['steel']); pot = T.toon('pot_m', PAL['steel'], shade=0.66)
    navy = T.toon('stove_leg', PAL['navy']); noodle = T.toon('noodle', PAL['mustard'])
    cyl(name + '_base', 0.1, 0.05, (0, 0, 0.075), navy, g)
    for i in range(3):
        a = i * math.tau / 3; cyl(f'{name}_leg{i}', 0.012, 0.1, (math.cos(a) * 0.09, math.sin(a) * 0.09, 0.05), navy, g, seg=6)
    rings = [torus(name + '_flameb', 0.075, 0.014, (0, 0, 0.115), emit_mat('flame', (0.35, 0.6, 1.0), 3.0), g),
             torus(name + '_flameo', 0.05, 0.012, (0, 0, 0.125), emit_mat('flame_o', (1.0, 0.55, 0.15), 3.0), g)]
    cyl(name + '_pot', 0.13, 0.14, (0, 0, 0.2), pot, g, seg=28)
    for sg in (1, -1): box(f'{name}_handle{sg}', (0.06, 0.03, 0.02), (sg * 0.16, 0, 0.25), navy, g)
    cyl(name + '_noodles', 0.118, 0.01, (0, 0, 0.268), noodle, g, seg=28)
    for i in range(5):                                    # noodle loops at the rim
        a = i * 1.3; torus(f'{name}_nl{i}', 0.035, 0.008, (math.cos(a) * 0.06, math.sin(a) * 0.06, 0.275), noodle, g)
    fk = cyl(name + '_fork', 0.008, 0.22, (0.05, 0.02, 0.33), metal, g, rot=(0.0, 0.45, 0.3), seg=6)
    # (no pot lid: leaned under the pot it read as a grey disc / a foot in s15, L10)
    for o in g.children_recursive:
        if o not in rings and o.type == 'MESH': T.ink(o, 0.004)
    T.noink(*rings)
    return g


def food_box(name, loc):
    g = empty(name, loc)
    """the food: a teal cooler with a white lid and handles"""
    T.ink(box(name + '_b', (0.6, 0.4, 0.35), (0, 0, 0.175), T.toon('foodbox', PAL['teal']), g), 0.006)
    T.ink(box(name + '_lid', (0.63, 0.43, 0.06), (0, 0, 0.375), T.toon('foodlid', (0.97, 0.97, 0.96)), g), 0.006)
    for sg in (1, -1): T.ink(box(f'{name}_h{sg}', (0.04, 0.16, 0.04), (sg * 0.32, 0, 0.3), T.toon('stove_leg', PAL['navy']), g), 0.004)
    for sg, rz in ((-1, 0), (1, 180)):                    # FOOD painted on both long sides: you know what it is at a glance
        T.ink(box(f'{name}_panel{sg}', (0.44, 0.006, 0.17), (0, sg * 0.203, 0.18), emit_mat('food_panel', (0.99, 0.98, 0.95)), g), 0.003)
        label(f'{name}_word{sg}', 'FOOD', 0.12, (0, sg * 0.208, 0.18), (90, 0, rz), (0.86, 0.12, 0.1), g)
    return g


def label(name, text, size, loc, rot_deg, col, parent=None, emit=False):
    """Bold painted words on a prop (FOOD on the cooler): readable at a glance. rot (90,0,0) faces -Y."""
    import os
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = text; cu.size = size; cu.extrude = size * 0.02
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'Poppins-Bold.ttf')
    if os.path.exists(f): cu.font = bpy.data.fonts.load(f, check_existing=True)
    o = _link(bpy.data.objects.new(name, cu)); o.parent = parent; o.location = loc
    o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    cu.materials.append(emit_mat(name + '_m', col, 1.0) if emit else T.toon(name + '_m', col, shade=0.85))
    T.noink(o); o.visible_shadow = False; return o


def flare_pistol(name, s=1.25):
    """A real orange FLARE GUN: fat short barrel with a black muzzle and the red cartridge inside, a hump body,
    black angled grip, trigger guard + trigger, hammer. Barrel along local +Y (as held)."""
    org = T.toon('flaregun', (0.98, 0.45, 0.08)); blk = T.toon('flaregun_grip', (0.08, 0.08, 0.1))
    red = T.toon('flare_cart', (0.85, 0.08, 0.1))
    g = box(name, (0.07 * s, 0.13 * s, 0.085 * s), (0, 0, 0), org)                                  # receiver
    cyl(name + '_barrel', 0.046 * s, 0.2 * s, (0, 0.13 * s, 0.012 * s), org, g, (math.radians(90), 0, 0), 20)
    torus(name + '_muzzle', 0.046 * s, 0.011 * s, (0, 0.232 * s, 0.012 * s), blk, g, rot=(math.radians(90), 0, 0), seg=20, seg2=8)
    cyl(name + '_bore', 0.032 * s, 0.01 * s, (0, 0.226 * s, 0.012 * s), red, g, (math.radians(90), 0, 0), 16)   # the cartridge
    gp = box(name + '_grip', (0.058 * s, 0.065 * s, 0.15 * s), (0, -0.055 * s, -0.095 * s), blk, g); gp.rotation_euler = (math.radians(-18), 0, 0)
    torus(name + '_guard', 0.034 * s, 0.007 * s, (0, 0.005 * s, -0.06 * s), blk, g, rot=(0, math.radians(90), 0), seg=16, seg2=6)
    box(name + '_trig', (0.012 * s, 0.012 * s, 0.035 * s), (0, 0.0, -0.055 * s), blk, g)
    box(name + '_hammer', (0.02 * s, 0.03 * s, 0.03 * s), (0, -0.07 * s, 0.05 * s), blk, g)
    for o in [g] + list(g.children):
        if o.name.endswith(('_bore', '_trig')): continue
        T.ink(o, 0.004)
    return g


def phone_prop(name):
    """Smartphone: dark rounded case, a BRIGHT screen on the front (sky + app icons) and a camera bump with two
    lenses on the back, so it reads from either side. Thin along local X, tall along Z."""
    case = T.toon('phone', (0.12, 0.13, 0.2))
    g = box(name, (0.014, 0.078, 0.155), (0, 0, 0), case)
    bv = g.modifiers.new('round', 'BEVEL'); bv.width = 0.01; bv.segments = 4
    scr = box(name + '_screen', (0.002, 0.068, 0.138), (0.0075, 0, 0), emit_mat('phone_screen', (0.45, 0.78, 1.0), 1.4), g)
    for k, c in enumerate(((1.0, 0.45, 0.3), (0.3, 0.85, 0.5), (1.0, 0.8, 0.2), (0.85, 0.4, 0.95))):   # 4 app icons
        box(f'{name}_app{k}', (0.002, 0.014, 0.014), (0.0088, -0.018 + 0.024 * (k % 2), 0.035 - 0.024 * (k // 2)), emit_mat(f'phone_app{k}', c, 1.2), g)
    bump = box(name + '_bump', (0.004, 0.032, 0.032), (-0.009, 0.016, 0.05), T.toon('phone_bump', (0.05, 0.05, 0.06)), g)
    for k, dz in enumerate((0.008, -0.008)):
        cyl(f'{name}_lens{k}', 0.006, 0.004, (-0.0115, 0.016, 0.05 + dz), T.toon('phone_lens', (0.25, 0.45, 0.75)), g, (0, math.radians(90), 0), 12)
    T.ink(g, 0.003); T.noink(scr)
    return g


def duffel(name, loc=(0, 0, 0)):
    """A navy DUFFEL BAG (not a box): rounded body, orange zip along the top, two black carry handles, a side pocket."""
    nav = T.toon('bag', (0.13, 0.2, 0.36)); org = T.toon('bag_flap', (0.98, 0.5, 0.12)); blk = T.toon('bag_strap', (0.08, 0.08, 0.1))
    g = cyl(name, 0.15, 0.4, loc, nav, None, (0, math.radians(90), 0), 24)
    for sg in (1, -1): sphere(f'{name}_end{sg}', 0.15, (0, 0, sg * 0.2), nav, g, (1, 1, 0.45), 16)       # rounded ends (local Z = bag axis)
    box(name + '_zip', (0.025, 0.02, 0.38), (-0.148, 0, 0), org, g)                                       # along the top
    for sg in (1, -1):
        torus(f'{name}_handle{sg}', 0.07, 0.012, (-0.15, 0, sg * 0.08), blk, g, rot=(0, 0, 0), seg=20, seg2=6)
    box(name + '_pocket', (0.12, 0.012, 0.16), (0.02, -0.152, 0), org, g)
    for o in [g] + list(g.children): T.ink(o, 0.005)
    return g


def crate(name, loc, parent=None, size=(0.7, 0.5, 0.4)):
    """supply crate: wood brown with darker slats"""
    g = empty(name, loc, parent); sx, sy, sz = size
    T.ink(box(name + '_b', size, (0, 0, sz / 2), T.toon('crate', PAL['wood']), g), 0.005)
    dk = T.toon('crate_slat', tuple(c * 0.62 for c in PAL['wood']))
    for k in range(3):
        z = sz * (0.2 + 0.3 * k)
        T.ink(box(f'{name}_s{k}', (sx + 0.02, sy + 0.02, 0.035), (0, 0, z), dk, g), 0.003)
    return g


def sled(name, loc):
    """orange sled with steel runners, carrying a crate, a teal cooler and a navy bag"""
    g = empty(name, loc); org = T.toon('sled', PAL['orange']); st = T.toon('stove_m', PAL['steel'])
    T.ink(box(name + '_bed', (2.2, 0.75, 0.12), (0, 0, 0.2), org, g), 0.006)
    T.ink(box(name + '_nose', (0.3, 0.75, 0.12), (1.18, 0, 0.3), org, g, rot=(0, -0.6, 0)), 0.006)
    for sg in (1, -1):
        T.ink(box(f'{name}_run{sg}', (2.4, 0.05, 0.04), (0, sg * 0.33, 0.03), st, g), 0.004)
        for k in range(3): box(f'{name}_post{sg}{k}', (0.04, 0.04, 0.14), (-0.8 + 0.8 * k, sg * 0.33, 0.11), st, g)
    crate(name + '_crate', (-0.5, 0, 0.26), g, (0.7, 0.55, 0.42))
    c = box(name + '_cool', (0.5, 0.45, 0.32), (0.35, 0, 0.42), T.toon('foodbox', PAL['teal']), g); T.ink(c, 0.005)
    T.ink(box(name + '_coollid', (0.52, 0.47, 0.05), (0.35, 0, 0.6), T.toon('foodlid', (0.97, 0.97, 0.96)), g), 0.005)
    T.ink(box(name + '_bag', (0.4, 0.4, 0.3), (0.85, 0, 0.41), T.toon('bag', PAL['navy']), g), 0.005)
    return g


def snow_house(name, loc, r=1.7, rings=6, blocks0=16, heading=0.0):
    """Snow house of separate blocks (spiral), each on its own empty so it can fly in (M.fly_in) in order.
    The FRONT half (local -Y) blocks are tagged 'front' so the cut-away shot simply hides them (no boolean).
    The entrance tunnel trench is dug LOWER than the floor (the cold trap). Returns dict."""
    g = empty(name, loc); g.rotation_euler = (0, 0, math.radians(heading))
    m = T.toon('snowblock', (0.96, 0.98, 1.0), shade=0.82); seam = T.toon('snowseam', (0.80, 0.88, 0.97))
    blocks = []
    for ring in range(rings):
        el = (ring + 0.5) / rings * (math.pi / 2) * 0.92
        rr = r * math.cos(el); zz = r * math.sin(el)
        n = max(4, int(blocks0 * math.cos(el)))
        for i in range(n):
            a = (i + 0.5 * (ring % 2)) / n * math.tau
            if ring < 2 and abs(((a - 0.0 + math.pi) % math.tau) - math.pi) < 0.32: continue      # door gap on +X
            pv = empty(f'{name}_p{ring}_{i}', (math.cos(a) * rr, math.sin(a) * rr, zz), g)
            pv.rotation_euler = (0, math.pi / 2 - el, a)
            b = box(f'{name}_b{ring}_{i}', (0.28, 2 * math.pi * rr / n * 0.95, r * 1.45 / rings), (0, 0, 0), m, pv)
            T.ink(b, 0.006)
            pv['front'] = math.sin(a) < -0.05; pv['order'] = len(blocks); blocks.append(pv)
            pv['home'] = list(pv.location); pv['rot'] = list(pv.rotation_euler)
    cap = empty(name + '_cap', (0, 0, r * 0.99), g)
    T.ink(sphere(name + '_capb', r * 0.25, (0, 0, 0), m, cap, seg=12, scale=(1, 1, 0.4)), 0.006); cap['order'] = len(blocks); blocks.append(cap)
    cap['front'] = False; cap['home'] = list(cap.location); cap['rot'] = [0, 0, 0]
    floor = cyl(name + '_bench', r * 0.85, 0.5, (-0.2, 0, 0.25), T.toon('bench', (0.90, 0.94, 1.0)), g, seg=28)   # raised sleeping bench
    trench = empty(name + '_trench', (r + 0.9, 0, 0), g)
    tr = box(name + '_trenchb', (2.4, 0.9, 0.6), (0, 0, -0.3), T.toon('trench', (0.70, 0.82, 0.96)), trench)
    T.ink(tr, 0.006)
    return {'g': g, 'blocks': blocks, 'trench': trench, 'bench': floor, 'r': r}


def arrow3d(name, length, col, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), r=0.04):
    g = empty(name, loc, parent); g.rotation_euler = rot; m = T.toon(name + '_m', col, shade=0.85)
    cyl(name + '_s', r, length * 0.7, (0, 0, length * 0.35), m, g, seg=10)
    cyl(name + '_h', r * 2.6, length * 0.3, (0, 0, length * 0.85), m, g, seg=12, r2=0.0)
    for c in g.children: T.ink(c, 0.004)
    return g


def icon_prop(name, kind, parent=None, loc=(0, 0, 0), s=0.25, card=True, card_col=(1, 1, 1)):
    """Icons for the ending ring of rules (food box, layers, snow house, flare, binoculars). Each sits on a WHITE
    round card with an ink outline; the card lies in the local XZ plane facing -Y (turn -Y to the camera)."""
    g = empty(name, loc, parent); d = -0.03                     # symbol just in front of the card (-Y)
    def ik(o, w=0.004): T.ink(o, w); return o
    if card: ik(cyl(name + '_card', s * 0.85, s * 0.04, (0, 0, 0), emit_mat('i_card_%02x%02x%02x' % tuple(int(255 * c) for c in card_col), card_col), g, rot=(math.pi / 2, 0, 0), seg=32), 0.006)
    if kind == 'food':                                          # the teal food cooler, white lid, FOOD written on it
        ik(box(name + '_a', (s * 0.95, s * 0.2, s * 0.55), (0, d, -s * 0.1), T.toon('foodbox', PAL['teal']), g))
        ik(box(name + '_b', (s * 1.0, s * 0.22, s * 0.16), (0, d - 0.005, s * 0.25), T.toon('foodlid', (0.97, 0.97, 0.96)), g))
        box(name + '_p', (s * 0.78, s * 0.02, s * 0.26), (0, d - s * 0.11, -s * 0.1), emit_mat('food_panel', (0.99, 0.98, 0.95)), g)
        label(name + '_w', 'FOOD', s * 0.2, (0, d - s * 0.125, -s * 0.1), (90, 0, 0), (0.86, 0.12, 0.1), g)
    elif kind == 'layers':                                      # 3 stacked parka bands: shell, fleece, base layer
        for i, c in enumerate(((0.88, 0.22, 0.20), (0.95, 0.80, 0.30), (0.95, 0.95, 0.95))):
            ik(box(f'{name}_{i}', (s * (1.1 - 0.12 * i), s * 0.2, s * 0.26), (0, d - 0.01 * i, s * (0.3 - 0.3 * i)), T.toon(f'i_l{i}', c), g))
    elif kind == 'house':                                       # mini snow dome with a dark door and the dug trench
        dome = ik(sphere(name + '_a', s * 0.55, (0, d, -s * 0.25), T.toon('i_house', (0.92, 0.96, 1.0)), g, seg=20, scale=(1, 0.35, 0.9)))
        T.noink(dome)
        ik(sphere(name + '_door', s * 0.18, (0, d - s * 0.2, -s * 0.33), T.toon('i_door', (0.12, 0.16, 0.3)), g, seg=12, scale=(1, 0.3, 1.1)))
        ik(box(name + '_base', (s * 1.3, s * 0.2, s * 0.06), (0, d, -s * 0.5), T.toon('i_snow', (0.75, 0.86, 0.98)), g))
    elif kind == 'flare':                                       # a RED flare stick with a bright flame and sparks
        ik(cyl(name + '_a', s * 0.11, s * 0.7, (0, d, -s * 0.25), T.toon('i_flarestick', (0.88, 0.1, 0.12)), g, seg=12))
        ik(cyl(name + '_cap', s * 0.12, s * 0.08, (0, d, s * 0.12), T.toon('i_flarecap', (0.1, 0.1, 0.12)), g, seg=12))
        T.noink(sphere(name + '_f', s * 0.2, (0, d - 0.01, s * 0.32), emit_mat('i_flame', (1.0, 0.55, 0.1), 2.5), g, (1, 0.5, 1.4), 12))
        T.noink(sphere(name + '_f2', s * 0.11, (0, d - 0.02, s * 0.28), emit_mat('i_flame2', (1.0, 0.92, 0.4), 3.0), g, (1, 0.5, 1.3), 10))
        for k in range(6):                                      # spark rays around the flame
            a = math.radians(-75 + k * 30); rr = s * 0.36
            sk = box(f'{name}_sp{k}', (s * 0.03, s * 0.01, s * 0.12), (rr * math.sin(a), d - 0.02, s * 0.32 + rr * math.cos(a)), emit_mat('i_flame2', (1.0, 0.92, 0.4), 3.0), g)
            sk.rotation_euler = (0, a, 0); T.noink(sk)
    elif kind == 'binoculars':                                  # two black barrels looking at us + a bridge
        for dx in (-1, 1):
            ik(cyl(f'{name}_{dx}', s * 0.22, s * 0.35, (dx * s * 0.26, d - s * 0.12, 0), T.toon('i_bino', (0.15, 0.15, 0.18)), g, rot=(math.pi / 2, 0, 0), seg=16))
            cyl(f'{name}_g{dx}', s * 0.14, s * 0.02, (dx * s * 0.26, d - s * 0.3, 0), T.toon('i_glass', (0.45, 0.7, 0.95)), g, rot=(math.pi / 2, 0, 0), seg=16)
        box(name + '_br', (s * 0.3, s * 0.2, s * 0.12), (0, d - s * 0.1, 0), T.toon('i_bino', (0.15, 0.15, 0.18)), g)
    return g
