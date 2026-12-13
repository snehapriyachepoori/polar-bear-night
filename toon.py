"""Comic-ink look for Blender 5.3 (EEVEE): flat 2-tone toon materials, black ink outlines,
lime-green 'ghost' preview material, simple build helpers.  Import from your scene.py:
    import toon as T
    sc = T.setup_render()
    wood = T.toon('wood', (0.78, 0.47, 0.22))
    T.ink(T.box('table', (2, 1, 0.1), (0, 0, 1), wood))
"""
import bpy, bmesh, math
from mathutils import Vector, Euler

O, MAT = {}, {}
INK = (0.04, 0.035, 0.04)


# ------------------------------------------------------------------ render setup
def setup_render(res=(1440, 2560), fps=60, freestyle=True, line_px=1.6):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try:
            sc.render.engine = eng; break
        except Exception:
            pass
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.fps = fps
    sc.view_settings.view_transform = 'Standard'      # flat colours stay exactly as picked
    sc.view_settings.look = 'None'
    ee = sc.eevee
    ee.taa_render_samples = 16
    for a, v in (('use_shadows', True), ('use_gtao', False), ('use_raytracing', False), ('use_bloom', False)):
        try: setattr(ee, a, v)
        except Exception: pass
    # flat light-grey ambient world (camera sees a sky colour you set with sky())
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value = (*lin((0.62, 0.80, 0.95)), 1); bg.inputs[1].default_value = 1.0
    amb = nt.nodes.new('ShaderNodeBackground'); amb.inputs[0].default_value = (1, 1, 1, 1); amb.inputs[1].default_value = 0.25
    lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(amb.outputs[0], mx.inputs[1]); nt.links.new(bg.outputs[0], mx.inputs[2])
    out = nt.nodes.new('ShaderNodeOutputWorld'); nt.links.new(mx.outputs[0], out.inputs[0]); O['sky'] = bg
    # vertical sky gradient seen by the camera: horizon -> middle -> zenith (sky_grad() sets the 3 colours)
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    el = ramp.color_ramp.elements; el[0].position = 0.0; el[1].position = 0.55; el.new(0.22)
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 260
    nt.links.new(tc.outputs['Generated'], vo.inputs['Vector'])
    st = nt.nodes.new('ShaderNodeMath'); st.operation = 'LESS_THAN'; st.inputs[1].default_value = 0.035   # tiny star dots
    nt.links.new(vo.outputs['Distance'], st.inputs[0])
    amt = nt.nodes.new('ShaderNodeMath'); amt.operation = 'MULTIPLY'; amt.inputs[1].default_value = 0.0; O['stars'] = amt
    nt.links.new(st.outputs[0], amt.inputs[0])
    add = nt.nodes.new('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'
    nt.links.new(amt.outputs[0], add.inputs['Factor']); nt.links.new(ramp.outputs['Color'], add.inputs['A'])
    add.inputs['B'].default_value = (1.0, 1.0, 0.95, 1)
    nt.links.new(add.outputs['Result'], bg.inputs[0]); O['sky_ramp'] = ramp
    # one sun gives the single crisp cast shadow seen in the references
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.0; sun.angle = math.radians(2)
    so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so)
    so.rotation_euler = Euler((math.radians(50), 0, math.radians(-35)))   # light comes from behind-left of a camera at -Y; keep sun on the camera side; O['sun'] = so
    cam = bpy.data.cameras.new('cam'); cam.lens = 32; cam.clip_start = 0.02; cam.clip_end = 500
    co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co; O['cam'] = co
    # Freestyle adds the thin inner ink lines (creases, edges) on top of the hull outlines
    if freestyle:
        try:
            sc.render.use_freestyle = True
            sc.render.line_thickness_mode = 'ABSOLUTE'; sc.render.line_thickness = line_px
            vl = sc.view_layers[0]; vl.use_freestyle = True
            fs = vl.freestyle_settings
            ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new('ink')
            if ls.linestyle is None: ls.linestyle = bpy.data.linestyles.new('ink')
            ls.select_by_visibility = True
            ls.select_silhouette = True; ls.select_border = True; ls.select_crease = True
            ls.linestyle.color = INK; ls.linestyle.thickness = line_px
            vl.freestyle_settings.crease_angle = math.radians(120)
            fs.use_culling = True          # only geometry in view: without it one frame of the big ice set needs ~13 GB
            ni = bpy.data.collections.new('NOINK'); sc.collection.children.link(ni)        # fine detail (grass) gets no ink lines
            ls.select_by_collection = True; ls.collection = ni; ls.collection_negation = 'EXCLUSIVE'
        except Exception as e:
            print('freestyle unavailable, hull outlines only:', e)
    return sc


def lin(c):
    """sRGB colour picker value (0-1) -> linear, so colours look exactly as picked."""
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def sky(col):
    sky_grad(col, col, col)


def sky_grad(horizon, mid, top):
    el = O['sky_ramp'].color_ramp.elements                # sorted by position: 0.0 horizon, 0.22 mid, 0.55 zenith
    for e, c in zip(el, (horizon, mid, top)): e.color = (*lin(c), 1)


def stars(k):
    O['stars'].inputs[1].default_value = k


def retint(name, lit, shade, edge=None):
    """re-colour a toon material for this frame (snow / ice take the sky's colour: pink dawn, gold morning, blue night)"""
    m = MAT.get(name)
    if not m: return
    ramp = next(n for n in m.node_tree.nodes if n.type == 'VALTORGB'); e = ramp.color_ramp.elements
    e[0].color = (*lin(shade), 1); e[1].color = (*lin(lit), 1)
    if edge is not None: e[1].position = edge


# ------------------------------------------------------------------ materials
RICH = {'dark': 1.0, 'sat': 1.0, 'shade': None}   # project look knobs: darker / more saturated / deeper shadow


def rich(col):
    """Darken and saturate a picked colour by the RICH knobs (keeps hue)."""
    g = sum(col) / 3.0
    c = [g + (x - g) * RICH['sat'] for x in col]
    return tuple(max(0.0, min(1.0, x * RICH['dark'])) for x in c)


def toon(name, col, shade=0.72, shade_tint=(0.92, 0.88, 1.0), grain=0.035, edge=0.32, fill=0.0):
    """Flat 2-tone colour: lit side = col, shadow side = col*shade (slightly cool). Paper grain on top.
    edge = light level below which the shade colour shows; fill > 0 lifts surfaces that face the camera into the lit
    colour (a cartoon fill light: only the underside and the far side stay in shade, the face is never patchy)."""
    if name in MAT: return MAT[name]
    col = rich(col)
    if RICH['shade'] is not None: shade = min(shade, RICH['shade'])
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    dif = nt.nodes.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = nt.nodes.new('ShaderNodeShaderToRGB'); L(dif.outputs[0], s2r.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    e = ramp.color_ramp.elements
    sh = lin(tuple(c * shade * t for c, t in zip(col, shade_tint)))
    e[0].position = 0.0; e[0].color = (*sh, 1)
    e[1].position = edge; e[1].color = (*lin(col), 1)
    if fill > 0:
        lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
        inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'MULTIPLY_ADD'      # (1 - facing) * fill
        inv.inputs[1].default_value = -fill; inv.inputs[2].default_value = fill; L(lw.outputs['Facing'], inv.inputs[0])
        mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'
        L(s2r.outputs[0], mx.inputs[0]); L(inv.outputs[0], mx.inputs[1]); L(mx.outputs[0], ramp.inputs[0])
    else:
        L(s2r.outputs[0], ramp.inputs[0])
    # paper grain: tiny noise multiplies the colour by +-grain
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; nz.inputs['Detail'].default_value = 1
    L(tc.outputs['Window'], nz.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 1 - grain; mr.inputs['To Max'].default_value = 1 + grain
    L(nz.outputs['Fac'], mr.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
    L(ramp.outputs[0], mul.inputs['A'])
    cmb = nt.nodes.new('ShaderNodeCombineColor'); [L(mr.outputs[0], cmb.inputs[i]) for i in range(3)]
    L(cmb.outputs[0], mul.inputs['B'])
    em = nt.nodes.new('ShaderNodeEmission'); L(mul.outputs['Result'], em.inputs[0])
    out = nt.nodes.new('ShaderNodeOutputMaterial'); L(em.outputs[0], out.inputs[0])
    MAT[name] = m; return m


def clean(name, col, rough=0.45, metal=0.0, emit=0.0):
    """'Invent it' mode: soft, near-real stylised material (no ink). Use with setup_render(freestyle=False),
    AO on and a warmer sun; skip ink() on objects."""
    if name in MAT: return MAT[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(col), 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*lin(col), 1); b.inputs['Emission Strength'].default_value = emit
    MAT[name] = m; return m


def glass(name='glass', col=(0.75, 0.9, 1.0), alpha=0.25):
    """See-through tank / window glass: flat tint, edges drawn by the ink."""
    if name in MAT: return MAT[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*lin(col), 1)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = alpha
    L(tr.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2])
    out = nt.nodes.new('ShaderNodeOutputMaterial'); L(mx.outputs[0], out.inputs[0])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    m.use_backface_culling = False
    MAT[name] = m; return m


def ghost(name='GHOST', col=(0.78, 1.0, 0.12)):
    """Signature lime-green preview of the next part. Animate with set_ghost(obj_or_mat, k): 0 hidden .. 1 full ghost."""
    if name in MAT: return MAT[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    ramp = nt.nodes.new('ShaderNodeMapRange'); ramp.inputs['To Min'].default_value = 0.12; ramp.inputs['To Max'].default_value = 0.5
    L(lw.outputs['Facing'], ramp.inputs['Value'])
    k = nt.nodes.new('ShaderNodeValue'); k.name = 'K'; k.outputs[0].default_value = 1.0
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    L(ramp.outputs[0], mul.inputs[0]); L(k.outputs[0], mul.inputs[1])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*lin(col), 1); em.inputs[1].default_value = 1.0
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader'); L(mul.outputs[0], mx.inputs[0])
    L(tr.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2])
    out = nt.nodes.new('ShaderNodeOutputMaterial'); L(mx.outputs[0], out.inputs[0])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    m.use_backface_culling = False
    MAT[name] = m; return m


def set_ghost(m, k):
    m.node_tree.nodes['K'].outputs[0].default_value = max(0.0, min(1.0, k))


def ink_mat():
    if 'INK' in MAT: return MAT['INK']
    m = bpy.data.materials.new('INK'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*INK, 1)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs[0])
    m.use_backface_culling = True
    for a in ('use_backface_culling_shadow',):      # the outline shell must never shadow its own object
        try: setattr(m, a, True)
        except Exception: pass
    MAT['INK'] = m; return m


# ------------------------------------------------------------------ build helpers
def _obj(name, bm, m, parent=None, smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    for mm in (m if isinstance(m, (list, tuple)) else [m]):
        if mm: me.materials.append(mm)
    if parent: o.parent = parent
    O[name] = o; return o


def ghost_box(name, size, loc, parent=None, rot=(0, 0, 0)):
    """Lime ghost preview volume (never casts shadows)."""
    o = box(name, size, loc, ghost(), parent, rot); o.visible_shadow = False; return o


def box(name, size, loc, m, parent=None, rot=(0, 0, 0), bevel=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    o = _obj(name, bm, m, parent); o.location = loc; o.rotation_euler = rot
    if bevel:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = 2
    return o


def cyl(name, r, depth, loc, m, parent=None, seg=32, rot=(0, 0, 0), r2=None, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    o = _obj(name, bm, m, parent, smooth); o.location = loc; o.rotation_euler = rot; return o


def sphere(name, r, loc, m, parent=None, scale=(1, 1, 1), seg=24):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    o = _obj(name, bm, m, parent, True); o.location = loc; o.scale = scale; return o


def open_box(name, size, loc, m, wall=0.03, parent=None):
    """Box with no lid (crate, tank, whelping box, chick box). Returns the parent empty."""
    sx, sy, sz = size
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.location = loc; O[name] = e
    if parent: e.parent = parent
    parts = [((sx, sy, wall), (0, 0, wall / 2)),
             ((sx, wall, sz), (0, sy / 2 - wall / 2, sz / 2)), ((sx, wall, sz), (0, -sy / 2 + wall / 2, sz / 2)),
             ((wall, sy, sz), (sx / 2 - wall / 2, 0, sz / 2)), ((wall, sy, sz), (-sx / 2 + wall / 2, 0, sz / 2))]
    for i, (s, p) in enumerate(parts):
        ink(box(f'{name}_{i}', s, p, m, e))
    return e


def ink(o, th=0.012):
    """Inverted-hull black outline (the thick contour line). th in metres: ~0.008 small props, 0.02 big sets."""
    im = ink_mat()
    if im.name not in [x.name for x in o.data.materials if x]: o.data.materials.append(im)
    md = o.modifiers.new('ink', 'SOLIDIFY'); md.thickness = th; md.offset = 1.0
    md.use_flip_normals = True; md.use_rim = False; md.material_offset = len(o.data.materials) - 1
    return o


def noink(*objs):
    """keep Freestyle lines off fine detail (grass blades, clover): lines would turn it into black specks"""
    ni = bpy.data.collections.get('NOINK')
    if not ni: return
    for o in objs:
        for c in list(o.users_collection): c.objects.unlink(o)
        ni.objects.link(o)


def no_shadow(*objs):
    """Walls, floors and big set pieces should not throw shadows over the set (the references only shadow props)."""
    for o in objs:
        o.visible_shadow = False
        for c in o.children: c.visible_shadow = False


def look(cam, loc, target, lens=None):
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    if lens: cam.data.lens = lens


def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
