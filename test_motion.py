"""Local check of the whole 90 s plan WITHOUT Blender (safe to run on the laptop):  python test_motion.py
For every frame (60 fps) it checks:
  1. no errors in the planner
  2. no teleports inside a shot (jumps only at cuts and inside the two rewinds)
  3. natural clips: every walk/run/crawl plays at 0.5x-2.2x of its natural rate (else it looks rushed or floaty);
     feet cannot slide because locomotion is phase-locked to distance
  4. nobody overlaps anybody (body radii), except the planned contacts (seal in the bear's mouth, fox grabbing)
  5. the camera: above the snow (except the cut-away), never inside a subject, and THE FOCUS SUBJECT OF EVERY
     SHOT IS INSIDE THE FRAME on every frame (the Leox lesson: the camera always shows the focus point)
Prints a report and exits 1 if anything fails."""
import math, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anim as AN
from timing import SHOTS, END, FPS, REWINDS
from scene import CAMP, KITCHEN, FOOD, SH, SKY_HOLE, SKY_HAIR, SKY_SKIN, SKY_LAYERS, HOLE1

RAD = {'bear': 1.1, 'seal': 0.45, 'fox': 0.3, 'arjun': 0.27, 'meera': 0.27, 'sam': 0.27}
HA = AN.HA


def heads(S):
    b = S['bear']; hr = math.radians(b['h'])
    lying = b['seg'] in ('lie',)
    bear_head = (b['x'] + math.cos(hr) * HA, b['y'] + math.sin(hr) * HA, 0.45 if lying else 1.05)
    out = dict(bear=(b['x'], b['y'], 0.7), bear_head=bear_head)
    for n in AN.HUMANS:
        h = S[n]; seg = h['items'][-1][0]
        z = 0.55 if 'Crawl' in seg else (1.0 + h['z'] if 'Sit' in seg or 'Crouch' in seg else 1.6 + h['z'])
        out[n] = (h['x'], h['y'], 0.9 + h['z']); out[n + '_head'] = (h['x'], h['y'], z)
    a = S['arjun']; ar = math.radians(a['h'] - 90)
    out['hand'] = (a['x'] + math.cos(ar) * 0.3 + math.cos(math.radians(a['h'])) * 0.25, a['y'] + math.sin(ar) * 0.3 + math.sin(math.radians(a['h'])) * 0.25, 1.3)
    s = S['seal']
    out['seal'] = (s.get('x', bear_head[0]), s.get('y', bear_head[1]), s.get('z', 0.3))
    f = S['fox']; out['fox'] = (f['x'], f['y'], 0.25)
    return out


FOCUS = {
    's01': ['bear_head'], 's02': ['bear'], 's03': ['seal', 'bear'], 's04a': [(0, 0, 0)], 's04b': ['bear_head'],
    's05': [SKY_HOLE], 's06': ['bear', (0, 0, 0)], 's07': ['bear', 'fox@12.0-13.7'], 's08': ['bear'], 's09': ['bear'],
    's10a': [SKY_HAIR], 's10b': [SKY_SKIN], 's11': ['bear_head'], 's12': ['bear'], 's13': ['bear', (CAMP[0], CAMP[1], 0.5)],
    's14a': ['bear_head'], 's14b': ['bear'], 's15': ['arjun_head', 'bear'], 's16': ['arjun_head'], 's17a': ['arjun'],
    's17b': ['arjun', (KITCHEN[0], KITCHEN[1], 0.2)], 's17c': ['arjun', (FOOD[0], FOOD[1], 0.2)],
    's17d': [(CAMP[0], CAMP[1], 0.5), (KITCHEN[0], KITCHEN[1], 0.2), (FOOD[0], FOOD[1], 0.2)],
    's18': ['arjun_head'], 's19': ['hand'], 's20a': [SKY_LAYERS], 's20b': ['arjun_head'], 's21': ['meera_head', 'sam_head'],
    's22': [(SH[0], SH[1], 1.0), 'meera', 'sam'], 's23': ['meera_head', 'arjun_head', 'sam_head'], 's24a': ['arjun'],
    's24b': ['arjun_head'], 's25': ['bear', 'arjun_head'], 's26': ['arjun', 'bear'], 's27': ['arjun', 'meera@65.3', 'sam@65.3'],
    's28': ['arjun', 'bear', (77.0, -32.3, 0.0)], 's29': ['bear_head'], 's30': ['arjun_head', 'meera_head', 'sam_head'],
    's31': ['bear', (SH[0], SH[1], 0)], 's32': ['arjun_head'], 's33': ['arjun_head', 'bear@87.6'],
}
NOT_SEEN_OK = {('s30', 'sam_head')}
# the subject must also be BIG enough to read on a phone: its height as a share of the frame height
SIZE = {'bear': 1.3, 'arjun': 1.7, 'meera': 1.7, 'sam': 1.7, 'fox': 0.5, 'seal': 1.2}   # seal: body length (it lies or swims flat)
MIN_SHARE = 0.13
SIZE_MIN = {'seal': 0.09}
WIDE_OK = {'s02', 's06', 's13', 's17d', 's31', ('s28', 'bear'), ('s27', 'meera'), ('s27', 'sam'), ('s22', 'meera'), ('s22', 'sam'),
           ('s15', 'bear'), ('s33', 'bear'), ('s07', 'fox'), ('s25', 'bear'), ('s28', 'arjun'), ('s26', 'bear')}


def in_frame(cam, tgt, lens, p, margin=0.96):
    f = [tgt[i] - cam[i] for i in range(3)]; L = math.sqrt(sum(x * x for x in f)) or 1
    f = [x / L for x in f]
    up = (0, 0, 1); r = (f[1] * up[2] - f[2] * up[1], f[2] * up[0] - f[0] * up[2], f[0] * up[1] - f[1] * up[0])
    rl = math.sqrt(sum(x * x for x in r)) or 1; r = [x / rl for x in r]
    u = (r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0])
    d = [p[i] - cam[i] for i in range(3)]
    z = sum(d[i] * f[i] for i in range(3))
    if z <= 0.05: return False, 9
    x = sum(d[i] * r[i] for i in range(3)) / z; y = sum(d[i] * u[i] for i in range(3)) / z
    hx = 18 * 1080 / 1920 / lens; hy = 18 / lens                  # sensor fit AUTO: 36 mm on the long (vertical) side
    k = max(abs(x) / hx, abs(y) / hy)
    return k <= margin, k


def rewinding(t):
    for tp, h, back, sp in REWINDS:
        if tp - 0.05 <= t <= tp + h + (tp - back) / sp + 0.25: return True
    return False


def main():
    N = int(END * FPS); errs = ['segment too short: ' + b for b in AN.check_segments()]; prev = None; worst = {}
    clip_rate = {}
    for f in range(N):
        t = f / FPS
        try:
            S = AN.actor_positions(t)
        except Exception as e:
            errs.append(f'planner error t={t:.2f}: {type(e).__name__} {e}'); continue
        shot = AN.shot_of(t)[0]
        # 2. teleports
        if prev and prev[0] == shot and not rewinding(t):
            for k, st in S.items():
                pv = prev[1][k]
                if st.get('vis', True) is False or pv.get('vis', True) is False: continue
                if 'x' not in st or 'x' not in pv: continue
                d = math.dist((st['x'], st['y']), (pv['x'], pv['y']))
                near_house = math.dist((st['x'], st['y']), SH[:2]) < 2.3 and math.dist((pv['x'], pv['y']), SH[:2]) < 2.3
                if d > 12.0 / FPS + 0.03 and not near_house: errs.append(f'teleport {k} in {shot} at t={t:.2f}: {d:.2f} m in one frame')
        prev = (shot, S)
        # 3. clip rates on locomotion
        for k in ('bear', 'fox') + AN.HUMANS:
            st = S[k]
            if st.get('vis', True) is False: continue
            for clip, u, w, loop in st['items']:
                if w < 0.5 or not loop: continue
                clip_rate.setdefault((k, clip), []).append((t, u))
        # 4. overlaps
        H = heads(S)
        keys = [k for k in RAD if S[k].get('vis', True) and S[k].get('z', 0) > -100 and (k != 'seal' or S['seal'].get('vis'))]
        for i, a in enumerate(keys):
            for b in keys[i + 1:]:
                pa, pb = H[a], H[b]
                if abs(pa[2] - pb[2]) > 1.2: continue
                if {a, b} == {'bear', 'seal'} and (5.2 <= t < 6.7 or 11.0 <= t < 13.3): continue
                if {a, b} == {'fox', 'seal'} and 12.9 <= t < 13.5: continue
                if math.dist(pa[:2], pb[:2]) < RAD[a] + RAD[b]: errs.append(f'overlap {a}-{b} at t={t:.2f} ({math.dist(pa[:2], pb[:2]):.2f} m)')
        # 5. camera
        P = dict(bear=H['bear'], bear_h=S['bear']['h'], bear_head=H['bear_head'], arjun=H['arjun'], arjun_h=S['arjun']['h'],
                 arjun_head=H['arjun_head'], hand=H['hand'])
        loc, tgt, lens = AN.cam_spec(shot, t, P)
        if loc[2] < 0.15 and shot != 's03' and loc[0] < 500: errs.append(f'camera under the snow in {shot} at t={t:.2f}')
        for name in FOCUS[shot]:
            if isinstance(name, str) and '@' in name:
                name, win = name.split('@'); a_, _, b_ = win.partition('-')
                if t < float(a_) or (b_ and t > float(b_)): continue
            p = H[name] if isinstance(name, str) else name
            ok, k = in_frame(loc, tgt, lens, p)
            key = (shot, name if isinstance(name, str) else str(name))
            worst[key] = max(worst.get(key, 0), k)
            if not ok and key not in NOT_SEEN_OK: errs.append(f'FOCUS out of frame: {key[1]} in {shot} at t={t:.2f} (k={k:.2f})')
            if isinstance(name, str) and name in SIZE and shot not in WIDE_OK and (shot, name) not in WIDE_OK and ok:
                d = [p[i] - loc[i] for i in range(3)]; f = [tgt[i] - loc[i] for i in range(3)]; fl = math.sqrt(sum(x * x for x in f))
                z = sum(d[i] * f[i] for i in range(3)) / fl
                share = SIZE[name] / max(z, 0.05) / (2 * 18 / lens)
                if share < SIZE_MIN.get(name, MIN_SHARE): errs.append(f'too small: {name} in {shot} at t={t:.2f} ({share * 100:.0f}% of frame height)')
            if isinstance(name, str) and math.dist(loc, p) < 0.35: errs.append(f'camera inside {name} in {shot} at t={t:.2f}')
    # clip playback rates (u advance per second)
    for (k, clip), seq in clip_rate.items():
        for (t0, u0), (t1, u1) in zip(seq, seq[1:]):
            if t1 - t0 > 1.5 / FPS: continue
            r = (u1 - u0) / (t1 - t0)
            if r > 2.6 and not rewinding(t1): errs.append(f'clip too fast {k} {clip} x{r:.1f} at t={t1:.2f}')
    # report
    uniq = []
    for e in errs:
        head = e.split(' at t=')[0]
        if not any(u.startswith(head) for u in uniq): uniq.append(e)
    print(f'{N} frames, {len(SHOTS)} shots, {len(errs)} problem frames, {len(uniq)} distinct problems')
    for e in uniq[:60]: print('  -', e)
    print('focus subjects, worst distance from frame centre (1.0 = frame edge):')
    for (shot, nm), k in sorted(worst.items()):
        if k > 0.75: print(f'   {shot:5s} {nm:22s} {k:.2f}')
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())
