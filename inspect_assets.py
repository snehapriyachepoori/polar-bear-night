"""inspect_assets.py - CLOUD ONLY (bpy). Measures the downloaded models so rig_map.json is real, not guessed.
/opt/bvenv/bin/python inspect_assets.py            -> asset_report.txt + rig_measured.json
For every assets/*.glb in rig_map.json:
  - all bone names, all clip (action) names with length
  - which candidate bone names matched (bones: head, jaw, neck, spine, hands, feet)
  - face_deg: the direction the model faces in rest pose (root -> head bone, in the ground plane)
  - height (rest bounding box)
  - stride speed per locomotion clip: how far a planted foot slides back per second (m/s, at model scale)
Then fix rig_map.json from rig_measured.json (face_deg, clip names, speeds) before any render."""
import sys, os, json, math
ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ROOT)
import bpy
from mathutils import Vector

R = json.load(open(os.path.join(ROOT, 'rig_map.json')))
rep = []; meas = {}
def say(*a): s = ' '.join(str(x) for x in a); print(s); rep.append(s)


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def foot_speed(arm, act, foot):
    """average backward speed of the foot while it is on the ground (lowest 25 % of its height)"""
    arm.animation_data.action = act
    f0, f1 = [int(x) for x in act.frame_range]; fps = bpy.context.scene.render.fps
    pts = []
    for f in range(f0, f1 + 1):
        bpy.context.scene.frame_set(f)
        p = arm.matrix_world @ arm.pose.bones[foot].head; pts.append((f, p.copy()))
    zs = [p.z for _, p in pts]; zlo = min(zs) + 0.25 * (max(zs) - min(zs))
    sp = []
    for (fa, a), (fb, b) in zip(pts, pts[1:]):
        if a.z <= zlo and b.z <= zlo: sp.append(((b - a).xy.length) * fps / (fb - fa))
    return round(sum(sp) / len(sp), 3) if sp else None


for name, cfg in R.items():
    if not isinstance(cfg, dict) or 'file' not in cfg: continue
    path = os.path.join(ROOT, cfg['file']) if cfg['file'].startswith('assets/') else os.path.join(ROOT, 'assets', cfg['file'])
    say('=' * 70); say(name, path)
    if not os.path.exists(path): say('  MISSING'); continue
    clear(); bpy.ops.import_scene.gltf(filepath=path)
    arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    if not arms: say('  no armature!'); continue
    arm = arms[0]; bones = [b.name for b in arm.data.bones]
    say('  bones', len(bones), ':', ', '.join(bones))
    acts = sorted(bpy.data.actions, key=lambda a: a.name)
    say('  clips:', ', '.join(f'{a.name}({(a.frame_range[1] - a.frame_range[0]) / 30:.2f}s)' for a in acts))
    m = {'bones': {}, 'clips': [a.name for a in acts]}
    for role, cands in cfg.get('bones', {}).items():
        hit = next((c for c in cands if c in bones), None)
        if hit is None:   # loose match
            low = [b for b in bones if any(c.lower().replace('_', '') in b.lower().replace('_', '').replace('.', '') for c in cands)]
            hit = low[0] if low else None
        m['bones'][role] = hit; say(f'  bone {role:10s} -> {hit}')
    for c, want in cfg.get('clips', {}).items():
        ok = any(a.name == want or a.name.endswith(want) for a in acts)
        say(f'  clip {c:10s} -> {want} {"OK" if ok else "NOT FOUND"}')
    # size and facing in rest pose
    arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
    meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.polygons      # same as nature.load_animal:
              and not o.name.startswith(('glTF_not_exported', 'Icosphere'))]        # bone-shape helpers don't count
    zs = [(o.matrix_world @ Vector(c)).z for o in meshes for c in o.bound_box]
    h = max(zs) - min(zs); m['height'] = round(h, 3); say(f'  rest height {h:.3f} m (rig_map wants {cfg.get("height")})')
    hb = m['bones'].get('head')
    if hb:
        hp = arm.matrix_world @ arm.data.bones[hb].head_local
        pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
        rp = Vector(((min(p.x for p in pts) + max(p.x for p in pts)) / 2, (min(p.y for p in pts) + max(p.y for p in pts)) / 2, 0))
        d = (hp - rp).xy                                   # head relative to the body's bbox centre
        fb = m['bones'].get('foot_l')
        if d.length < 0.1 * h and fb and arm.data.bones[fb].parent:   # upright biped: head is centred -> use the toes
            d = (arm.matrix_world @ arm.data.bones[fb].head_local - arm.matrix_world @ arm.data.bones[fb].parent.head_local).xy
        if d.length > 0.02:
            m['face_deg_measured'] = round(math.degrees(math.atan2(d.y, d.x)), 1)
            say(f'  model faces {m["face_deg_measured"]} deg (rig_map face_deg should be {-m["face_deg_measured"]:.0f}, now {cfg.get("face_deg")})')
    arm.data.pose_position = 'POSE'
    # stride speeds
    feet = [m['bones'].get(k) for k in ('foot_l', 'foot_r', 'hand_l', 'hand_r') if m['bones'].get(k)]
    if feet and not arm.animation_data: arm.animation_data_create()
    m['speed'] = {}
    for c, want in cfg.get('clips', {}).items():
        if c not in cfg.get('speed', {}): continue
        act = next((a for a in acts if a.name == want or a.name.endswith(want)), None)
        if not act or not feet: continue
        v = foot_speed(arm, act, feet[0]); sc = cfg.get('height', h) / h if h else 1.0
        m['speed'][c] = round(v * sc, 3) if v else None
        say(f'  stride {c:8s} {m["speed"][c]} m/s at film size (rig_map has {cfg["speed"][c]})')
    meas[name] = m

json.dump(meas, open(os.path.join(ROOT, 'rig_measured.json'), 'w'), indent=1)
open(os.path.join(ROOT, 'asset_report.txt'), 'w').write('\n'.join(rep) + '\n')
print('wrote asset_report.txt and rig_measured.json')
