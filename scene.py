"""scene.py - builds the whole world ONCE (Blender 5.3). anim.py then poses everything per frame.
Layout constants are plain Python (sim_test.py imports them without Blender); bpy is touched only inside build().

One big sheet of sea ice. Places (metres):
  HOLE1   the hunting hole (Scene 1-2), an ice slab over open water, cut-away corridor to the south
  LEAD    open water strip at x 37..43 (Scene 3 charge: the seal escapes into it)
  SLEEP   where the bear sleeps (Scene 4); it walks east toward the camp from 31 s
  CAMP    tent, KITCHEN (moved downwind = toward the west), FOOD box further out, SH snow house (door to the west)
  HOLE2   the morning hole (Scene 9-10), RIDGE where the people watch from
  Sky stages far away at x = 600 (the floating 'graphical intelligence' shots)."""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
HOLE1 = (0.0, 0.0)
HOLES = [(0.0, 0.0, 0.35), (10.0, 4.0, 0.3), (-8.0, 9.0, 0.3), (12.0, -9.0, 0.3), (-11.0, -3.0, 0.3)]
LEAD = ((40.0, -30.0), (40.0, 70.0), 6.0)
SEAL_HUNT = (35.6, 20.0)
CHARGE_FROM = (21.5, 20.6)
CHARGE_TO = (34.2, 20.0)
SLEEP = (30.0, -40.0)
CAMP = (90.0, -40.0)              # tent (door faces east, +X)
KITCHEN = (66.0, -46.0)           # 'downwind': the wind blows west, from the camp toward the bear
FOOD = (70.0, -54.0)
SH = (94.0, -32.0)                # snow house, door + trench to the WEST (heading 180)
SH_R = 1.7
TRENCH_OUT = (89.8, -32.0)        # where you stand after crawling out
BEAR_STOP = (60.0, -32.0)         # bear waits here ~30 m from the snow house door (Scene 8)
HOLE2 = (72.0, -58.0)
RIDGE = ((97.0, -71.0), (108.0, -56.0), 2.0)
WATCH = (101.0, -61.0)
SKY_HOLE = (600.0, 0.0, 0.0)
SKY_HAIR = (600.0, 60.0, 0.0)
SKY_SKIN = (600.0, 120.0, 0.0)
SKY_LAYERS = (600.0, -60.0, 0.0)
WIND = (-1.0, 0.0)                # the wind blows toward -X (west)

BEAR_COL = (0.96, 0.92, 0.80)
PARKA = {'arjun': (0.898, 0.224, 0.208), 'meera': (0.18, 0.722, 0.447), 'sam': (0.118, 0.533, 0.898)}   # #E53935 #2EB872 #1E88E5


def rig_map():
    """clip names, bone names and stride speeds of the downloaded models (fill in once with inspect_assets.py)"""
    return json.load(open(os.path.join(HERE, 'rig_map.json'), encoding='utf-8'))


def build():
    import bpy, toon as T, motion as M, nature as N, arctic as A, shots as S
    from mathutils import Vector
    N.STYLE = 'ink'
    sc = T.setup_render(fps=60)
    R = rig_map()
    O = T.O
    W = A.sea_ice(holes=HOLES + [(HOLE2[0], HOLE2[1], 0.35)], leads=[LEAD], ridges=[RIDGE,
                  ((-30.0, 30.0), (-12.0, 40.0), 1.6), ((120.0, -10.0), (135.0, -30.0), 2.4), ((50.0, 40.0), (70.0, 45.0), 1.8)])
    O['W'] = W
    T.sky((0.92, 0.80, 0.78))

    # ---------------------------------------------------------------- the animals (ready-made rigged models)
    def animal(key, name, loc=(0, 0, 0)):
        a = R[key]
        root = N.load_animal(os.path.join(HERE, a['file']), name, height=a['height'], loc=(loc[0], loc[1], 0),
                             face_deg=a.get('face_deg', 0), recolor=a.get('recolor') and {'*': tuple(a['recolor'])})
        root['face_deg'] = a.get('face_deg', 0)
        if key == 'bear': A.strip_teeth(root)            # no fangs or tooth rows: a cartoon bear (L2)
        white = key in ('bear', 'fox')                  # white fur must stay white in the shade (cool blue shade, not grey-brown)
        A.flatten(root, a['flat'] if isinstance(a.get('flat'), dict) else tuple(a['flat']),
                  shade=1.0 if key == 'bear' else 0.9 if white else 0.72,
                  tint=(0.823, 0.899, 1.09) if key == 'bear' else (0.80, 0.88, 1.12) if white else (0.92, 0.88, 1.0),
                  edge=0.12 if white else 0.32, fill=(0.9 if key == 'bear' else 0.6) if white else 0.0)   # H5: bear 0.9, the paw in its own shadow read as a ghost outline
        # bear: cream #F4EEDC lit, light blue #C9D6F0 shade only on the underside / far side (camera-facing = lit, L1)
        f = a['face']
        O['F_' + name] = A.face_rig('F_' + name, root, tuple(a['bones']['head']), radius=f['r'], forward=(1, 0, 0),
                                    skin=tuple(a['flat'] if not isinstance(a['flat'], dict) else a['flat']['*']),
                                    mouths=False, offset=tuple(f['offset']), brow=tuple(f.get('brow', (0.25, 0.22, 0.22))),
                                    pitch=f.get('pitch', 0.0), body=N.body_mesh(name) if f.get('snap', True) else None,
                                    inset=f.get('inset', 0.07), eye_depth=f.get('eye_depth', 0.5), side_eyes=f.get('side', 0.0), eye_scale=1.3,
                                    ear_bones=[b for k in ('ear_l', 'ear_r') for b in a['bones'].get(k, [])[:1]])   # big clear cartoon eyes
        return root
    bear = animal('bear', 'bear', HOLE1)
    seal = animal('seal', 'seal', (-4, 0))
    fox = animal('fox', 'fox', (6, 6))
    humans = {}
    for nm in ('arjun', 'meera', 'sam'):
        h = R['human']
        root = N.load_animal(os.path.join(HERE, h['file']), nm, height=h['height'], loc=(CAMP[0], CAMP[1] + 3, 0),
                             face_deg=h.get('face_deg', 0), recolor=None)
        humans[nm] = root; root['face_deg'] = h.get('face_deg', 0)
        A.dress_human(root, PARKA[nm], skin=(0.88, 0.66, 0.50))   # parka, hood + fur ring, mittens, trousers, boots
        O['F_' + nm] = A.face_rig('F_' + nm, root, tuple(h['bones']['head']), forward=(1, 0, 0), radius=0.13,   # the face fills the hood opening (L9)
                                  skin=(0.88, 0.66, 0.50), body=N.body_mesh(nm), eye_scale=1.0)   # H1: warm skin disc, eyes ~1/4 face width
    O['humans'] = humans
    F = O['F_arjun']; r = F['r']                       # scarf / face mask pulled up in Scene 6 (in face coordinates)
    dx_ = F['parts']['disc'].location.x + 0.22 * r            # in front of the face disc (H1)
    O['scarf'] = A.sphere('scarf', r * 0.75, (dx_, 0, -r * 0.55), T.toon('scarf_m', (0.98, 0.82, 0.2)), F['root'], (0.75, 1.15, 0.55), 16)
    O['scarf_neck'] = A.torus('scarf_neck', r * 1.0, r * 0.26, (r * 0.1, 0, -r * 1.35), T.toon('scarf_m', (0.98, 0.82, 0.2)), F['root'])   # down on the neck
    T.ink(O['scarf_neck'], 0.004)
    O['snow'] = N._snowfall_build(240, __import__('random').Random(5))

    # bear extras: snow pile (hook), breath clouds, x-ray copy, snow bursts
    O['pile'] = A.snow_pile('pile', bear, tuple(R['bear']['bones']['spine']), size=(1.0, 0.55, 0.3), offset=tuple(R['bear'].get('pile_offset', (0, 0, 0.3))))
    O['breath_bear'] = A.puffs_build('breath_bear', 8, (1, 1, 1), 0.45, 0.06)
    O['flake'] = A.sphere('flake', 0.028, (0, 0, -50), A.emit_mat('flake_m', (1, 1, 1)), None, (1, 1, 0.7), 10)   # lands on the nose
    T.ink(O['flake'], 0.004)
    O['breath_h'] = A.puffs_build('breath_h', 6, (1, 1, 1), 0.4, 0.035)
    O['X'] = A.xray_build('xray', bear)
    O['burst'] = A.burst_build('burst', 70)
    O['burst2'] = A.burst_build('burst2', 40, seed=3)
    O['ripple'] = A.cyl('ripple', 0.34, 0.01, (HOLE1[0], HOLE1[1], 0.02), A.emit_mat('ripple_m', (0.75, 0.9, 1.0), 1.0, 0.6), seg=28)
    T.noink(O['ripple'])

    # ---------------------------------------------------------------- Scene 2 graphics: seal paths under the ice, hole stage
    O['dashes'] = g = A.empty('dashes')
    loop = [(h[0], h[1]) for h in HOLES[1:]] + [HOLES[1][:2]]
    k = 0
    for (x0, y0), (x1, y1) in zip(loop, loop[1:]):
        n = int(math.dist((x0, y0), (x1, y1)) / 1.6)
        for i in range(n):
            u = (i + 0.5) / n
            d = A.box(f'dash{k}', (0.9, 0.3, 0.01), (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, 0.02), A.emit_mat('dash_m', (0.3, 0.6, 1.0), 1.4),
                      g, rot=(0, 0, math.atan2(y1 - y0, x1 - x0))); d['u'] = k; k += 1
    T.noink(*g.children)
    O['seal_icon'] = A.sphere('seal_icon', 0.45, (0, 0, 0.03), T.toon('sealicon', (0.42, 0.45, 0.50)), seg=12, scale=(1.6, 0.8, 0.12))
    O['smell_lines'] = A.puffs_build('smell_lines', 10, (1.0, 0.6, 0.2), 0.75, 0.18, 5)
    sg = A.empty('sniff')                               # s14a: 3 pale wavy scent lines drawn INTO the nose (not orange puffs)
    sm_ = A.emit_mat('sniff_m', (1.0, 0.97, 0.78), 1.2)
    for i in range(3):                                  # local +X = toward the nose; a gentle wave, 0.45 m long
        pts = [(0.26 * j / 24, 0.0, 0.02 * math.sin(j / 24 * math.tau * 1.5 + i)) for j in range(25)]
        o = A._arc(f'sniff_{i}', pts, 0.006, sm_, sg); T.noink(o); o.visible_shadow = False
    O['sniff'] = sg
    S.sky_stage('sky_hole', SKY_HOLE, radius=9)
    disc = A.empty('hole_disc', SKY_HOLE)
    A.cyl('hole_disc_ice', 1.6, 0.5, (0, 0, 0), T.toon('ice_disc', (0.86, 0.94, 1.0)), disc, seg=40)
    A.cyl('hole_disc_hole', 0.4, 0.52, (0, 0, 0), T.toon('sea', (0.20, 0.50, 0.78)), disc, seg=24)
    for c in disc.children: T.ink(c, 0.01)
    O['hole_disc'] = disc

    # ---------------------------------------------------------------- Scene 3: hair in the sky, skin section
    S.sky_stage('sky_hair', SKY_HAIR, radius=9)
    hair = A.empty('hair', SKY_HAIR)
    hm = T.toon('hair_out', (0.86, 0.94, 1.0), shade=0.9, shade_tint=(0.95, 0.98, 1.05))   # pale see-through-looking tube
    hin = T.toon('hair_in', (0.99, 1.0, 1.0), shade=0.97)                                  # lighter inside: it is HOLLOW
    hrim = T.toon('hair_rim', (0.62, 0.80, 0.98), shade=0.9)                               # the end-on ring
    for nm_ in ('hair_tube', 'hair_cut'):
        o_ = N.hollow_tube(nm_, 0.5, 0.36, 5.0, (0, 0, 0), hm, rot=(0, math.radians(90), 0), parent=hair)
        o_.data.materials.append(hin); o_.data.materials.append(hrim)
        sd_ = o_.modifiers['wall']; sd_.material_offset = 1; sd_.material_offset_rim = 2
    S.cut_open(O['hair_cut'], SKY_HAIR, normal=(0, -1, 0), cap_col=(0.85, 0.93, 1.0))   # camera side cut away: it is HOLLOW
    O['hair'] = hair
    S.sky_stage('sky_skin', SKY_SKIN, radius=9)
    O['skin'] = N.skin_section('skin', SKY_SKIN, size=(3.0, 2.0), layers=[('muscle', 0.5, (0.91, 0.314, 0.29)), ('fat', 1.0, (1.0, 0.788, 0.235)),
                                                                           ('skin', 0.15, (0.10, 0.10, 0.12))])
    O['skin'].location = (SKY_SKIN[0], SKY_SKIN[1], SKY_SKIN[2] - 1.0)
    # ruler next to the fat layer
    O['ruler'] = A.box('ruler', (0.06, 0.06, 1.0), (SKY_SKIN[0] + 1.6, SKY_SKIN[1] - 1.05, SKY_SKIN[2] - 0.0), T.toon('ruler', (0.95, 0.85, 0.2)))

    # ---------------------------------------------------------------- Scene 4: aurora, tent glow, smell clouds
    O['aurora'] = A.aurora('aurora', center=(40, 60, 35), width=260)
    O['tent'] = A.tent('tent', (CAMP[0], CAMP[1], 0))
    O['smell'] = A.puffs_build('smell', 16, (1.0, 0.62, 0.22), 0.7, 0.9, 11)

    # ---------------------------------------------------------------- Scene 5-6: stove, steam, food box, sleds, frost
    O['stove'] = A.stove('stove', (CAMP[0] + 1.6, CAMP[1], 0))
    O['steam'] = A.puffs_build('steam', 12, (1, 1, 1), 0.55, 0.07, 13)
    O['foodbox'] = A.food_box('foodbox', (CAMP[0] + 1.3, CAMP[1] + 1.0, 0))
    O['sleds'] = []
    for i in range(3):
        sl = A.sled(f'sled{i}', (CAMP[0] - 3 + i * 1.6, CAMP[1] - 3.5, 0))
        O['sleds'] += list(sl.children_recursive)
    O['frost'] = A.frost_build('frost', humans['arjun'], tuple(R['human']['bones']['hand_r']))
    O['phone'] = A.phone_prop('phone')                  # bright screen + camera bump: reads as a phone either way round
    _attach(A, O['phone'], humans['arjun'], R['human']['bones']['hand_r'], (0, 0.08, 0.02))
    flare_gun = A.flare_pistol                         # a real orange flare gun (fat barrel, red cartridge, grip, guard)
    O['flaregun'] = flare_gun('flaregun')
    _attach(A, O['flaregun'], humans['arjun'], R['human']['bones']['hand_r'], (0, 0.1, 0.03))
    O['flaregun_sam'] = flare_gun('flaregun_sam')       # s30: Sam packs the flare gun away
    _attach(A, O['flaregun_sam'], humans['sam'], R['human']['bones']['hand_r'], (0, 0.1, 0.03))
    O['bag'] = A.duffel('bag', (0, 0, -50))             # a duffel bag, not a box
    # Meera's notebook, held OPEN: mustard covers, white pages on both faces, a dark spine (reads whichever side faces us)
    O['notebook'] = A.box('notebook', (0.02, 0.34, 0.24), (0, 0, 0), T.toon('notebook', (0.95, 0.76, 0.19)))
    for sg in (1, -1):
        A.box(f'notebook_page{sg}', (0.004, 0.3, 0.2), (sg * 0.012, 0, 0), emit_white := A.emit_mat('page_white', (0.98, 0.98, 0.96)), O['notebook'])
        for k in range(3):
            A.box(f'notebook_line{sg}{k}', (0.004, 0.11, 0.008), (sg * 0.015, 0.08, 0.05 - k * 0.045), T.toon('ink_line', (0.2, 0.25, 0.35)), O['notebook'])
        A.box(f'notebook_spine{sg}', (0.005, 0.012, 0.22), (sg * 0.014, 0, 0), T.toon('ink_line', (0.2, 0.25, 0.35)), O['notebook'])
    T.ink(O['notebook'], 0.004)
    for k in range(7):                                  # spiral rings along the spine + a pencil: unmistakably a notebook
        A.torus(f'notebook_ring{k}', 0.014, 0.0028, (0, 0.0, -0.09 + k * 0.03), T.toon('ring_steel', (0.7, 0.72, 0.78)), O['notebook'], rot=(0, 0, 0), seg=12, seg2=5)
    pen = A.cyl('notebook_pencil', 0.007, 0.2, (0.02, 0.06, -0.02), T.toon('pencil', (1.0, 0.8, 0.15)), O['notebook'], (math.radians(90), 0, math.radians(20)), 8)
    A.cyl('notebook_pencil_tip', 0.007, 0.025, (0, 0, 0.112), T.toon('pencil_wood', (0.95, 0.78, 0.55)), pen, (0, 0, 0), 8, r2=0.0)
    A.cyl('notebook_pencil_eraser', 0.0072, 0.02, (0, 0, -0.108), T.toon('eraser', (0.95, 0.5, 0.6)), pen, (0, 0, 0), 8)
    T.ink(pen, 0.003)
    _attach(A, O['notebook'], humans['meera'], R['human']['bones']['hand_l'], (0, 0.12, 0.04))
    O['bino'] = A.icon_prop('bino', 'binoculars', s=0.48, card=False)   # x1.6: reads at phone size
    _attach(A, O['bino'], humans['arjun'], R['human']['bones']['hand_l'], (0, 0.08, 0.05))
    # vessels inside the finger (body window on the hand shot): a small stage near the hand at the cut
    O['vessels'] = v = A.empty('vessels', (0, 0, -50))
    for i in range(3):
        N.tube_organ(f'vessel{i}', [(0, -0.3 + i * 0.3, 0), (0.6, -0.3 + i * 0.3, 0.05), (1.2, -0.3 + i * 0.3, 0)], 0.08, parent=v)
    # body window: a SMALL glass circle on the wrist with thin branching red vessels inside (face stays visible)
    O['bubble'] = A.sphere('bubble', 0.075, (0, 0, -50), T.glass('bubble_glass', (0.8, 0.92, 1.0), 0.18), seg=24)
    T.ink(O['bubble'], 0.003)
    vm = T.toon('bvessel_m', (0.85, 0.12, 0.18))
    A.cyl('bvessel0', 0.007, 0.12, (0, 0, 0), vm, O['bubble'], (0, math.pi / 2, 0), 8)            # trunk
    for i, (x, a) in enumerate(((-0.03, 0.6), (-0.005, -0.6), (0.02, 0.55), (0.035, -0.5))):      # branches
        A.cyl(f'bvessel{i + 1}', 0.0045, 0.05, (x + 0.012, 0.018 * (1 if a > 0 else -1), 0), vm, O['bubble'], (0, math.pi / 2, a), 8)
    # white fingertips (frostnip) on the bare right hand
    O['tips'] = []
    for fn in ('thumb_03_r', 'index_03_r', 'middle_03_r', 'ring_03_r', 'pinky_03_r'):
        tp = A.sphere('tip_' + fn, 0.013, (0, 0, 0), T.toon('tip_white', (0.97, 0.98, 1.0), shade=0.9), seg=10)
        _attach(A, tp, humans['arjun'], (fn,), (0, 0, 0)); O['tips'].append(tp)
    # sky stage: parka layers vs bear layers
    S.sky_stage('sky_layers', SKY_LAYERS, radius=9)
    lay = A.empty('layers', SKY_LAYERS)
    for side, cols, labels in ((-1, [(0.898, 0.224, 0.208), (0.95, 0.76, 0.19), (0.96, 0.96, 0.96)], 'parka'),
                               (1, [(0.957, 0.933, 0.863), (0.10, 0.10, 0.12), (1.0, 0.788, 0.235)], 'bear')):
        for i, c in enumerate(cols):
            o = A.cyl(f'lay_{labels}{i}', 1.0 - 0.22 * i, 2.4, (0, side * 1.25, 0), T.toon(f'lay_{labels}{i}_m', c), lay, seg=40)
            T.ink(o, 0.008)
            S.cut_open(o, (SKY_LAYERS[0], SKY_LAYERS[1] + side * 1.25, SKY_LAYERS[2]), normal=(-1, 0, 0), cap_col=c)
    O['layers'] = lay

    # ---------------------------------------------------------------- Scene 7: snow house + air arrows + thermometers
    O['SH'] = A.snow_house('sh', (SH[0], SH[1], 0), r=SH_R, heading=180)
    O['ghost_dome'] = gd = A.sphere('ghost_dome', SH_R * 1.05, (SH[0], SH[1], 0), T.ghost(), seg=24, scale=(1, 1, 1))
    gd.visible_shadow = False; T.noink(gd)
    for nm, dy in (('wallA', 0.55), ('wallB', -0.55)):            # trench walls (the dug cold trap)
        T.ink(A.box('trench_' + nm, (2.4, 0.25, 0.35), (SH[0] - SH_R - 0.9, SH[1] + dy, 0.17), T.toon('snowblock', (0.96, 0.98, 1.0))), 0.006)
    O['air'] = air = A.empty('air', (SH[0], SH[1], 0))
    for i in range(4):                                  # blue sinks from the door down into the trench, orange rises
        A.arrow3d(f'cold{i}', 0.75, (0.18, 0.486, 0.965), air, (-SH_R + 0.25 - i * 0.6, 0, 0.9), (math.radians(180), 0, 0), r=0.075)
        A.arrow3d(f'warm{i}', 0.75, (1.0, 0.541, 0.165), air, (-0.75 + i * 0.5, 0.0, 0.9), (0, 0, 0), r=0.075)
    O['therm_out'] = N.thermometer('therm_out', (SH[0] - SH_R - 2.2, SH[1] - 1.2, 0), height=0.9, level=0.08)
    O['therm_in'] = N.thermometer('therm_in', (SH[0] + 0.4, SH[1] + 0.6, 0.5), height=0.9, level=0.55)

    # ---------------------------------------------------------------- Scene 8: footprints, flare
    O['prints'] = A.footprints('prints', [(BEAR_STOP[0] + 2, BEAR_STOP[1] - 1), (86.5, -30.0), (84.0, -36.0), (63.0, -34.5)], step=0.8, size=0.18)
    O['bprints'] = A.footprints('bprints', [SLEEP, (45.0, -36.0), BEAR_STOP], step=0.8, size=0.16)
    O['flare'] = A.flare_build('flare')

    # ---------------------------------------------------------------- Scene 10: the 5 rule icons + number
    ring = A.empty('rules', (0, 0, -50))
    for i, kind in enumerate(('food', 'layers', 'house', 'flare', 'binoculars')):
        A.icon_prop(f'rule{i}', kind, ring, (0, 0, 0), s=0.3,   # H3: pale yellow #FFF1B8 / pale blue #D6ECFF cards
                    card_col=(1.0, 0.945, 0.722) if i % 2 == 0 else (0.839, 0.925, 1.0))
    O['rules'] = ring
    M.sign3d('number', '1-3 a year', (0, 0, 0), rot=(90, 0, 0), size=0.45, col=(0.95, 0.85, 0.2))
    return sc


def _attach(A, o, root, bone_names, offset):
    """Parent a prop to a bone of a rigged character, `offset` in the bone's space."""
    arm, pb = A.find_bone(root, tuple(bone_names) if isinstance(bone_names, (list, tuple)) else bone_names)
    if not pb: print('attach: bone not found', bone_names); return
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = pb.name; o.location = offset
