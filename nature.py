"""nature.py - ANIMAL FACTS tools (Blender 5.3, EEVEE). Shared by build-it-right-shorts, bru3d-replica and
visual-storytelling-2d-3d. Studied from the 1M+ view animal-fact Shorts (penguin egg at -40, polar bear "not white",
panda twins, flamingo pink, hippo, chicken feet): a soft real-looking animal in a pastel world, a window cut INTO the
body to show the organ, a microscope dive into fur/feathers, an ice/snow world, one-word captions.

Five tools (all usable in the ink look of bru3D or the soft look; pick with STYLE = 'ink' | 'soft'):
  1. ANIMALS   load_animal()  real rigged .glb/.fbx (Quaternius / Poly Pizza / Sketchfab CC0) + play() clips as a
                              pure function of t (fcurves evaluated by hand: no NLA, no frame_set, crash-safe workers)
               penguin()      hand-built penguin when no good rigged one exists, with waddle(), flap(), brood egg
  2. BODY WINDOW body_window() round hole cut into the (animated) body + pink rim + cavity + organs inside;
               window_open() irises it open on its word.  Organs: tube_organ() throat/gut/vein, sac() stomach/egg/
               bladder, liquid() fill level, flow() dots travelling along a tube (milk, food, blood, air)
               skin_section() layer slice (fur / black skin / fat / muscle) for "under the fur" facts
  3. FUR       fur()          Geometry-Nodes strands on any mesh, follows the armature, combed, two-tone root->tip
  4. MICRO     setup_micro()  see-through refraction + depth of field; clear_mat(); hollow_tube(); strand_field()
               (a forest of hairs / feathers / cells under a "microscope"), light_ray() + ray_grow() (light bouncing
               inside a hair), focus_pull() rack focus as a pure function of t
  5. ICE WORLD ice_world()    snow ground with drifts, faceted icebergs, sea with floes, far ice ridges, pale sky;
               snowfall() pure function of t; sea_wave(); thermometer() + therm_level()
Every animate-function is a PURE FUNCTION OF TIME t (seconds) like motion.py, so any frame renders on its own.

Usage (scene.py):
    import toon as T, motion as M, nature as N
    N.STYLE = 'ink'                                    # bru3D comic ink (default) or 'soft' (Jufox-like clean 3D)
    sc = T.setup_render(); W = N.ice_world()
    bear = N.load_animal('assets/polar_bear.glb', 'bear', height=1.4, loc=(0, 0, 0), face_deg=-90,
                         recolor={'*': (0.96, 0.94, 0.88)})
    N.fur('bear_fur', N.body_mesh('bear'), length=0.06, density=900, root=(0.86, 0.84, 0.78), tip=(1, 1, 0.97))
    peng = N.penguin('peng', loc=(2, 0, 0))
    win = N.body_window('pwin', N.body_mesh('peng'), center=(2.12, 0, 0.55), normal=(1, 0, 0), radius=0.13)
    N.tube_organ('throat', [(2.05, 0, 0.85), (2.07, 0, 0.62), (2.04, 0, 0.5)], 0.025, parent=win)
    N.sac('stomach', (2.03, 0, 0.45), (0.07, 0.06, 0.06), parent=win)
Usage (anim.py, every frame):
    N.play(T.O['bear'], t, [('Walk', 0.0, 4.0), ('Idle', 4.0, 99)])
    M.walk(T.O['bear'], t, [(0, 0), (3, 0)], 0.0, 4.0)
    N.waddle(T.O['peng'], t, [(2, 0), (2, 1.5)], 1.0, 3.5)
    N.window_open(T.O['pwin'], t, 5.2)                 # on the word "inside"
    N.flow(T.O['throat_flow'], t, 6.0, 8.0)            # milk moves up the throat
    N.snowfall(W['snow'], t); N.sea_wave(W['sea'], t)
"""
import math, os, random, re

try:
    import bpy, bmesh
    from mathutils import Vector, Euler, Matrix
except ImportError:            # pure timing maths can be unit-tested without Blender
    bpy = bmesh = None
    Vector = Euler = Matrix = None
try:
    import toon as T
except Exception:
    T = None

STYLE = 'ink'                  # 'ink' = bru3D comic ink (toon + outlines); 'soft' = clean real-looking 3D, no ink
O = T.O if T is not None and hasattr(T, 'O') else {}
_MAT = {}
_CLIPS = {}                    # armature name -> {clip: [(owner, attr, index, fcurve)], ...}


# ------------------------------------------------------------------ small maths (no bpy needed)
def clamp01(x): return max(0.0, min(1.0, x))
def smooth(x): x = clamp01(x); return x * x * (3 - 2 * x)
def ease_out(x): x = clamp01(x); return 1 - (1 - x) ** 3
def back_out(x, s=1.70158): x = clamp01(x) - 1; return 1 + x * x * ((s + 1) * x + s)
def lerp(a, b, k): return a + (b - a) * k


def keys_value(t, keys):
    """[(t, value), ...] smooth-stepped between keys; holds before the first and after the last"""
    if t <= keys[0][0]: return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1: return lerp(v0, v1, smooth((t - t0) / max(1e-6, t1 - t0)))
    return keys[-1][1]


def lin(c):
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)


# ------------------------------------------------------------------ materials (follow STYLE)
def mat(name, col, rough=0.55, sss=0.0, shade=0.72):
    """One call for both looks: toon 2-tone in 'ink', soft Principled in 'soft' (sss for skin/beaks/feet)."""
    if name in _MAT: return _MAT[name]
    if STYLE == 'ink' and T is not None:
        m = T.toon(name, col, shade=shade)
    else:
        m = bpy.data.materials.new(name); m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Roughness'].default_value = rough
        if sss:
            for k in ('Subsurface Weight', 'Subsurface'):
                if k in b.inputs: b.inputs[k].default_value = sss; break
    _MAT[name] = m; return m


def glow(name, col, strength=2.0):
    if name in _MAT: return _MAT[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*lin(col), 1); em.inputs[1].default_value = strength
    out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs[0])
    _MAT[name] = m; return m


def _ink(o, th=0.008):
    if STYLE == 'ink' and T is not None and o.type == 'MESH': T.ink(o, th)
    return o


def _noink(*objs):
    if T is not None and hasattr(T, 'noink'): T.noink(*objs)


def _link(o):
    bpy.context.scene.collection.objects.link(o); O[o.name] = o; return o


def _empty(name, loc=(0, 0, 0), parent=None):
    e = _link(bpy.data.objects.new(name, None)); e.location = loc
    if parent: e.parent = parent
    return e


def _mesh_obj(name, bm, m, parent=None, smooth_shade=True, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth_shade:
        for p in me.polygons: p.use_smooth = True
    o = _link(bpy.data.objects.new(name, me))
    for mm in (m if isinstance(m, (list, tuple)) else [m]):
        if mm: me.materials.append(mm)
    o.location = loc
    if parent: o.parent = parent
    return o


def _sphere(name, r, loc, m, parent=None, scale=(1, 1, 1), seg=32):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    o = _mesh_obj(name, bm, m, parent, True, loc); o.scale = scale; return o


def _cone(name, r1, r2, depth, loc, m, parent=None, rot=(0, 0, 0), seg=24, caps=True):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=caps, segments=seg, radius1=r1, radius2=r2, depth=depth)
    o = _mesh_obj(name, bm, m, parent, True, loc); o.rotation_euler = rot; return o


# ================================================================== 1. ANIMALS
def load_animal(path, name, height=1.0, loc=(0, 0, 0), face_deg=0.0, recolor=None, subsurf=1):
    """Import a rigged .glb/.gltf/.fbx animal under a root empty T.O[name] (feet at z=loc.z, facing +X after
    face_deg). height = real height in metres (penguin 1.1, polar bear 1.4 at the shoulder ~1.6 standing tall,
    panda 0.9, flamingo 1.3, hippo 1.5, chicken 0.4). recolor = {material-name-substring or '*': sRGB} gives the
    look's colours (keeps image textures). Stores the clips for play(). root['z_foot_offset'] like bru3d-replica.
    Sources (CC0): Quaternius Ultimate Animated Animals, Poly Pizza, Sketchfab 'downloadable + CC0/CC-BY'.
    If no rigged model of the species exists, use penguin() or build from parts and say so in the shot plan."""
    before = set(bpy.data.objects)
    ext = os.path.splitext(path)[1].lower()
    if ext in ('.glb', '.gltf'): bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    elif ext == '.fbx': bpy.ops.import_scene.fbx(filepath=os.path.abspath(path), automatic_bone_orientation=True)
    else: raise ValueError('use .glb/.gltf/.fbx: ' + path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:                                          # glTF bone-shape helpers must never render
        if o.name.startswith(('glTF_not_exported', 'Icosphere')) or (o.type == 'MESH' and not o.data.polygons):
            o.hide_render = True; o.hide_viewport = True
    arm = next((o for o in new if o.type == 'ARMATURE'), None)
    meshes = [o for o in new if o.type == 'MESH' and not o.hide_render]
    root = _empty(name, (0, 0, 0))
    for o in new:
        if o.parent is None: o.parent = root
    root.rotation_euler = (0, 0, math.radians(face_deg))
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    zmin = min(p.z for p in pts); zmax = max(p.z for p in pts)
    s = height / max(1e-6, zmax - zmin)
    root.scale = (s, s, s); bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    zmin = min(p.z for p in pts)
    root.location = (loc[0], loc[1], loc[2] - zmin)
    root['z_foot_offset'] = root.location.z - loc[2]
    for o in meshes:
        O[o.name] = o
        o.modifiers.new('weld', 'WELD').merge_threshold = 0.0005          # closes UV seams before smoothing
        if subsurf:
            md = o.modifiers.new('smooth', 'SUBSURF'); md.levels = subsurf; md.render_levels = subsurf
            for p in o.data.polygons: p.use_smooth = True
        if recolor: _recolor(o, recolor, name)
        # imported meshes get Freestyle-only outlines (no ink hull: spikes on non-manifold models)
    if arm:
        O[name + '_arm'] = arm; root['arm'] = arm.name
        _CLIPS[arm.name] = {}
        acts = [a for a in bpy.data.actions if a.users or a.use_fake_user] or list(bpy.data.actions)
        for a in acts:
            ch = _resolve(arm, a)
            if ch: _CLIPS[arm.name][_clipname(a.name)] = (ch, a.frame_range[:])
        if arm.animation_data: arm.animation_data.action = None    # play() poses it by hand
        print('clips for', name, sorted(_CLIPS[arm.name]))
    root['mesh'] = max(meshes, key=lambda o: len(o.data.vertices)).name if meshes else ''
    return root


def body_mesh(name):
    """the main (largest) mesh of an animal made by load_animal() or penguin()"""
    return O[O[name]['mesh']]


def _clipname(n):
    """'Armature|Walk' / 'Walk_Armature' / 'Walk.001' -> 'Walk'"""
    n = re.sub(r'\.\d+$', '', n.split('|')[-1])
    return n.replace('_Armature', '').replace('Armature_', '') or n


def _fcurves(act):
    if hasattr(act, 'fcurves') and len(getattr(act, 'fcurves', [])):        # legacy actions
        return list(act.fcurves)
    out = []                                                               # Blender 4.4+/5.x layered actions
    for layer in getattr(act, 'layers', []):
        for st in layer.strips:
            for bag in getattr(st, 'channelbags', []):
                out += list(bag.fcurves)
    return out


def _resolve(arm, act):
    ch = []
    for fc in _fcurves(act):
        dp = fc.data_path
        if '.' not in dp: continue
        owner_path, attr = dp.rsplit('.', 1)
        try: owner = arm.path_resolve(owner_path)
        except Exception: continue
        ch.append((owner, attr, fc.array_index, fc))
    return ch


def play(root, t, clips, blend=0.2, fps=None):
    """Pose the rigged animal from its clips as a pure function of t.
    clips = [(clip, t0, t1), ...] or (clip, t0, t1, speed, loop). Clips crossfade over `blend` s at each change.
    Names are matched without the 'Armature|' prefix and case-insensitively ('walk' finds 'Walk_Loop')."""
    arm_name = root.get('arm') if hasattr(root, 'get') else None
    bank = _CLIPS.get(arm_name)
    if not bank: return
    fps = fps or bpy.context.scene.render.fps
    act = [c for c in clips if c[1] - blend <= t <= c[2] + blend]
    if not act: act = [min(clips, key=lambda c: min(abs(t - c[1]), abs(t - c[2])))]
    poses = []
    for c in act:
        clip, t0, t1 = c[0], c[1], c[2]; speed = c[3] if len(c) > 3 else 1.0; loop = c[4] if len(c) > 4 else True
        key = next((k for k in bank if k.lower() == clip.lower()), None) or \
              next((k for k in bank if clip.lower() in k.lower()), None)
        if key is None: continue
        ch, (fa, fb) = bank[key]
        f = (max(t0, min(t1, t)) - t0) * fps * speed
        L = max(1.0, fb - fa)
        f = fa + (f % L if loop else min(f, L))
        w = min(smooth((t - (t0 - blend)) / blend) if blend else 1, smooth(((t1 + blend) - t) / blend) if blend else 1)
        poses.append((max(w, 1e-4), ch, f))
    if not poses: return
    tot = sum(p[0] for p in poses); acc = {}
    for w, ch, f in poses:
        for owner, attr, i, fc in ch:
            k = (id(owner), attr, i)
            v = fc.evaluate(f)
            if k in acc: acc[k][3] += v * w / tot
            else: acc[k] = [owner, attr, i, v * w / tot]
    for owner, attr, i, v in acc.values():
        try: getattr(owner, attr)[i] = v
        except Exception:
            try: setattr(owner, attr, v)
            except Exception: pass
    for pb in O[arm_name].pose.bones:                     # blended quaternions must stay unit length
        if pb.rotation_mode == 'QUATERNION': pb.rotation_quaternion.normalize()


def _recolor(o, recolor, tag):
    for i, sl in enumerate(o.material_slots):
        if not sl.material: continue
        n = sl.material.name.lower()
        col = next((c for k, c in recolor.items() if k != '*' and k.lower() in n), recolor.get('*'))
        if col is None: continue
        img = next((nd for nd in sl.material.node_tree.nodes if nd.type == 'TEX_IMAGE'), None) \
            if sl.material.use_nodes else None
        if img is None:
            sl.material = mat(f'{tag}_{n}_{i}', col)
        elif STYLE == 'ink' and T is not None:            # keep the texture (markings, eyes), add the 2-tone shade
            m = sl.material.copy(); nt = m.node_tree
            bsdf = next((nd for nd in nt.nodes if nd.type == 'BSDF_PRINCIPLED'), None)
            if bsdf:
                bsdf.inputs['Roughness'].default_value = 0.8
                bsdf.inputs['Specular IOR Level'].default_value = 0.1 if 'Specular IOR Level' in bsdf.inputs else 0
            sl.material = m


# ------------------------------------------------------------------ hand-built penguin (emperor by default)
def penguin(name, loc=(0, 0, 0), height=1.1, emperor=True, chick=False):
    """Emperor penguin from smooth parts (black back, white belly, yellow-orange ear patches, pink-orange bill
    stripe, grey feet). Pivots: _head, _flipL/_flipR, _footL/_footR, _body. chick=True: grey fluffy chick with
    black-white head mask. Use waddle(), flap(), brood()."""
    s = height / 1.1
    blk = mat(name + '_black', (0.12, 0.13, 0.17) if not chick else (0.62, 0.64, 0.66))
    wht = mat(name + '_white', (0.97, 0.96, 0.92), sss=0.1)
    yel = mat(name + '_yellow', (1.0, 0.72, 0.18)); org = mat(name + '_bill', (0.98, 0.50, 0.30), sss=0.2)
    gry = mat(name + '_feet', (0.30, 0.30, 0.33)); eye = mat(name + '_eye', (0.02, 0.02, 0.03), rough=0.2)
    root = _empty(name, loc)
    body = _empty(name + '_body', (0, 0, 0), root)
    b = _ink(_sphere(name + '_torso', 0.5 * s, (0, 0, 0.5 * s), blk, body, scale=(0.62, 0.56, 1.0)), 0.01 * s)
    root['mesh'] = b.name
    _ink(_sphere(name + '_belly', 0.47 * s, (0.07 * s, 0, 0.48 * s), wht, body, scale=(0.6, 0.5, 0.95)), 0.006 * s)
    hd = _empty(name + '_head', (0.02 * s, 0, 0.98 * s), body)
    _ink(_sphere(name + '_skull', 0.15 * s, (0, 0, 0), blk, hd, scale=(1.05, 0.95, 1.0)), 0.008 * s)
    if emperor and not chick:
        for sy in (-1, 1):
            _sphere(f'{name}_ear{sy}', 0.06 * s, (0.04 * s, sy * 0.11 * s, -0.08 * s), yel, hd, scale=(1.0, 0.45, 1.5))
    if chick:
        for sy in (-1, 1):
            _sphere(f'{name}_mask{sy}', 0.07 * s, (0.08 * s, sy * 0.07 * s, 0.0), wht, hd, scale=(0.8, 0.6, 0.9))
    bill = _ink(_cone(name + '_billm', 0.035 * s, 0.004 * s, 0.2 * s, (0.2 * s, 0, -0.02 * s), blk, hd,
                      rot=(0, math.radians(100), 0)), 0.004 * s)
    if not chick:
        _cone(name + '_billstripe', 0.022 * s, 0.006 * s, 0.11 * s, (0.17 * s, 0, -0.04 * s), org, hd,
              rot=(0, math.radians(100), 0))
    for sy in (-1, 1):
        _sphere(f'{name}_eye{sy}', 0.018 * s, (0.11 * s, sy * 0.085 * s, 0.03 * s), eye, hd)
        fp = _empty(f'{name}_flip{"L" if sy > 0 else "R"}', (0, sy * 0.29 * s, 0.72 * s), body)
        _ink(_sphere(f'{name}_flipm{sy}', 0.2 * s, (0, sy * 0.02 * s, -0.2 * s), blk, fp, scale=(0.32, 0.08, 1.0)), 0.006 * s)
        ft = _empty(f'{name}_foot{"L" if sy > 0 else "R"}', (0.05 * s, sy * 0.12 * s, 0.02 * s), root)
        _ink(_sphere(f'{name}_footm{sy}', 0.08 * s, (0.05 * s, 0, 0), gry, ft, scale=(1.4, 0.8, 0.25)), 0.004 * s)
    root['h'] = height
    return root


def waddle(root, t, pts, t0, t1, rock_deg=9.0, steps_per_m=3.4, until=None):
    """Penguin walk: travel along pts [(x, y), ...] between t0 and t1, body rocks side to side, feet shuffle,
    flippers held out a little for balance. Stands (with idle breathing) before/after."""
    n = root.name
    seg = [((a[0], a[1]), (b[0], b[1])) for a, b in zip(pts, pts[1:])]
    lens = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in seg]; tot = sum(lens) or 1e-6
    k = clamp01((t - t0) / max(1e-6, t1 - t0)); d = k * tot; p, hd = pts[0], 0.0
    for (a, b), l in zip(seg, lens):
        if d <= l or l == lens[-1]:
            u = min(d, l) / max(l, 1e-6); p = (lerp(a[0], b[0], u), lerp(a[1], b[1], u))
            hd = math.atan2(b[1] - a[1], b[0] - a[0]); break
        d -= l
    moving = t0 < t < t1
    ph = k * tot * steps_per_m
    root.location = (p[0], p[1], root.location[2])
    root.rotation_euler = (0, 0, hd)
    body = O.get(n + '_body')
    if body:
        rock = math.radians(rock_deg) * math.sin(math.pi * ph) if moving else 0.0
        body.rotation_euler = (rock, 0, 0)
        body.location = (0, 0, abs(math.sin(math.pi * ph)) * 0.015 * root.get('h', 1.1) if moving else
                         0.004 * math.sin(t * 2.2))                        # breathing when standing
    for side, off in (('L', 0.0), ('R', 0.5)):
        f = O.get(f'{n}_foot{side}')
        if f: f.location = (0.05 + (0.06 * math.sin(2 * math.pi * (ph / 2 + off)) if moving else 0), f.location[1], f.location[2])
        fl = O.get(f'{n}_flip{side}')
        if fl: fl.rotation_euler = (math.radians((22 if moving else 6) * (1 if side == 'L' else -1)), 0, 0)


def flap(root, t, t0, t1, amp=35, hz=4.0):
    """flippers beat (excited / calling / sliding); outside t0..t1 they rest"""
    on = t0 <= t <= t1
    for side, sgn in (('L', 1), ('R', -1)):
        fl = O.get(f'{root.name}_flip{side}')
        if fl and on: fl.rotation_euler = (sgn * math.radians(10 + amp * (0.5 + 0.5 * math.sin(2 * math.pi * hz * (t - t0)))), 0, 0)


def brood(egg, root, t, t0, t1=None):
    """egg (or chick) sits ON the feet, under the belly fold, while t0 <= t (< t1): parent-free, follows the root"""
    on = t >= t0 and (t1 is None or t <= t1)
    egg.hide_render = not on
    if on:
        a = root.rotation_euler[2]; r = 0.1 * root.get('h', 1.1)
        egg.location = (root.location[0] + r * math.cos(a), root.location[1] + r * math.sin(a), root.location[2] + 0.06 * root.get('h', 1.1))


# ================================================================== 2. BODY WINDOW (cut-out view into the body)
def body_window(name, body, center, normal=(1, 0, 0), radius=0.12, depth=0.5, rim_col=(0.93, 0.45, 0.45),
                cavity_col=(0.80, 0.30, 0.32), parent=None):
    """Cut a round window into `body` (any mesh, also skinned: the Boolean goes AFTER the Armature modifier).
    center = world point on the skin, normal = outward direction. Returns the window empty T.O[name]; parent
    organs to it so they move with the animal. window_open(T.O[name], t, t0) irises it open on its word.
    The cavity is a closed pink pocket, so you never see through the animal."""
    nv = Vector(normal).normalized()
    rot = nv.to_track_quat('Z', 'Y').to_euler()
    par = parent or body.parent
    w = _empty(name, tuple(Vector(center)), None)
    w.rotation_euler = rot
    if par is not None:
        mw = w.matrix_world.copy(); w.parent = par; w.matrix_parent_inverse = par.matrix_world.inverted()
        w.matrix_world = mw
    cut = _cone(name + '_cutter', radius, radius, depth, (0, 0, 0), None, w, seg=48)
    cut.display_type = 'WIRE'; cut.hide_render = True
    bo = body.modifiers.new(name + '_bool', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = cut
    for sv in ('EXACT', 'MANIFOLD'):
        try: bo.solver = sv; break
        except Exception: pass
    try: bo.use_hole_tolerant = True
    except Exception: pass
    names = [md.name for md in body.modifiers]            # cut BEFORE the ink hull / fur, AFTER the armature
    if 'ink' in names:
        try: body.modifiers.move(len(names) - 1, names.index('ink'))
        except Exception: pass
    rim = _torus(name + '_rim', radius, radius * 0.07, mat(name + '_rimm', rim_col), w)
    pocket = _sphere(name + '_pocket', radius * 1.02, (0, 0, -radius * 0.55), mat(name + '_cav', cavity_col, sss=0.3),
                     w, scale=(1, 1, 0.9))
    if hasattr(pocket.data, 'flip_normals'): pocket.data.flip_normals()     # we look INTO the pocket
    for o in (rim, pocket): o.visible_shadow = False
    w['radius'] = radius
    return w


def _torus(name, R, r, m, parent, seg=48, ring=12):
    bm = bmesh.new(); verts = []
    for i in range(seg):
        a = 2 * math.pi * i / seg; row = []
        for j in range(ring):
            b = 2 * math.pi * j / ring
            row.append(bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
        verts.append(row)
    for i in range(seg):
        for j in range(ring):
            bm.faces.new((verts[i][j], verts[(i + 1) % seg][j], verts[(i + 1) % seg][(j + 1) % ring], verts[i][(j + 1) % ring]))
    return _mesh_obj(name, bm, m, parent)


def window_open(w, t, t0, dur=0.35, t_close=None):
    """iris open from 0 -> 100 % with a small overshoot on its word; closes again from t_close"""
    k = back_out((t - t0) / dur) if t >= t0 else 0.0
    if t_close is not None and t >= t_close: k *= 1 - smooth((t - t_close) / dur)
    k = max(0.0, k)
    for suf in ('_cutter', '_rim', '_pocket'):
        o = O.get(w.name + suf)
        if o is None: continue
        o.scale = (max(k, 1e-3), max(k, 1e-3), 1.0 if suf == '_cutter' else max(k, 1e-3))
        if suf != '_cutter': o.hide_render = k < 0.02
    for c in w.children:                                  # organs pop in with the window
        if not c.name.endswith(('_cutter', '_rim', '_pocket', '_flow')): c.hide_render = k < 0.3


def tube_organ(name, pts, r, col=(0.95, 0.55, 0.55), parent=None, flow_col=(1.0, 0.98, 0.9), flow_n=0):
    """Throat / gut / vein / windpipe as a bevelled curve through world pts. flow_n > 0 also makes
    T.O[name+'_flow'] (dots that travel along it, see flow())."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 6
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    cu.use_fill_caps = True
    o = _link(bpy.data.objects.new(name, cu)); cu.materials.append(mat(name + '_m', col, sss=0.3))
    if parent: _keep_world(o, parent)
    o['pts'] = [list(p) for p in pts]
    if flow_n:
        e = _empty(name + '_flow', (0, 0, 0)); e['pts'] = o['pts']
        if parent: _keep_world(e, parent)
        fm = mat(name + '_flowm', flow_col)
        for i in range(flow_n):
            d = _sphere(f'{name}_flow{i}', r * 0.7, pts[0], fm, e, seg=12); d.visible_shadow = False
        e.hide_render = True
    return o


def flow(e, t, t0, t1, speed=1.0, spacing=0.12):
    """dots move along the tube from its first to last point between t0 and t1 (milk up, food down)"""
    on = t0 <= t <= t1; e.hide_render = not on
    if not on: return
    pts = [tuple(p) for p in e['pts']]
    lens = [math.dist(a, b) for a, b in zip(pts, pts[1:])]; tot = sum(lens) or 1e-6
    for i, c in enumerate(sorted(e.children, key=lambda o: o.name)):
        d = ((t - t0) * speed - i * spacing) % tot
        for (a, b), l in zip(zip(pts, pts[1:]), lens):
            if d <= l:
                u = d / max(l, 1e-6); c.location = tuple(lerp(x, y, u) for x, y in zip(a, b)); break
            d -= l
        c.hide_render = False


def sac(name, loc, size, col=(0.93, 0.50, 0.50), parent=None):
    """stomach / crop / bladder / lung / egg: soft squashed sphere at world loc, size = radii (x, y, z)"""
    o = _sphere(name, 1.0, loc, mat(name + '_m', col, sss=0.35), None, scale=size)
    _ink(o, 0.004)
    if parent: _keep_world(o, parent)
    return o


def liquid(name, container, col=(1.0, 0.97, 0.88), level=0.0):
    """liquid inside a sac(): a slightly smaller copy whose top rises with fill(); level 0..1"""
    s = container.scale
    piv = _empty(name + '_piv', tuple(container.matrix_world.translation - Vector((0, 0, s[2] * 0.95))))
    _keep_world(piv, container.parent) if container.parent else None
    o = _sphere(name, 1.0, (0, 0, s[2] * 0.95), mat(name + '_m', col), piv, scale=tuple(v * 0.9 for v in s))
    piv.scale = (1, 1, max(level, 1e-3)); O[name + '_piv'] = piv
    return piv


def fill(piv, t, t0, dur=1.2, frm=0.0, to=1.0):
    """level goes frm -> to over dur from t0 (milk filling the crop, water rising in the stomach)"""
    piv.scale = (1, 1, max(1e-3, lerp(frm, to, smooth((t - t0) / dur))))


def skin_section(name, loc, size=(0.6, 0.4), layers=None, hair=True, hair_col=(0.97, 0.97, 0.95)):
    """A slice of the body (bottom -> top), e.g. polar bear: muscle, fat, BLACK skin, then clear hairs on top.
    layers = [(label, thickness_m, sRGB), ...]. Returns the group empty; pop it in with motion.pop()."""
    layers = layers or [('muscle', 0.10, (0.78, 0.25, 0.25)), ('fat', 0.10, (0.98, 0.90, 0.62)),
                        ('skin', 0.03, (0.10, 0.10, 0.12))]
    g = _empty(name, loc); z = 0.0
    for i, (lab, th, col) in enumerate(layers):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector((size[0], size[1], th)), verts=bm.verts)
        o = _mesh_obj(f'{name}_{lab}', bm, mat(f'{name}_{lab}_m', col), g, False, (0, 0, z + th / 2))
        _ink(o, 0.004); z += th
    if hair:
        top = _empty(name + '_top', (0, 0, z), g)
        strand_field(name + '_hairs', area=size, n=int(900 * size[0] * size[1]), length=0.12, radius=0.004,
                     mat_=clear_mat(name + '_hairm', hair_col), parent=top, hollow=True)
    return g


def _keep_world(o, parent):
    """parent without moving it in the world"""
    o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted()


# ================================================================== 3. FUR (Geometry Nodes strands)
def fur(name, body, length=0.04, density=600.0, radius=0.0025, root=(0.85, 0.83, 0.78), tip=(1.0, 1.0, 0.97),
        comb=(0.0, 35.0), clump=0.35, seed=1, skip_mats=('INK',)):
    """Fur that grows from `body` (follows its armature: reads the evaluated mesh through Object Info).
    length (m), density (strands / m^2), comb = (around-normal deg, lean deg). Skips faces of materials whose name
    contains any of skip_mats (the ink hull). The fur object is put in NOINK so Freestyle does not draw every
    hair. Polar bear: length 0.05-0.08, root (0.86,0.84,0.78) tip (1,1,0.97); panda: two passes with the black and
    white material masks (skip_mats); chick fluff: length 0.015, density 4000, clump 0.6."""
    me = bpy.data.meshes.new(name); o = _link(bpy.data.objects.new(name, me))
    ng = bpy.data.node_groups.new(name + '_gn', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links.new
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    oi = N.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = body; oi.transform_space = 'RELATIVE'
    geo = oi.outputs['Geometry']
    for sm in skip_mats:                                   # drop the outline shell (its flipped normals)
        mm = next((m for m in bpy.data.materials if sm.lower() in m.name.lower()), None)
        if mm is None: continue
        ms = N.new('GeometryNodeMaterialSelection'); ms.inputs['Material'].default_value = mm
        dl = N.new('GeometryNodeDeleteGeometry'); dl.domain = 'FACE'
        L(geo, dl.inputs['Geometry']); L(ms.outputs[0], dl.inputs['Selection']); geo = dl.outputs[0]
    dp = N.new('GeometryNodeDistributePointsOnFaces'); dp.inputs['Density'].default_value = density
    dp.inputs['Seed'].default_value = seed; L(geo, dp.inputs['Mesh'])
    strand = _gn_strand(N, L, length, radius)
    io = N.new('GeometryNodeInstanceOnPoints')
    L(dp.outputs['Points'], io.inputs['Points']); L(strand, io.inputs['Instance']); L(dp.outputs['Rotation'], io.inputs['Rotation'])
    rs = N.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'
    _rv_set(rs, 1 - clump * 0.8, 1.0); L(_rv_out(rs), io.inputs['Scale'])
    rr = N.new('FunctionNodeRandomValue'); rr.data_type = 'FLOAT_VECTOR'
    lean = math.radians(comb[1]); spin = math.radians(comb[0])
    _rv_set(rr, (lean * 0.6, -0.15, spin - 0.6), (lean * 1.2, 0.15, spin + 0.6))
    ri = N.new('GeometryNodeRotateInstances'); L(io.outputs[0], ri.inputs['Instances']); L(_rv_out(rr), ri.inputs['Rotation'])
    sm_ = N.new('GeometryNodeSetMaterial'); sm_.inputs['Material'].default_value = _fur_mat(name + '_m', root, tip, length)
    L(ri.outputs[0], sm_.inputs['Geometry'])
    L(sm_.outputs[0], go.inputs[0])
    md = o.modifiers.new('fur', 'NODES'); md.node_group = ng
    _noink(o); o.visible_shadow = True
    return o


def _gn_strand(N, L, length, radius):
    """one tapered strand, base at origin, pointing +Z"""
    cn = N.new('GeometryNodeMeshCone'); cn.inputs['Vertices'].default_value = 4
    cn.inputs['Radius Top'].default_value = radius * 0.15; cn.inputs['Radius Bottom'].default_value = radius
    cn.inputs['Depth'].default_value = length
    tr = N.new('GeometryNodeTransform'); L(cn.outputs['Mesh'], tr.inputs['Geometry'])
    tr.inputs['Translation'].default_value = (0, 0, length / 2)
    return tr.outputs[0]


def _rv_out(rv):
    want = 'FLOAT_VECTOR' if rv.data_type == 'FLOAT_VECTOR' else 'FLOAT'
    for s in rv.outputs:
        if getattr(s, 'enabled', True) and not getattr(s, 'is_unavailable', False) and \
                ((want == 'FLOAT_VECTOR' and s.type == 'VECTOR') or (want == 'FLOAT' and s.type == 'VALUE')):
            return s
    return rv.outputs[0]


def _rv_set(rv, lo, hi):
    vec = rv.data_type == 'FLOAT_VECTOR'
    for s in rv.inputs:
        if not getattr(s, 'enabled', True) or getattr(s, 'is_unavailable', False): continue
        if s.name == 'Min' and ((vec and s.type == 'VECTOR') or (not vec and s.type == 'VALUE')): s.default_value = lo
        if s.name == 'Max' and ((vec and s.type == 'VECTOR') or (not vec and s.type == 'VALUE')): s.default_value = hi


def _fur_mat(name, root, tip, length):
    """root -> tip gradient along the strand height (Generated Z of each instance)"""
    if name in _MAT: return _MAT[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; L = nt.links.new
    b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.7
    tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ')
    L(tc.outputs['Generated'], sx.inputs[0])
    cr = nt.nodes.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].color = (*lin(root), 1); cr.color_ramp.elements[1].color = (*lin(tip), 1)
    L(sx.outputs['Z'], cr.inputs[0]); L(cr.outputs[0], b.inputs['Base Color'])
    if STYLE == 'ink':                                     # flatten to 2 tones like the toon look
        cr.color_ramp.interpolation = 'CONSTANT'; cr.color_ramp.elements[1].position = 0.45
    _MAT[name] = m; return m


# ================================================================== 4. MICRO (microscope close-ups)
def setup_micro(cam=None, focus=0.3, fstop=1.4, bg=(0.10, 0.11, 0.13)):
    """Turn on EEVEE ray-traced refraction + depth of field for a microscope shot (hairs, feathers, cells).
    Call once in scene.py if the video has a micro set; the micro set sits far from the main set (e.g. x=500),
    the camera dives into the fur/feathers and continues in the micro set (see the reference doc: the dive)."""
    sc = bpy.context.scene; ee = sc.eevee
    for a, v in (('use_raytracing', True), ('use_shadows', True), ('ray_tracing_method', 'SCREEN'),
                 ('use_gtao', True)):
        try: setattr(ee, a, v)
        except Exception: pass
    try: ee.ray_tracing_options.resolution_scale = '1'
    except Exception: pass
    cam = cam or sc.camera
    cam.data.dof.use_dof = True; cam.data.dof.focus_distance = focus; cam.data.dof.aperture_fstop = fstop
    O['micro_bg'] = bg
    return cam


def focus_pull(cam, t, keys, fstop=None):
    """rack focus: keys [(t, distance_m), ...]; optional fstop keys [(t, f), ...]"""
    cam.data.dof.focus_distance = max(0.001, keys_value(t, keys))
    if fstop: cam.data.dof.aperture_fstop = keys_value(t, fstop)


def clear_mat(name, col=(0.97, 0.98, 1.0), ior=1.55, rough=0.04, tint=0.0):
    """see-through hair / glass / ice crystal (needs setup_micro() for refraction)"""
    if name in _MAT: return _MAT[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Roughness'].default_value = rough
    b.inputs['IOR'].default_value = ior
    for k in ('Transmission Weight', 'Transmission'):
        if k in b.inputs: b.inputs[k].default_value = 1.0 - tint; break
    for a, v in (('use_raytrace_refraction', True), ('surface_render_method', 'DITHERED'), ('use_backface_culling', False)):
        try: setattr(m, a, v)
        except Exception: pass
    _MAT[name] = m; return m


def hollow_tube(name, r_out, r_in, length, loc, m, rot=(0, 0, 0), parent=None, seg=32):
    """open tube with real wall thickness: a polar-bear hair, a straw, a feather shaft, a blood vessel"""
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=seg, radius1=r_out, radius2=r_out, depth=length)
    o = _mesh_obj(name, bm, m, parent, True, loc); o.rotation_euler = rot
    sd = o.modifiers.new('wall', 'SOLIDIFY'); sd.thickness = r_out - r_in; sd.offset = -1.0; sd.use_even_offset = True
    return o


def strand_field(name, area=(1.0, 1.0), n=300, length=0.5, radius=0.02, mat_=None, parent=None, loc=(0, 0, 0),
                 tilt_deg=25.0, hollow=True, seed=3):
    """A forest of strands standing on a flat patch (macro fur, feathers, grass, cilia): one instanced strand,
    random tilt/height. hollow=True -> clear hollow tubes (polar bear hair). Uses Geometry Nodes, cheap to render."""
    proto = hollow_tube(name + '_proto', radius, radius * 0.6, length, (0, 0, length / 2), mat_) if hollow else \
        _cone(name + '_proto', radius, radius * 0.3, length, (0, 0, length / 2), mat_)
    proto.hide_render = True; proto.hide_viewport = True
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bmesh.ops.scale(bm, vec=Vector((area[0], area[1], 1)), verts=bm.verts)
    o = _mesh_obj(name, bm, None, parent, False, loc)
    ng = bpy.data.node_groups.new(name + '_gn', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links.new
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    dp = N.new('GeometryNodeDistributePointsOnFaces')
    dp.inputs['Density'].default_value = n / max(1e-6, area[0] * area[1]); dp.inputs['Seed'].default_value = seed
    L(gi.outputs[0], dp.inputs['Mesh'])
    oi = N.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = proto
    try: oi.inputs['As Instance'].default_value = False
    except Exception: pass
    io = N.new('GeometryNodeInstanceOnPoints'); L(dp.outputs['Points'], io.inputs['Points']); L(oi.outputs['Geometry'], io.inputs['Instance'])
    rr = N.new('FunctionNodeRandomValue'); rr.data_type = 'FLOAT_VECTOR'
    tl = math.radians(tilt_deg); _rv_set(rr, (-tl, -tl, 0), (tl, tl, 6.283)); L(_rv_out(rr), io.inputs['Rotation'])
    rs = N.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'; _rv_set(rs, 0.7, 1.15); L(_rv_out(rs), io.inputs['Scale'])
    L(io.outputs[0], go.inputs[0])
    o.modifiers.new('field', 'NODES').node_group = ng
    _noink(o)
    return o


def light_ray(name, pts, col=(1.0, 0.95, 0.55), r=0.006, parent=None):
    """glowing ray along world pts (zig-zag inside a hair, sun to skin); grow it with ray_grow()"""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    o = _link(bpy.data.objects.new(name, cu)); cu.materials.append(glow(name + '_m', col, 3.0))
    o.visible_shadow = False; cu.bevel_factor_end = 0.0; _noink(o)
    if parent: _keep_world(o, parent)
    return o


def ray_grow(o, t, t0, dur=0.8, t_fade=None):
    """the ray draws itself from start to end on its word (bevel factor), shrinks away from t_fade"""
    o.data.bevel_factor_end = smooth((t - t0) / dur)
    o.data.bevel_factor_start = smooth((t - t_fade) / dur) if t_fade is not None else 0.0
    o.hide_render = t < t0


# ================================================================== 5. ICE WORLD
def ice_world(size=80.0, shore_y=6.0, seed=7, sea=True, snow_n=260, sky_col=(0.80, 0.90, 0.98)):
    """Antarctic / Arctic set: snow ground with soft drifts (camera side), faceted icebergs and ice ridges far
    away, a sea beyond shore_y with floating floes, falling snow. Returns a dict of objects:
    {'ground','sea','bergs':[...],'floes':[...],'snow'}. Pale sky via toon.sky() when available."""
    R = random.Random(seed); W = {}
    snow = mat('snow', (0.94, 0.97, 1.0), rough=0.9, shade=0.82); ice = mat('ice', (0.74, 0.88, 0.98), rough=0.25, shade=0.75)
    deep = mat('ice_deep', (0.55, 0.78, 0.95), rough=0.2); seam = mat('sea', (0.20, 0.50, 0.78), rough=0.15, shade=0.8)
    if T is not None and hasattr(T, 'sky'):
        try: T.sky(sky_col)
        except Exception: pass
    # ground: subdivided grid, gentle rolling drifts, flat where the action is (|x|,|y| < 3)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=96, y_segments=96, size=size / 2)
    for v in bm.verts:
        x, y = v.co.x, v.co.y
        if y > shore_y: v.co.z = -0.4; continue
        calm = smooth((math.hypot(x, y) - 3.0) / 6.0)
        v.co.z = calm * (0.35 * math.sin(x * 0.31 + seed) * math.cos(y * 0.23) + 0.18 * math.sin(x * 0.9 + y * 0.7))
    W['ground'] = g = _mesh_obj('snow_ground', bm, snow, None, True)
    g.visible_shadow = False
    if sea:
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=60, y_segments=30, size=1.0)
        bmesh.ops.scale(bm, vec=Vector((size, size / 2, 1)), verts=bm.verts)
        W['sea'] = s = _mesh_obj('sea', bm, seam, None, True, (0, shore_y + size / 4, -0.12)); s.visible_shadow = False
        W['floes'] = []
        for i in range(10):
            x = R.uniform(-size / 3, size / 3); y = shore_y + R.uniform(1.5, size / 3)
            f = _berg(f'floe{i}', (x, y, -0.1), (R.uniform(0.6, 1.8), R.uniform(0.5, 1.4), 0.25), ice, R)
            W['floes'].append(f)
    W['bergs'] = []
    for i in range(7):                                    # big faceted icebergs / ridges on the horizon
        a = R.uniform(-0.9, 0.9); dist = R.uniform(size * 0.28, size * 0.45)
        loc = (math.sin(a) * dist, shore_y + math.cos(a) * dist * 0.6, -0.3)
        h = R.uniform(3, 9); W['bergs'].append(_berg(f'berg{i}', loc, (R.uniform(4, 9), R.uniform(3, 6), h),
                                                    ice if i % 2 else deep, R))
    for i in range(14):                                   # snow drifts + small ice blocks near the action (no blank floor)
        x = R.uniform(-9, 9); y = R.uniform(-6, shore_y - 0.5)
        if math.hypot(x, y) < 2.4: continue
        d = _sphere(f'drift{i}', 1.0, (x, y, -0.05), snow, None, scale=(R.uniform(0.5, 1.6), R.uniform(0.4, 1.0), R.uniform(0.12, 0.3)))
        d.visible_shadow = False
        if i % 3 == 0: _berg(f'chunk{i}', (x + 0.6, y, 0), (0.35, 0.3, 0.3), ice, R)
    W['snow'] = _snowfall_build(snow_n, R)
    for o in [W['ground']] + W['bergs'] + W.get('floes', []): _ink(o, 0.02 if o in W['bergs'] else 0.01)
    return W


def _berg(name, loc, size, m, R):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.5)
    for v in bm.verts:
        v.co *= R.uniform(0.85, 1.15)
        v.co.z = max(v.co.z, -0.1)                         # flat base, sits on ground / water
        if v.co.z > 0.32: v.co.z = 0.32 + (v.co.z - 0.32) * 0.3   # flat-ish top like tabular ice
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    o = _mesh_obj(name, bm, m, None, False, loc)           # flat shading = facets
    return o


def _snowfall_build(n, R, box=(14, 12, 7)):
    e = _empty('snowfall', (0, 0, 0)); fl = mat('flake', (1, 1, 1), shade=0.95)
    for i in range(n):
        p = (R.uniform(-box[0] / 2, box[0] / 2), R.uniform(-box[1] / 2, box[1] / 2), R.uniform(0, box[2]))
        f = _sphere(f'flake{i}', R.uniform(0.012, 0.03), p, fl, e, seg=8); f.visible_shadow = False
        f['p0'] = p; f['v'] = R.uniform(0.35, 0.8); f['ph'] = R.uniform(0, 6.28)
    e['box'] = list(box); _noink(*e.children)
    return e


def snowfall(e, t, wind=(0.25, 0.0), on=True):
    """flakes fall and drift, wrapping inside their box (pure function of t); on=False hides them (calm day)"""
    e.hide_render = not on
    if not on: return
    bx, by, bz = e['box']
    for f in e.children:
        x0, y0, z0 = f['p0']; v = f['v']; ph = f['ph']
        z = (z0 - v * t) % bz
        x = (x0 + wind[0] * t + 0.12 * math.sin(t * 1.3 + ph) + bx / 2) % bx - bx / 2
        y = (y0 + wind[1] * t + 0.08 * math.cos(t * 1.1 + ph) + by / 2) % by - by / 2
        f.location = (x, y, z)


def sea_wave(o, t, amp=0.03):
    """the sea and floes breathe gently (never idle water)"""
    o.location = (o.location[0], o.location[1], -0.12 + amp * math.sin(t * 0.9))


def thermometer(name, loc, height=0.8, col=(0.92, 0.18, 0.18), level=0.6, scale_marks=6):
    """3D thermometer prop (glass tube + red column on a pivot + bulb). therm_level() drops/raises it."""
    g = _empty(name, loc)
    glass = clear_mat(name + '_glass', (0.95, 0.98, 1.0), rough=0.05) if STYLE == 'soft' else \
        (T.glass(name + '_glass') if T is not None else clear_mat(name + '_glass'))
    red = mat(name + '_red', col, sss=0.0)
    hollow_tube(name + '_tube', 0.05, 0.042, height, (0, 0, height / 2 + 0.06), glass, parent=g)
    _ink(_sphere(name + '_bulb', 0.085, (0, 0, 0.0), red, g), 0.006)
    piv = _empty(name + '_col', (0, 0, 0.05), g)
    _cone(name + '_colm', 0.028, 0.028, height, (0, 0, height / 2), red, piv)
    piv.scale = (1, 1, max(level, 1e-3))
    for i in range(scale_marks):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=Vector((0.03, 0.01, 0.006)), verts=bm.verts)
        _mesh_obj(f'{name}_mark{i}', bm, mat('therm_mark', (0.1, 0.1, 0.12)), g, False,
                  (0.07, 0, 0.12 + i * height / scale_marks))
    return g


def therm_level(g, t, keys):
    """keys [(t, level 0..1), ...]: the column falls on '-40' and rises when the dad warms the egg"""
    O[g.name + '_col'].scale = (1, 1, max(1e-3, keys_value(t, keys)))
