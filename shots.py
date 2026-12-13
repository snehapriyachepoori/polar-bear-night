"""shots.py - shots, cuts, follow camera and the 'graphical intelligence' tricks of the Leox dog video.
Added 2026-12-12 (references/screenplay-guide.md, references/study-leox-dog-play-mistakes.md).

    import shots as S
    SHOTS = [('s01', 0.0, 2.1), ('s02', 2.1, 3.4), ...]          # one shot per screenplay row; style.json "xf": 0
    def apply(shot, t):                                          # anim.py: every shot has its own camera
        ...
        S.cam_follow(cam, t, T.O['cow1'], side=(2.6, -1.2, 1.1), lens=35, bone='head')

Pure maths (lanes, keep_apart, throw_pos, float_pose, shot_at) runs without Blender, so sim_test.py can check it.
The Blender parts are NOT rendered yet: test them in the cloud with a close-up still before a video uses them.
"""
import math

try:
    import bpy, bmesh
    from mathutils import Vector, Euler, Quaternion
    import toon as T
except ImportError:            # pure maths can be unit-tested without Blender
    bpy = bmesh = None; Vector = Euler = Quaternion = None; T = None


def _sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ shots and cuts
def shot_at(t, shots):
    """Name of the shot playing at time t (shots = [(name, t0, t1), ...])."""
    for n, a, b in shots:
        if a <= t < b: return n
    return shots[-1][0] if shots else None


def shot_u(t, shots):
    """0..1 progress inside the current shot (for the small push / drift inside one shot)."""
    for n, a, b in shots:
        if a <= t < b: return (t - a) / max(1e-6, b - a)
    return 1.0


# ------------------------------------------------------------------ follow camera
def track_point(root, bone=None, up=0.0):
    """World position to aim at: a bone of a rigged animal (N.load_animal root, e.g. 'head', 'Head', 'neck')
    or the root itself. Bone names are matched case-insensitively and by substring."""
    if bone and root.get('arm'):
        arm = bpy.data.objects.get(root['arm'])
        if arm:
            pb = arm.pose.bones.get(bone) or next((b for b in arm.pose.bones if bone.lower() in b.name.lower()), None)
            if pb:
                p = arm.matrix_world @ pb.head
                return Vector((p.x, p.y, p.z + up))
    p = root.matrix_world.translation
    return Vector((p.x, p.y, p.z + up))


def cam_follow(cam, t, root, side=(2.5, -1.0, 1.0), lens=35, bone='head', drift=(0.0, 0.0, 0.0), shot=None):
    """Follow cam locked to a moving actor. side = camera offset in the ACTOR's frame
    (x = ahead of it, y = to its left, z = up from the aim point), so 'beside the walking cow' stays beside it
    whatever way it turns. drift = extra offset added over the shot (a slow push: e.g. (-0.4, 0, 0)).
    shot = (t0, t1) of the shot so the drift runs 0 -> 1 inside it."""
    aim = track_point(root, bone)
    yaw = root.matrix_world.to_euler().z
    u = _sm((t - shot[0]) / max(1e-6, shot[1] - shot[0])) if shot else 0.0
    ox, oy, oz = (side[i] + drift[i] * u for i in range(3))
    c, s = math.cos(yaw), math.sin(yaw)
    loc = Vector((aim.x + ox * c - oy * s, aim.y + ox * s + oy * c, aim.z + oz))
    T.look(cam, loc, aim, lens)


# ------------------------------------------------------------------ herds: lanes + spacing (no overlaps)
def lanes(n, start, heading_deg=0.0, gap=2.6):
    """n parallel walking lanes side by side, gap metres apart (cow: >= body length x 0.9 = ~2.2-2.6 m).
    Returns the start point of each lane; walk every animal along its own lane direction."""
    h = math.radians(heading_deg); px, py = -math.sin(h), math.cos(h)
    off = (n - 1) / 2
    return [(start[0] + (i - off) * gap * px, start[1] + (i - off) * gap * py) for i in range(n)]


def keep_apart(points, min_gap, iters=6):
    """Push 2D points apart until every pair is >= min_gap. points = list of [x, y] (changed in place).
    Call every frame after the keys give each animal its x, y (before grounding), then set the roots."""
    for _ in range(iters):
        moved = False
        for i in range(len(points)):
            for j in range(i + 1, len(points)):
                dx = points[j][0] - points[i][0]; dy = points[j][1] - points[i][1]
                d = math.hypot(dx, dy)
                if d < min_gap:
                    if d < 1e-6: dx, dy, d = 1.0, 0.0, 1.0
                    push = (min_gap - d) / 2
                    points[i][0] -= dx / d * push; points[i][1] -= dy / d * push
                    points[j][0] += dx / d * push; points[j][1] += dy / d * push
                    moved = True
        if not moved: break
    return points


# ------------------------------------------------------------------ extra life on top of a clip
def bone_add(root, bone, t, keys):
    """Add a small extra rotation to one bone ON TOP of the clip pose (call right after N.play):
    ear flicks, tail swishes, head turns, blinks (eyelid bone), a hurt limp.
    keys = [(time, (rx, ry, rz) degrees), ...]; eased between keys, 0 outside them."""
    arm = bpy.data.objects.get(root.get('arm', '')) if root.get('arm') else None
    if not arm or not keys: return
    pb = arm.pose.bones.get(bone) or next((b for b in arm.pose.bones if bone.lower() in b.name.lower()), None)
    if not pb: return
    if t <= keys[0][0] or t >= keys[-1][0]: return
    for (a, ra), (b, rb) in zip(keys, keys[1:]):
        if a <= t <= b:
            u = _sm((t - a) / max(1e-6, b - a)); r = [ra[i] + (rb[i] - ra[i]) * u for i in range(3)]
            break
    q = Euler(tuple(math.radians(x) for x in r)).to_quaternion()
    if pb.rotation_mode == 'QUATERNION':
        pb.rotation_quaternion = pb.rotation_quaternion @ q
    else:
        e = pb.rotation_euler.to_quaternion() @ q
        pb.rotation_euler = e.to_euler(pb.rotation_mode)


def flick(t0, deg=(0, 0, 25), dur=0.25):
    """keys for bone_add: one quick flick (ear, tail) starting at t0."""
    return [(t0, (0, 0, 0)), (t0 + dur * 0.4, deg), (t0 + dur, (0, 0, 0))]


def swish(t0, t1, deg=20, rate=1.6):
    """keys for bone_add: a tail swishing side to side from t0 to t1."""
    n = max(2, int((t1 - t0) * rate * 2))
    return [(t0 + (t1 - t0) * i / n, (0, 0, (deg if i % 2 else -deg) if 0 < i < n else 0)) for i in range(n + 1)]


# ------------------------------------------------------------------ objects flying through the sky
def throw_pos(t, t0, t1, p0, p1, height=2.5):
    """Point on a throw arc (stick, ball, hay bale): p0 -> p1 in t0..t1 with a parabola `height` above the
    straight line. Returns (x, y, z, u) with u 0..1 (None before t0)."""
    if t < t0: return None
    u = min(1.0, (t - t0) / max(1e-6, t1 - t0))
    x = p0[0] + (p1[0] - p0[0]) * u; y = p0[1] + (p1[1] - p0[1]) * u
    z = p0[2] + (p1[2] - p0[2]) * u + 4 * height * u * (1 - u)
    return (x, y, z, u)


def throw(o, t, t0, t1, p0, p1, height=2.5, spin=(0, 720, 0)):
    """Fly a prop along the throw arc with a spin. Before t0 it rests at p0 (in the hand), after t1 at p1."""
    p = throw_pos(t, t0, t1, p0, p1, height)
    if p is None: o.location = p0; return
    o.location = p[:3]
    o.rotation_euler = tuple(math.radians(s * p[3]) for s in spin)


# ------------------------------------------------------------------ the floating sky stage (the 'ball in the sky' shot)
def float_pose(t, t0, base, bob=0.06, spin_deg_s=30.0, tilt_deg=12.0):
    """Hero object floating in the sky: slow bob + slow turn + a small tilt. Returns (loc, rot_deg)."""
    dt = max(0.0, t - t0)
    loc = (base[0], base[1], base[2] + bob * math.sin(dt * 2.2))
    rot = (tilt_deg * math.sin(dt * 0.9), 0.0, spin_deg_s * dt)
    return loc, rot


def sky_stage(name='skystage', center=(600, 0, 0), radius=8.0, top=(0.18, 0.486, 0.965), bottom=(0.498, 0.89, 0.94),   # #2E7CF6 / #7FE3F0
             
              clouds=6):
    """A clean sky bubble far from the set (x = 600): the hero object (ball, stick, tooth, grass blade,
    nail) floats in it, big, turning slowly, before the camera dives in or cuts it open. Cut to it on the
    word that names the object. Returns the dome object."""
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    ramp.color_ramp.elements[0].color = (*T.lin(bottom), 1); ramp.color_ramp.elements[1].color = (*T.lin(top), 1)
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.75
    nt.links.new(ramp.outputs['Color'], em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs[0])
    dome = T.sphere(name, radius, center, m, seg=48)
    for p in dome.data.polygons: p.flip()
    T.no_shadow(dome); T.noink(dome)
    cm = T.toon(name + '_cloud', (0.98, 0.98, 1.0))
    for i in range(clouds):
        a = i / clouds * math.tau; r = radius * 0.7
        for j in range(3):
            c = T.sphere(f'{name}_cl{i}_{j}', radius * (0.10 - 0.02 * j), (center[0] + math.cos(a) * r + j * radius * 0.08,
                         center[1] + math.sin(a) * r, center[2] + radius * (-0.15 + 0.05 * (i % 3))), cm, scale=(1.4, 1, 0.7))
            T.no_shadow(c)
    return dome


# ------------------------------------------------------------------ inside sets
def tunnel(name, start, n=26, r=0.9, gap=0.35, col=(0.93, 0.55, 0.62), col2=(0.86, 0.42, 0.52), axis='x'):
    """The pink ring tunnel of the dog video (mouth, throat, gut): n tori along an axis. The camera flies
    through it (camera at the tunnel axis, aim a few rings ahead). Alternate two colours so the speed reads.
    Returns the list of rings (shrink or wobble them in anim.py for peristalsis)."""
    rings = []
    m1 = T.toon(name + '_a', col); m2 = T.toon(name + '_b', col2)
    for i in range(n):
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=r * 0.16, major_segments=40, minor_segments=12)
        o = bpy.context.active_object; o.name = f'{name}_{i}'
        d = i * gap
        o.location = (start[0] + (d if axis == 'x' else 0), start[1] + (d if axis == 'y' else 0), start[2])
        o.rotation_euler = (0, math.radians(90), 0) if axis == 'x' else (math.radians(90), 0, 0)
        o.data.materials.append(m1 if i % 2 else m2)
        for p in o.data.polygons: p.use_smooth = True
        T.no_shadow(o); rings.append(o)
    return rings


def cut_open(obj, point, normal=(0, -1, 0), cap_col=(0.95, 0.62, 0.66), size=20.0):
    """Cut an object in half to show its layers (tooth, ball, bone, hoof, stick): a Boolean with a big
    cube on the camera side of the plane through `point` with `normal`. The cut face gets cap_col.
    Build the layers inside as separate shells (enamel / dentine / pulp) so the cut shows them all."""
    bpy.ops.mesh.primitive_cube_add(size=size)
    cut = bpy.context.active_object; cut.name = obj.name + '_cutter'
    n = Vector(normal).normalized()
    cut.location = Vector(point) + n * (size / 2)
    cut.rotation_euler = n.to_track_quat('Z', 'Y').to_euler()
    cut.data.materials.append(T.toon(obj.name + '_cap', cap_col))
    cut.hide_render = True; cut.display_type = 'WIRE'
    md = obj.modifiers.new('cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cut
    try: md.solver = 'EXACT'
    except Exception: pass
    try: md.material_mode = 'TRANSFER'          # cut faces take the cutter's (cap) colour
    except Exception: pass
    return cut


# ------------------------------------------------------------------ stable animal, changing world
def world_swap(sets, t, dur=0.30):
    """The animal stays where it is while the world around it changes (garden -> kitchen -> vet).
    sets = [(root_empty, t_in, t_out), ...]: each set root grows from 0 at t_in (overshoot) and shrinks
    away at t_out. Keep the animal's floor height the same in every set (z = 0) so it never sinks."""
    for root, a, b in sets:
        if t < a - 1e-6 or (b is not None and t > b + dur):
            s = 0.0
        elif t < a + dur:
            u = (t - a) / dur; s = _sm(u) * (1.0 + 0.12 * math.sin(math.pi * min(1.0, u)))
        elif b is not None and t > b:
            s = 1.0 - _sm((t - b) / dur)
        else:
            s = 1.0
        root.scale = (max(s, 1e-4),) * 3
        vis = s > 1e-3
        for o in [root] + list(root.children_recursive):
            o.hide_render = not vis; o.hide_viewport = not vis
