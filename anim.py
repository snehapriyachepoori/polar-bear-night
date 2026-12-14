"""anim.py - poses the whole world for any time t (seconds). A pure function of t: every frame renders alone.

Two layers:
  1. PURE PLANNER (no Blender): bear_state(t), seal_state(t), fox_state(t), human_state(name, t), cam_spec(shot, t)
     -> positions, headings, clip samples, faces, arm poses. test_motion.py checks these on the laptop:
     no teleports inside a shot, nobody overlaps, walking speed == clip stride speed (no foot sliding).
  2. APPLY (Blender): apply(shot, t) writes the plan into the scene + the per-shot visibility + camera.

Natural movement rules (production plan, Part C):
  - every body movement is a recorded clip; locomotion clips are phase-locked to the distance travelled
    (u = metres / stride speed), so feet never slide while speeding up or slowing down;
  - 0.25 s crossfades between clips; heavy starts (bear: 3 strides to top speed) and skids;
  - nothing is ever frozen: breathing, ear flicks, weight shifts; the head turns before the body moves.
"""
import math
from mathutils import Vector
from timing import SHOTS, REWINDS, E, END, FPS
from scene import (HOLE1, HOLES, SEAL_HUNT, CHARGE_FROM, CHARGE_TO, SLEEP, CAMP, KITCHEN, FOOD, SH, SH_R,
                   TRENCH_OUT, BEAR_STOP, HOLE2, WATCH, SKY_HOLE, SKY_HAIR, SKY_SKIN, SKY_LAYERS, rig_map)
import arctic as A

R = rig_map()
XF = 0.0
BLEND = 0.25
HUMANS = ('arjun', 'meera', 'sam')


# ================================================================== pure helpers
def rewind_time(t):
    """same maths as motion.rewind_time (kept here so the planner needs no Blender)"""
    for tp, h, back, sp in sorted(REWINDS):
        r0 = tp + h; r1 = r0 + (tp - back) / sp
        if tp <= t < r0: return tp
        if r0 <= t < r1: return tp - (t - r0) * sp
    return t


def shot_of(t):
    for n, a, b in SHOTS:
        if a <= t < b: return n, a, b
    return SHOTS[-1]


def plan(f):
    t = f / FPS
    return t, [(shot_of(t)[0], 1.0)]


def heading_to(a, b): return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def ahead(p, hdg, d): return (p[0] + math.cos(math.radians(hdg)) * d, p[1] + math.sin(math.radians(hdg)) * d)


FAR = (0.0, 0.0)          # hidden actors stand far below the ice (z = -200)


# ------------------------------------------------------------------ segment timelines
class Seg:
    """One action of an actor: t0..t1, a clip, and where the root is.
    kind 'at':   stands at (x, y, heading)                        u = (t - t0) * rate
    kind 'path': travels pts at top speed v (accel / decel ramps)  u = metres / stride speed of the clip
    kind 'turn': turns on the spot from h0 to h1 at (x, y)         u = (t - t0) * rate"""
    def __init__(s, t0, t1, clip, kind='at', loop=True, rate=1.0, at=None, pts=None, v=1.0, acc=0.6, dec=0.6,
                 z=0.0, h1=None, stride=None, hide=False, fit=True):
        s.t0, s.t1, s.clip, s.kind, s.loop, s.rate = t0, t1, clip, kind, loop, rate
        s.at, s.pts, s.v, s.acc, s.dec, s.z, s.h1, s.stride, s.hide, s.fit = at, pts, v, acc, dec, z, h1, stride, hide, fit
        if kind == 'path' and fit:                     # arrive exactly when the segment ends (no jump into the next one)
            L = sum(A._seglens(pts)); room = (t1 - t0) - (acc + dec) / 2 - 0.02
            if room > 0.05: s.v = L / room
        if kind == 'path' and stride:                  # never play a clip faster than 2.4x: at top speed the feet may glide a little
            s.stride = max(stride, s.v / 2.4)

    def where(s, t):
        if s.hide: return FAR[0], FAR[1], 0.0, -200.0, 0.0, 0.0
        if s.kind == 'path':
            L = sum(A._seglens(s.pts)); d, vel, _ = A.travel_s(t, s.t0, L, s.v, s.acc, s.dec)
            p, h = A.path_point(s.pts, d)
            _, h2 = A.path_point(s.pts, min(L, d + max(s.v, 0.5) * 0.25))
            hd = math.degrees(A.turn_heading(h, h2, 0.5))
            return p[0], p[1], hd, s.z, d, vel
        if s.kind == 'turn':
            k = A.smooth((t - s.t0) / max(1e-6, s.t1 - s.t0))
            dh = (s.h1 - s.at[2] + 180) % 360 - 180
            return s.at[0], s.at[1], s.at[2] + dh * k, s.z, 0.0, 0.0
        return s.at[0], s.at[1], s.at[2], s.z, 0.0, 0.0

    def u(s, t):
        if s.kind == 'path':
            d = s.where(t)[4]
            return d / max(1e-6, s.stride or s.v)
        return max(0.0, t - s.t0) * s.rate

    def end_xyh(s):
        x, y, h, z, _, _ = s.where(s.t1 if s.kind != 'path' else 1e9)
        return (x, y, h)


def check_segments():
    """every path must finish inside its own segment (else the actor would jump at the next one)"""
    bad = []
    tls = dict(BEAR_A=BEAR_A, BEAR_B=BEAR_B, BEAR_C=BEAR_C, FOX=FOX, ARJUN=ARJUN, ARJUN_B=ARJUN_B, MEERA=MEERA, SAM=SAM)
    for nm, tl in tls.items():
        for sg in tl:
            if sg.kind == 'path' and sg.fit:
                L = sum(A._seglens(sg.pts)); te = A.travel_s(0.0, sg.t0, L, sg.v, sg.acc, sg.dec)[2]
                if te > sg.t1 + 0.02 and sg.t1 < 79: bad.append(f'{nm} {sg.clip} {sg.t0:.2f}-{sg.t1:.2f} needs until {te:.2f}')
    return bad


def run_timeline(segs, t, clipnames):
    """-> (x, y, heading, z, items for A.pose_clips, active seg, speed). Crossfade from the previous seg over
    BLEND s at the start of each seg (the previous clip keeps playing during the fade)."""
    i = 0
    for k, s in enumerate(segs):
        if s.t0 <= t: i = k
    s = segs[i]
    x, y, h, z, d, vel = s.where(t)
    items = [(clipnames.get(s.clip, s.clip), s.u(t), 1.0, s.loop)]
    if i > 0 and t - s.t0 < BLEND and not s.hide and not segs[i - 1].hide:
        w = A.smooth((t - s.t0) / BLEND); p = segs[i - 1]
        items = [(clipnames.get(p.clip, p.clip), p.u(t), 1 - w, p.loop), (clipnames.get(s.clip, s.clip), s.u(t), w, s.loop)]
    return x, y, h, z, items, s, vel


# ================================================================== THE BEAR
B = R['bear']; BC = B['clips']; BW = B['speed']['walk']; BR = B['speed']['run']; HA = B['head_ahead']
BELLY_Z = -0.48               # the sphinx / belly pose: Idle lowered until the chest lies on the ice
BWV, BRV = 1.3, 10.0          # travel speeds the story timing was written for (stride = clip speed, measured in rig_map)
HB1 = (HOLE1[0] - HA, HOLE1[1], 0.0)                         # lying with its chin at the hole, facing +X
HB2 = (HOLE2[0] - HA, HOLE2[1], 0.0)
WALK_IN_START = (HB1[0] - 2.25, 0.8)
EAT = (HB1[0], HB1[1], 0.0)


def _walk_end(t0, pts, v, acc=0.6, dec=0.6):
    return A.travel_s(0.0, t0, sum(A._seglens(pts)), v, acc, dec)[2]


P_TO_STOP = [SLEEP, (45.0, -36.0), BEAR_STOP]
T_ARRIVE = _walk_end(31.4, P_TO_STOP, BWV)
P_CLOSER = [BEAR_STOP, (63.6, -32.0)]
P_CHASE = [(61.6, -32.0), (70.0, -36.5), (78.0, -41.0)]
P_LEAVE_B = [(63.6, -32.0), (58.0, -34.5), (52.0, -37.0)]
P_TO_HOLE2 = [(HB2[0] - 3.2, HB2[1] - 0.4), (HB2[0], HB2[1])]

COMMON = [
    Seg(-10.0, 5.12, 'idle', 'at', rate=0.35, at=HB1, z=BELLY_Z),                       # flat on its belly at the hole (Idle sunk
                                                                                        # into the ice: legs hidden, head up, level)
    Seg(5.12, 6.6, 'attack', 'at', loop=False, rate=1.1, at=HB1),                      # SNAP (crossfade done by 5.3)
    Seg(6.6, 8.2, 'idle', 'at', at=HB1),
    Seg(8.2, 10.6, 'walk', 'path', pts=[WALK_IN_START, (HB1[0], HB1[1])], v=BWV, stride=BW),
    Seg(10.6, 11.0, 'lie', 'at', loop=False, rate=2.0, at=HB1),
    Seg(11.0, 12.8, 'eat', 'at', rate=0.55, at=EAT),
    Seg(12.8, 14.0, 'walk', 'path', pts=[(HB1[0], HB1[1]), (HB1[0] - 0.6, HB1[1] + 0.25), (HB1[0] - 1.9, HB1[1] + 0.6)], v=BWV, stride=BW, fit=False),
    Seg(14.0, 14.4, 'idle', 'at', at=(CHARGE_FROM[0], CHARGE_FROM[1], heading_to(CHARGE_FROM, CHARGE_TO))),
    Seg(14.4, 16.15, 'run', 'path', pts=[CHARGE_FROM, CHARGE_TO], v=BRV, acc=0.8, dec=0.45, stride=BR),
    Seg(16.15, 22.5, 'idle2', 'at', at=(CHARGE_TO[0], CHARGE_TO[1], heading_to(CHARGE_FROM, CHARGE_TO))),
    Seg(22.5, 24.0, 'lie', 'at', loop=False, rate=1.0, at=(CHARGE_TO[0], CHARGE_TO[1], heading_to(CHARGE_FROM, CHARGE_TO))),
    Seg(24.0, 29.4, 'lie', 'at', loop=False, rate=50, at=(SLEEP[0], SLEEP[1], 20.0)),   # asleep, curled
    Seg(29.4, 31.4, 'idle', 'at', at=(SLEEP[0], SLEEP[1], 20.0)),     # wakes and gets up: head up by 29.65
    Seg(31.4, T_ARRIVE, 'walk', 'path', pts=P_TO_STOP, v=BWV, stride=BW),
    Seg(T_ARRIVE, 60.0, 'idle3', 'at', at=(BEAR_STOP[0], BEAR_STOP[1], 0.0)),
    Seg(60.0, 63.9, 'walk', 'path', pts=P_CLOSER, v=1.1, stride=BW),
]
# branch A (you run): it breaks into a run after you, then the rewind takes it back
BEAR_A = [s for s in COMMON if s.t0 < 60.0] + [
    Seg(60.0, 61.75, 'walk', 'path', pts=P_CLOSER, v=1.1, stride=BW, fit=False),
    Seg(61.75, 70.0, 'run', 'path', pts=[A.path_point(P_CLOSER, A.travel_s(61.75, 60.0, 3.6, 1.1)[0])[0]] + P_CHASE[1:],
        v=BRV, acc=0.8, dec=0.5, stride=BR, fit=False),
]
# branch B (you stand your ground), on its own clock tb = t - 2.3 (tb = 61.5 when the rewind ends at 63.8)
TB = 2.3
BEAR_B = [s for s in COMMON if s.t0 < 60.0] + [
    Seg(60.0, 63.87, 'walk', 'path', pts=P_CLOSER, v=1.1, stride=BW),
    Seg(63.87, 66.6, 'idle', 'at', at=(63.6, -32.0, 0.0)),                       # stops, ears back, unsure
    Seg(66.6, 66.75, 'idle2', 'at', at=(63.3, -32.0, 0.0)),                      # flinch back from the flare
    Seg(66.75, 67.3, 'walk', 'turn', at=(63.3, -32.0, 0.0), h1=160.0, rate=0.8),
    Seg(67.3, 80.0, 'walk', 'path', pts=[(63.3, -32.0)] + P_LEAVE_B[1:], v=BWV, stride=BW, fit=False),
]
BEAR_C = [
    Seg(72.0, 74.9, 'walk', 'path', pts=P_TO_HOLE2, v=BWV, stride=BW),
    Seg(74.9, 87.0, 'lie', 'at', loop=False, rate=1.0, at=HB2),
    Seg(87.0, 99.0, 'idle', 'at', at=(HB2[0], HB2[1], heading_to(HB2, (89.8, -32.0)))),   # gets up, faces Arjun / the camera
]


def bear_state(t):
    """-> dict: x, y, heading, z, items (clip samples), breath, head/ear/jaw keys"""
    if t >= 72.0: tl, ts = BEAR_C, t
    elif t >= 63.8: tl, ts = BEAR_B, t - TB
    else: tl, ts = BEAR_A, rewind_time(t)
    x, y, h, z, items, seg, vel = run_timeline(tl, ts, BC)
    st = dict(x=x, y=y, h=h, z=z, items=items, seg=seg.clip, vel=vel, ts=ts)
    # life on top of the clips
    rate, amt = 0.3, 0.012
    if 16.1 <= t < 21.0: rate, amt = 1.6, 0.045                               # panting after the charge
    if 24.0 <= t < 30.9 or t >= 74.9 or t < 5.25: rate, amt = 0.22, 0.02       # slow sleeping / waiting breaths
    st['breath'] = (rate, amt)
    head = []                                                                # (pitch, yaw) degrees on top of the clip
    if 9.6 <= t < 10.6: head = [(9.6, (0, 0)), (9.85, (-8, 25)), (10.1, (-8, -25)), (10.35, (-8, 18)), (10.6, (0, 0))]
    elif 14.0 <= t < 14.5: head = [(14.0, (0, 0)), (14.15, (12, 0)), (14.5, (0, 0))]
    elif 29.9 <= t < 31.2: head = [(29.9, (0, 0)), (30.1, (-15, 0)), (30.4, (25, -12)), (30.7, (25, 14)), (31.0, (20, 0)), (31.2, (0, 0))]
    elif T_ARRIVE <= t < 61.5: head = [(56.0, (0, 0)), (56.6, (15, 20)), (57.6, (15, -20)), (58.8, (10, 10)), (60.0, (5, 0)), (61.5, (0, 0))]
    elif 66.17 <= t < 68.9: head = [(66.17, (0, 0)), (66.6, (18, 0)), (68.9, (18, 0))]
    elif t >= 87.0: head = [(87.0, (0, 0)), (87.6, (6, 12)), (99.0, (6, 12))]                      # curious, head a little turned
    elif 68.9 <= t < 69.3: head = [(68.9, (18, 0)), (69.0, (30, -15)), (69.3, (5, 0))]          # flinch at the red burst
    st['head'] = head
    jaw = [(23.2, 0), (23.45, 32), (23.75, 32), (24.0, 0)] if 23.2 <= t < 24.0 else []
    if t < 5.12: jaw = [(-10.0, -34), (5.12, -34)]                                           # belly wait: mouth shut, staring
    if 15.7 <= t < 21.0: jaw = [(t, 20 + 9 * math.sin(math.tau * 1.6 * t))]                   # panting after the charge
    elif 29.4 <= t < 31.4: jaw = [(29.4, 0), (29.6, -34), (31.2, -34), (31.4, 0)]           # Idle hangs the jaw open: closed (no fangs)
    elif t >= 87.0: jaw = [(87.0, 0), (87.3, -45), (99.0, -45)]                                          # the ending: calm, mouth closed
    st['jaw'] = jaw
    ears = []
    if 0.5 <= t < 0.95: ears = [(0.55, 0), (0.65, 60), (0.95, 0)]                       # the one ear twitch (big, at 0.6)
    elif 29.55 <= t < 30.6: ears = [(29.55, 0), (29.7, -35), (30.6, -30)]              # snap forward (up by 29.8)
    elif 66.17 <= t < 69.6: ears = [(66.17, 0), (66.5, 40), (69.6, 40)]                # flat back: unsure
    else:
        ph = (t * 0.37) % 1.0                                                          # a flick every ~2.7 s
        if ph < 0.09: ears = [(t - ph / 0.37, 0), (t - ph / 0.37 + 0.08, 22), (t - ph / 0.37 + 0.24, 0)]
    st['ears'] = ears
    st['lunge'] = A.keys_value(t, [(5.12, 0.0), (5.3, 0.45), (5.75, 0.45), (6.1, 0.0)]) if 5.1 <= t < 6.2 else 0.0
    st['flinch'] = A.keys_value(t, [(68.9, 0.0), (69.05, -0.35), (69.4, 0.0)]) if 68.9 <= t < 69.4 else 0.0
    return st


# ================================================================== THE SEAL
SC = R['seal']['clips']


def seal_state(t):
    hide = dict(x=0, y=0, z=-200, h=0, pitch=0, items=[(SC['idle'], 0, 1, True)], vis=False)
    if 3.4 <= t < 4.6:
        k = (t - 3.4) / 1.2
        return dict(x=A.lerp(-2.6, -0.7, k), y=0.0, z=A.lerp(-3.2, -1.3, A.smooth(k)), h=0.0, pitch=20.0,
                    items=[(SC['swim'], t, 1, True)], vis=True)
    if 4.6 <= t < 5.3:
        k = A.smooth((t - 4.6) / 0.7)
        return dict(x=A.lerp(-0.7, 0.0, k), y=0.0, z=A.lerp(-1.3, -0.42, k), h=A.lerp(0.0, 180.0, k), pitch=A.lerp(20, 78, k),
                    items=[(SC['swim'], t * 0.6, 1, True)], vis=True)    # turns (around its upright body) to face the bear
    if 5.3 <= t < 6.6:                    # SNAP: head-first out of the hole into the bear's jaws, belly down, then pulled out
        if t < 5.5:
            k = A.smooth((t - 5.3) / 0.2)
            return dict(mouth='hole', head_z=A.lerp(-0.15, 0.3, k), h=180.0, pitch=78.0, items=[(SC['idle'], 0.0, 1, True)], vis=True)
        k = A.smooth((t - 5.5) / 0.6)
        return dict(mouth='jaw', h=180.0, pitch=A.lerp(78.0, 30.0, k), items=[(SC['swim'], t * 0.8, 1, True)], vis=True)
    if 11.0 <= t < 13.3:
        return dict(x=HB1[0] + HA + 0.15, y=0.35, z=0.0, h=95.0, pitch=0.0, items=[(SC['idle'], 0.0, 1, True)], vis=True)
    if 14.0 <= t < 15.2:
        return dict(x=SEAL_HUNT[0], y=SEAL_HUNT[1], z=0.0, h=0.0, pitch=0.0, items=[(SC['idle'], t, 1, True)], vis=True)
    if 15.2 <= t < 15.85:
        k = (t - 15.2) / 0.65
        return dict(x=A.lerp(SEAL_HUNT[0], 39.6, A.smooth(k)), y=SEAL_HUNT[1], z=-0.75 * A.smooth((k - 0.45) / 0.55),
                    h=0.0, pitch=-30.0 * A.smooth((k - 0.4) / 0.6), items=[(SC['shuffle'], t * 1.6, 1, True)], vis=True)
    return hide


# ================================================================== THE ARCTIC FOX
FC = R['fox']['clips']
FOX = [
    Seg(-10.0, 11.0, 'idle', 'at', hide=True),
    Seg(11.0, 12.0, 'sit', 'at', at=(1.85, 1.7, -140.0)),
    Seg(12.0, 13.1, 'sneak', 'path', pts=[(1.85, 1.7), (1.3, 1.2)], v=1.0, acc=0.3, dec=0.3, stride=R['fox']['speed']['sneak']),
    Seg(13.1, 13.4, 'jump', 'path', pts=[(1.3, 1.2), (0.55, 0.55)], v=3.0, acc=0.05, dec=0.05, stride=3.0),
    Seg(13.4, 14.0, 'run', 'path', pts=[(0.55, 0.55), (2.0, 2.4), (5.0, 5.5)], v=5.0, acc=0.2, dec=0.2, stride=R['fox']['speed']['run'], fit=False),
    Seg(14.0, 73.0, 'idle', 'at', hide=True),
    Seg(73.0, 75.2, 'walk', 'path', pts=[(HB2[0] - 5.6, HB2[1] + 2.2), (HB2[0] - 3.4, HB2[1] + 1.4)], v=1.5, stride=R['fox']['speed']['walk']),
    Seg(75.2, 99.0, 'sit', 'at', at=(HB2[0] - 3.4, HB2[1] + 1.4, -20.0)),
]


def fox_state(t):
    x, y, h, z, items, seg, vel = run_timeline(FOX, t, FC)
    return dict(x=x, y=y, h=h, z=z, items=items, vis=not seg.hide, vel=vel)


# ================================================================== THE PEOPLE
HC = R['human']['clips']; HWK = R['human']['speed']['walk']; HRN = R['human']['speed']['run']; HCR = R['human']['speed']['crawl']
HWKV, HRNV = 1.35, 5.5        # travel speeds the story timing was written for
DOOR = (CAMP[0] + 1.9, CAMP[1] + 0.3)
STOVE_HOME = (CAMP[0] + 2.6, CAMP[1] + 0.3)
SELFIE = (CAMP[0] + 2.5, CAMP[1] + 2.5)
SH_DOOR = (SH[0] - SH_R + 0.2, SH[1])
TRENCH_IN = (SH_DOOR[0] - 0.65, SH[1])
EMERGE = (TRENCH_OUT[0] + 1.1, TRENCH_OUT[1])                 # where you come up out of the trench
INSIDE = {'meera': (SH[0] - 0.75, SH[1] + 0.15), 'arjun': (SH[0], SH[1] + 0.15), 'sam': (SH[0] + 0.75, SH[1] + 0.15)}   # side by side for the cut-away camera
LINE = {'arjun': TRENCH_OUT, 'meera': (TRENCH_OUT[0] + 0.1, TRENCH_OUT[1] + 1.0), 'sam': (TRENCH_OUT[0] + 0.1, TRENCH_OUT[1] - 1.0)}
WATCHP = {'arjun': WATCH, 'meera': (WATCH[0] + 0.65, WATCH[1] - 0.6), 'sam': (WATCH[0] - 0.6, WATCH[1] + 0.7)}   # close: all 3 in s30
CAM_DIR = (0.58, 0.81)                                         # Scene 10: the bear (HOLE2) -> Arjun -> camera
H_CAM = math.degrees(math.atan2(CAM_DIR[1], CAM_DIR[0]))
H_BEAR_FROM_WATCH = heading_to(WATCH, HOLE2)


def _hide(t0, t1): return Seg(t0, t1, 'idle', 'at', hide=True)


ARJUN_A = [                                                    # up to the first rewind (state time)
    _hide(-10.0, 32.0),
    Seg(32.0, 36.2, 'crouch', 'at', at=(DOOR[0], DOOR[1], 0.0)),
]
ARJUN = [
    Seg(35.6, 36.2, 'crouch', 'at', at=(DOOR[0], DOOR[1], 0.0)),
    Seg(36.2, 36.5, 'idle', 'at', at=(DOOR[0], DOOR[1], 180.0)),
    Seg(36.5, 37.2, 'walk', 'path', pts=[DOOR, (CAMP[0] - 0.4, CAMP[1] - 0.6)], v=HWKV, stride=HWK, fit=False),
    Seg(37.2, 38.0, 'crouch', 'at', at=(KITCHEN[0] + 0.7, KITCHEN[1], 180.0)),
    Seg(38.0, 38.8, 'crouch', 'at', at=(FOOD[0] + 0.75, FOOD[1], 180.0)),
    Seg(38.8, 40.0, 'idle', 'at', at=(CAMP[0] + 2.2, CAMP[1] + 1.2, -60.0)),
    Seg(40.0, 48.0, 'idle', 'at', at=(SELFIE[0], SELFIE[1], -40.0)),
    Seg(48.0, 50.0, 'idle', 'at', at=(CAMP[0] - 1.8, CAMP[1] + 1.8, -20.0)),
    Seg(50.0, 53.2, 'idle', 'at', at=(TRENCH_IN[0] - 0.7, TRENCH_IN[1] - 1.0, 45.0)),
    Seg(53.2, 53.9, 'walk', 'path', pts=[(TRENCH_IN[0] - 0.7, TRENCH_IN[1] - 1.0), (TRENCH_IN[0] - 0.25, TRENCH_IN[1] - 0.3), TRENCH_IN], v=1.6, acc=0.2, dec=0.2, stride=HWK),
    Seg(53.9, 54.5, 'crawl', 'path', pts=[TRENCH_IN, SH_DOOR], v=1.3, acc=0.1, dec=0.1, stride=HCR),
    Seg(54.5, 58.0, 'sit', 'at', at=(INSIDE['arjun'][0], INSIDE['arjun'][1], 90.0), z=0.5),
    Seg(58.0, 58.55, 'crawl', 'path', pts=[EMERGE, TRENCH_OUT], v=1.3, acc=0.1, dec=0.15, stride=HCR),
    Seg(58.55, 61.5, 'idle', 'at', at=(TRENCH_OUT[0], TRENCH_OUT[1], 180.0)),     # up by 58.8: the stretch reads standing
]
ARJUN_RUN = Seg(61.5, 70.0, 'run', 'path', pts=[TRENCH_OUT, (TRENCH_OUT[0] - 0.8, TRENCH_OUT[1] - 4.0), (TRENCH_OUT[0] - 2.5, TRENCH_OUT[1] - 14.0)],
                v=HRNV, acc=0.35, dec=0.3, stride=HRN, fit=False)
ARJUN_B = [
    Seg(63.8, 72.0, 'idle', 'at', at=(TRENCH_OUT[0], TRENCH_OUT[1], 180.0)),
    Seg(72.0, 82.0, 'idle', 'at', at=(WATCHP['arjun'][0], WATCHP['arjun'][1], H_BEAR_FROM_WATCH)),
    Seg(82.0, 82.95, 'crawl', 'path', pts=[EMERGE, TRENCH_OUT], v=1.3, acc=0.1, dec=0.15, stride=HCR),
    Seg(82.95, 83.6, 'idle', 'at', at=(TRENCH_OUT[0], TRENCH_OUT[1], 180.0)),
    Seg(83.6, 84.2, 'walk', 'turn', at=(TRENCH_OUT[0], TRENCH_OUT[1], 180.0), h1=H_CAM, rate=0.6),
    Seg(84.2, 99.0, 'idle', 'at', at=(TRENCH_OUT[0], TRENCH_OUT[1], H_CAM)),
]


def _friend(name, crawl_in_t, crawl_out_t):
    """crawl_in_t: starts crawling in at the trench mouth; crawl_out_t: appears in the door crawling out"""
    inside = INSIDE[name]; line = LINE[name]
    side = 0.15 if name == 'meera' else -0.15
    watch = WATCHP[name]
    spot = (TRENCH_IN[0] - 1.3, TRENCH_IN[1] + 1.3) if name == 'meera' else (TRENCH_IN[0] - 2.0, TRENCH_IN[1] - 0.4)
    mouth = (TRENCH_IN[0], TRENCH_IN[1] + side)
    return [
        _hide(-10.0, 48.0),
        Seg(48.0, 50.0, 'sit', 'at', at=(CAMP[0] + 1.7, CAMP[1] + (0.5 if name == 'meera' else -0.5), 0.0)),
        Seg(50.0, crawl_in_t - 1.6, 'idle', 'at', at=(spot[0], spot[1], 40.0)),
        Seg(crawl_in_t - 1.6, crawl_in_t, 'walk', 'path', pts=[spot, mouth], v=1.6, acc=0.25, dec=0.25, stride=HWK),
        Seg(crawl_in_t, crawl_in_t + 0.6, 'crawl', 'path', pts=[mouth, SH_DOOR], v=1.3, acc=0.1, dec=0.1, stride=HCR),
        Seg(crawl_in_t + 0.6, crawl_out_t, 'sit', 'at', at=(inside[0], inside[1], 90.0), z=0.5),
        Seg(crawl_out_t, crawl_out_t + 0.75, 'crawl', 'path', pts=[SH_DOOR, mouth], v=1.3, acc=0.1, dec=0.1, stride=HCR),
        Seg(crawl_out_t + 0.75, crawl_out_t + 1.9, 'walk', 'path', pts=[mouth, (line[0] + 0.6, line[1]), line], v=1.9, acc=0.2, dec=0.25, stride=HWK),
        Seg(crawl_out_t + 1.9, 72.0, 'idle', 'at', at=(line[0], line[1], 180.0)),
        Seg(72.0, 82.0, ('idle' if name == 'meera' else 'crouch'), 'at', at=(watch[0], watch[1], H_BEAR_FROM_WATCH + (25 if name == 'meera' else -10))),
        _hide(82.0, 99.0),
    ]


MEERA = _friend('meera', 52.75, 64.0)
SAM = _friend('sam', 53.3, 64.75)
FRIENDS_A_INSIDE = {'meera': INSIDE['meera'], 'sam': INSIDE['sam']}      # during the running branch they stay inside


def human_state(name, t):
    if name == 'arjun':
        if t < 35.6:
            ts = rewind_time(t); tl = ARJUN_A
        elif t < 61.5: ts = t; tl = ARJUN
        elif t < 63.8:
            ts = rewind_time(t); tl = ARJUN + [ARJUN_RUN] if ts >= 61.5 else ARJUN
        else: ts = t; tl = ARJUN_B
    else:
        ts = t; tl = MEERA if name == 'meera' else SAM
    x, y, h, z, items, seg, vel = run_timeline(tl, ts, HC)
    st = dict(x=x, y=y, h=h, z=z, items=items, vis=not seg.hide, vel=vel, ts=ts)
    st['act_t'] = ts if name == 'arjun' and (t < 35.6 or 61.5 <= t < 63.8) else t
    st['face'], st['pose'], st['head'] = _acting(name, st['act_t'], ts)
    return st


def _acting(name, t, ts):
    """FACE keys, ARM pose keys and head look keys (pitch, yaw) for each person - the expression journey of the
    screenplay: happy -> frozen -> focus -> proud -> wonder -> grin -> scared -> relief -> cold -> impressed ->
    sleepy -> uh-oh -> panic -> brave -> relief -> proud -> cheeky."""
    if name == 'arjun':
        face = [(32.0, 'happy'), (33.5, 'joy_closed'), (34.4, 'joy_closed'),
                (35.6, 'focus'), (38.3, 'proud'), (38.8, 'proud'),
                (40.0, 'wonder'), (41.0, 'grin'), (42.6, 'uhoh'), (43.6, 'scared'), (46.9, 'relief'), (47.4, 'proud'),
                (48.0, 'cold'), (50.4, 'impressed'), (52.6, 'proud'), (54.5, 'cold'), (55.6, 'relief'), (56.6, 'joy_closed'),
                (58.0, 'sleepy'), (58.9, 'neutral'), (59.2, 'uhoh'), (60.0, 'scared'), (61.5, 'panic'),
                (63.8, 'scared'), (64.0, 'brave'), (68.2, 'brave'), (69.0, 'wonder'), (69.8, 'relief'), (70.4, 'happy'),
                (72.0, 'focus'), (76.2, 'proud'),
                (82.0, 'sleepy'), (82.8, 'joy_closed'), (84.0, 'happy'), (86.0, 'cheeky')]
        if t < 35.6: face = [(32.0, 'happy'), (33.5, 'joy_closed')]
        pose = [(32.0, 'rub'), (32.5, 'pour'), (33.0, 'stir'), (33.5, 'rest'),
                (35.6, 'rest'), (36.35, 'carry'), (37.2, 'stir'), (38.0, 'carry'), (38.5, 'rest'), (38.9, 'thumbs'),
                (40.0, 'rest'), (40.45, 'mouth'), (40.7, 'phone'), (42.2, 'hand_look'), (45.0, 'hand_look'), (46.9, 'rest'), (47.4, 'thumbs'),
                (48.0, 'shiver'), (50.0, 'rest'), (54.5, 'rest'),
                (58.75, 'stretch'), (59.55, 'stretch'), (59.8, 'rest'), (63.8, 'rest')]
        if 61.5 <= t < 63.8: pose = [(61.5, 'rest')]
        pose += [(64.4, 'shout'), (65.0, 'rest')] + _clap(65.3, 67.4) + [(67.45, 'aim'), (68.6, 'aim'), (69.6, 'rest'), (70.5, 'high_five'), (71.2, 'rest'),
                                                                        (72.0, 'bino'), (76.0, 'carry'), (82.0, 'rest'), (82.6, 'stretch'), (83.4, 'rest'), (86.0, 'point')]
        if t < 35.6: pose = [(32.0, 'rub'), (32.5, 'pour'), (33.0, 'stir'), (33.5, 'rest')]
        head = [(40.0, (0, 0)), (40.2, (25, 0)), (40.9, (0, 0)), (42.2, (0, 0)), (42.4, (-25, 10)), (45.0, (-25, 10)), (45.2, (0, 0)),
                (58.7, (0, 0)), (58.9, (15, 0)), (59.55, (15, 0)), (59.8, (-30, 0)), (60.3, (-30, 0)), (60.5, (8, 0)), (64.3, (0, 0)), (64.45, (0, 70)), (64.9, (0, 70)), (65.1, (0, 0)),
                (72.0, (5, 0))]
        if t < 35.6: head = [(33.5, (0, 0)), (33.7, (15, 0)), (34.4, (15, 0))]
        return face, pose, head
    # friends
    out_t = 64.0 if name == 'meera' else 64.75
    face = [(48.0, 'cold'), (50.4, 'impressed'), (52.6, 'happy'), (54.5, 'cold'), (55.6, 'relief'), (56.6, 'joy_closed'),
            (58.0, 'sleepy'), (out_t, 'scared'), (out_t + 0.7, 'brave'), (69.0, 'wonder'), (69.8, 'relief'), (70.4, 'happy'),
            (72.0, 'proud' if name == 'meera' else 'happy')]
    pose = [(48.0, 'shiver'), (50.0, 'rest')] + _clap(out_t + 1.95, 67.4) + [(67.45, 'rest'), (70.5, 'high_five'), (71.2, 'rest'),
                                                                    (72.0, 'write' if name == 'meera' else 'pour')]
    return face, pose, []


def _clap(t0, t1):
    """look big and loud: arms up, clap, arms up ... (about 3 claps a second)"""
    out = []; t = t0; k = 0
    while t < t1:
        out.append((t, 'arms_up' if k % 2 == 0 else 'clap')); t += 0.17; k += 1
    return out


def pose_at(t, keys, blend=0.22):
    """-> {bone_key: (rx, ry, rz)} arm rotations blended between named poses"""
    P = R['human']['poses']
    if not keys: return {}
    seq = [k for k in sorted(keys) if k[0] <= t]
    if not seq: return {}
    cur = seq[-1]; prev = seq[-2] if len(seq) > 1 else None
    a = P.get(cur[1], {})
    if prev is None or t - cur[0] >= blend: return {b: tuple(v) for b, v in a.items()}
    p = P.get(prev[1], {}); u = A.smooth((t - cur[0]) / blend)
    return {b: tuple(A.lerp(x, y, u) for x, y in zip(p.get(b, (0, 0, 0)), a.get(b, (0, 0, 0)))) for b in set(a) | set(p)}


# ================================================================== CAMERA (one set-up per shot, hard cuts)
def _lerp3(a, b, k): return tuple(A.lerp(a[i], b[i], k) for i in range(3))


def _over_shoulder(p, target, back=2.2, side=0.5, z=1.8):
    """camera behind and beside a person at p, looking past them at target"""
    dx, dy = target[0] - p[0], target[1] - p[1]; L = math.hypot(dx, dy) or 1.0; fx, fy = dx / L, dy / L
    return (p[0] - fx * back - fy * side, p[1] - fy * back + fx * side, z)


def _u(t, a, b): return A.smooth((t - a) / max(1e-6, b - a))


def cam_spec(shot, t, P):
    """-> (loc, target, lens). P = positions of the actors for this frame:
    P['bear_head'], P['bear'], P['arjun_head'], P['arjun'], P['hand'] ... (world xyz)."""
    n, a, b = shot_of(t); u = _u(t, a, b)
    bx, by = P['bear'][0], P['bear'][1]; bh = P['bear_head']; bhd = P['bear_h']
    ar = P['arjun']; ah = P['arjun_head']
    if shot == 's01':                                    # low, close, in front of the face: face + hole in the lower 2/3
        nz, hole = Vector(P['bear_nose']), Vector((HOLE1[0], HOLE1[1], 0.0))
        sn = Vector(P['bear_snout']); f = Vector((sn.x, sn.y, 0)).normalized(); sd = Vector((-f.y, f.x, 0))
        mid = nz.lerp(hole, 0.35)
        cam = mid + f * 1.9 + sd * 1.15 + Vector((0, 0, 0.55 - mid.z))     # ~31 deg front 3/4: round, wide head, both ears
        return tuple(cam), tuple(mid + Vector((0, 0, 0.22))), A.lerp(35, 40, A.smooth(u))   # noticeable push-in
    if shot == 's02':                                    # still wide-ish, but the bear >= 30% of the frame height: snow piles read
        sn = bear_snout(); a0 = math.atan2(sn[1], sn[0]) + math.radians(35)   # front 3/4 of the real nose direction (L3)
        c = ((bh[0] + bx) / 2, (bh[1] + by) / 2, 0.35)                  # face + the snow on its back
        return (bh[0] + 3.0 * math.cos(a0), bh[1] + 3.0 * math.sin(a0), 1.2), c, 24
    if shot == 's03': return (-2.2, -4.6, A.lerp(-0.55, -0.25, u)), (-2.2, 0.0, A.lerp(-0.6, -0.3, u)), 28
    if shot == 's04a': return (0.95, 0.85, 0.32), (0.0, 0.0, 0.0), 50
    if shot == 's04b':
        sh = 0.05 * math.sin(t * 61) * max(0.0, 1 - (t - 5.3) / 0.4) if t >= 5.3 else 0.0
        hr = math.radians(bhd); fx, fy = math.cos(hr), math.sin(hr)     # in front of the face, a little to its side
        return (bh[0] + fx * 2.3 - fy * 1.0 + sh, bh[1] + fy * 2.3 + fx * 1.0, 0.75 + sh), (bh[0], bh[1], bh[2] - 0.1), 35
    if shot == 's05':
        ang = -1.9 + 0.3 * (t - a)
        return (SKY_HOLE[0] + math.cos(ang) * 6.0, SKY_HOLE[1] + math.sin(ang) * 6.0, 1.6), SKY_HOLE, 50
    if shot == 's06':                                    # straight down, all 5 holes + the bear in the frame
        xs = [h[0] for h in HOLES] + [bx]; ys = [h[1] for h in HOLES] + [by]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        # turned 90 deg (the long x spread runs up the tall frame) + 20 mm: ~55% of the old crane height
        z = max(((max(ys) - min(ys)) / 2 + 1.2) / 0.5625, (max(xs) - min(xs)) / 2 + 1.2) * 20 / 18
        return (cx - 0.01, cy, A.lerp(z, z * 0.95, u)), (cx, cy, 0.0), 20
    if shot == 's07':
        ang = math.radians(-50 + 12 * u)
        return (0.3 + 4.8 * math.cos(ang), 0.9 + 4.8 * math.sin(ang), 1.0), (0.35, 0.9, 0.4), 24
    if shot == 's08':
        # low tracking beside the running bear, on its right, a little ahead
        hr = math.radians(bhd)
        return (bx + math.cos(hr) * 2.0 + math.sin(hr) * 4.2, by + math.sin(hr) * 2.0 - math.cos(hr) * 4.2, 0.6), (bh[0], bh[1], 0.7), 28
    if shot == 's09': return (bx + 0.6, by - A.lerp(5.6, 4.4, u), 1.0), (bx, by, 0.75), 35
    if shot == 's10a':
        ang = math.radians(-50 + 12 * (t - a))           # 3/4 onto the open +x end: the hollow core shows as a ring
        end = (SKY_HAIR[0] + 1.6, SKY_HAIR[1], SKY_HAIR[2])
        return (end[0] + math.cos(ang) * 6.2, end[1] + math.sin(ang) * 6.2, 1.9), end, 35
    if shot == 's10b':
        return _lerp3((SKY_SKIN[0], SKY_SKIN[1] - 6.0, SKY_SKIN[2] + 4.0), (SKY_SKIN[0] + 0.2, SKY_SKIN[1] - 3.6, SKY_SKIN[2] + 0.6), u), \
            (SKY_SKIN[0], SKY_SKIN[1], SKY_SKIN[2] - 0.4), 35
    if shot == 's11':
        f = ahead((bx, by), bhd, 3.6)
        return (f[0] + 0.6, f[1] + 0.4, 0.5), (bh[0], bh[1], bh[2] - 0.1), 35
    if shot == 's12':
        # low, south of the sleeping bear, looking north: the bear big in the lower third, the aurora above it
        cy = SLEEP[1] - A.lerp(5.6, 4.4, u)
        return (SLEEP[0] + 0.8, cy, 0.7), (SLEEP[0] + 0.3, cy + 10.0, 0.7 + 10.0 * math.tan(math.radians(9))), 24
    if shot == 's13':
        return (60.0, -122.0, 40.0), (A.lerp(57.0, 63.0, u), -40.0, 0.0), 20
    if shot == 's14a':
        # straight in front of the FACE (not the body heading): from the side the eyes stood out of the head outline
        fc, fw = P['bear_face'], P['bear_snout']; n = math.hypot(fw[0], fw[1]) or 1.0; d = A.lerp(2.9, 2.6, u)
        ca, sa = math.cos(math.radians(-32)), math.sin(math.radians(-32)); fx, fy = fw[0] / n, fw[1] / n
        fx, fy = fx * ca - fy * sa, fx * sa + fy * ca     # front 3/4: the near side eye + the snout + the wrinkle read
        return (fc[0] + fx * d, fc[1] + fy * d, fc[2] + 0.2), (fc[0] + fw[0] / n * 0.2, fc[1] + fw[1] / n * 0.2, fc[2]), 50   # a bit above: brow, ears, snout bridge
    if shot == 's14b':
        hr = math.radians(bhd)
        return (bx - math.cos(hr) * 1.0 + math.sin(hr) * 4.4, by - math.sin(hr) * 1.0 - math.cos(hr) * 4.4, 1.1), (bx, by, 0.6), 28
    if shot in ('s15', 's16'):
        k = u if shot == 's15' else 1.0
        return (CAMP[0] + A.lerp(5.4, 4.7, k), CAMP[1] + 0.9, 1.2), (DOOR[0], DOOR[1], 0.75), 35
    if shot == 's17a': return (CAMP[0] + 1.0, CAMP[1] - 5.2, 1.3), (ar[0], ar[1], 0.9), 35
    if shot == 's17b': return (KITCHEN[0] - 3.0, KITCHEN[1] - 1.6, 1.2), (KITCHEN[0] + 1.8, KITCHEN[1] + 0.2, 0.6), 35   # the glowing tent far behind him
    if shot == 's17c': return (FOOD[0] + 2.4, FOOD[1] - 2.3, 1.0), (FOOD[0] + 0.4, FOOD[1], 0.45), 35
    if shot == 's17d':
        mid = (78.0, -46.0, 0.0)
        return _lerp3((78.0, -70.0, 13.0), (78.0, -76.0, 17.0), u), mid, 18
    if shot == 's18':
        up = A.keys_value(t, [(40.0, 0.0), (40.4, 1.0), (40.9, 1.0), (41.3, 0.0)])
        tgt = _lerp3((ah[0], ah[1], ah[2] - 0.1), (ah[0] - 14.0, ah[1] + 16.0, ah[2] + 18.0), up * 0.3)
        # south of Arjun looking north: Arjun in the lower half, the aurora over him; he lifts the phone, we tilt up a little
        return (ar[0] + 0.7, ar[1] - 3.0, 1.15), (ar[0], ar[1], ah[2] - 0.15 + 1.1 * up), 28
    if shot == 's19':
        hd = P['hand']; f = ahead((ar[0], ar[1]), P['arjun_h'], A.lerp(1.7, 1.4, u))   # in front of him: face + bare hand
        return (f[0] + 0.35, f[1] + 0.25, 1.45), ((hd[0] + ah[0]) / 2, (hd[1] + ah[1]) / 2, (hd[2] + ah[2]) / 2), 35
    if shot == 's20a':
        ang = math.radians(180 + 6 * math.sin((t - a) * 0.9))
        return (SKY_LAYERS[0] + math.cos(ang) * 6.4, SKY_LAYERS[1] + math.sin(ang) * 6.4, 1.3), (SKY_LAYERS[0], SKY_LAYERS[1], 0.1), 22   # both whole, room for labels
    if shot == 's20b': return (ar[0] + 2.0, ar[1] - 1.7, 1.55), (ah[0], ah[1], ah[2] - 0.15), 35
    if shot == 's21':
        j = 0.02 * math.sin(t * 23) + 0.015 * math.sin(t * 37)
        return (CAMP[0] + 4.3, CAMP[1] - 1.6 + j, 1.0 + j), (CAMP[0] + 1.4, CAMP[1], 0.6), 35
    if shot == 's22':
        if t < 52.4: loc = _lerp3((SH[0] - 7.0, SH[1] - 7.0, 1.2), (SH[0] - 7.0, SH[1] - 7.0, 5.0), _u(t, 50.0, 52.4))
        else: loc = _lerp3((SH[0] - 7.0, SH[1] - 7.0, 5.0), (SH[0] - 5.6, SH[1] - 2.6, 0.5), _u(t, 52.4, 53.4))
        return loc, (SH[0] - 1.4, SH[1] - 0.2, 0.9), 24
    if shot == 's23': return (SH[0] - 1.9, SH[1] + A.lerp(7.8, 7.3, u), 1.3), (SH[0] - 1.9, SH[1], 0.55), 22   # the whole cut-away   # dome + trench
    if shot == 's24a': return (TRENCH_OUT[0] - 2.6, TRENCH_OUT[1] - 2.6, 1.6), (ar[0] + 0.3, ar[1], 0.95), 35
    if shot == 's24b':
        f = ahead((ah[0], ah[1]), P['arjun_h'], A.lerp(1.15, 0.95, u))
        return (f[0], f[1] + 0.12, ah[2] + 0.05), ah, 50
    if shot == 's25': return _over_shoulder(ar, (bh[0], bh[1], bh[2] - 0.2), back=2.4, side=0.4, z=1.9), (bh[0], bh[1], bh[2] - 0.2), 40
    if shot == 's26':
        hr = math.radians(P['arjun_h']); hx, hy = math.cos(hr), math.sin(hr)
        if t < 62.6:                                     # part 1 (cut): close front 3/4, he runs at us, panic face
            sx, sy = -hy, hx
            c = (ar[0] + hx * 2.6 + sx * 1.0, ar[1] + hy * 2.6 + sy * 1.0, 1.35)
            return c, (ah[0] + hx * 0.3, ah[1] + hy * 0.3, ah[2] - 0.25), 40
        # part 2 (cut): the chase, long lens on the bear -> him line: him big in front, the galloping bear behind
        dx, dy = ar[0] - bx, ar[1] - by; sep = math.hypot(dx, dy) or 1.0; ux, uy = dx / sep, dy / sep
        cands = [(ar[0] + ux * 6.0 + sg * uy * 1.6, ar[1] + uy * 6.0 - sg * ux * 1.6) for sg in (1, -1)]
        cx_, cy_ = max(cands, key=lambda q: math.hypot(q[0] - CAMP[0], q[1] - CAMP[1]))   # H4: the side away from the tent,
        return (cx_, cy_, 2.1), (ar[0] - ux * 6.0, ar[1] - uy * 6.0, 0.7), 60          # higher: the tent drops out of frame
    if shot == 's27':
        # low behind the bear, long lens: its back in the foreground, the group standing tall and united in front of it
        dx, dy = bx - TRENCH_OUT[0], by - TRENCH_OUT[1]; L = math.hypot(dx, dy) or 1.0
        d = A.lerp(7.5, 6.5, u)
        return (bx + dx / L * d, by + dy / L * d, 2.2), (TRENCH_OUT[0], TRENCH_OUT[1] + 0.2, 1.0), 85
    if shot == 's28':                                    # wide high behind the group: group - flare - bear in one frame
        return (TRENCH_OUT[0] + 6.7, TRENCH_OUT[1] + 1.0, A.lerp(6.5, 6.9, u)), (77.0, -32.3, 0.0), 24
    if shot == 's29':
        final = ((HOLE2[0] - 0.4, HOLE2[1] + 4.6, 0.8), (HOLE2[0] - 1.0, HOLE2[1], 0.35))
        sn = bear_snout(); a0 = math.atan2(sn[1], sn[0]) + math.radians(40)      # low front 3/4 of the real face (L11)
        cp = Vector((bh[0] + 3.6 * math.cos(a0), bh[1] + 3.6 * math.sin(a0), 0.42))
        fw_ = (Vector((bh[0], bh[1], 0.42)) - cp).normalized(); rt = fw_.cross(Vector((0, 0, 1)))
        tg = Vector((bh[0], bh[1], bh[2] + 0.35)) + rt * 0.32                    # head in the left third, sunrise sky above it
        follow = (tuple(cp), tuple(tg))
        k = _u(t, 74.3, 75.2)
        return _lerp3(follow[0], final[0], k), _lerp3(follow[1], final[1], k), 35
    if shot == 's30':
        # front 3/4 of the three (faces, binoculars lowered, notebook, flare gun); the bear is revealed in s31 (crane up)
        ang = math.radians(H_BEAR_FROM_WATCH + 30 + 6 * u)
        gx = sum(p[0] for p in WATCHP.values()) / 3; gy = sum(p[1] for p in WATCHP.values()) / 3   # the group's centre
        return (gx + 4.0 * math.cos(ang), gy + 4.0 * math.sin(ang), 1.45), (gx, gy, 0.9), 26
    if shot == 's31': return _lerp3((82.4, -45.02, 30.0), (82.4, -45.02, 70.0), u), (82.4, -45.0, 0.0), 18
    if shot == 's32':
        return (ar[0] + CAM_DIR[0] * A.lerp(3.6, 3.0, u), ar[1] + CAM_DIR[1] * A.lerp(3.6, 3.0, u), 1.25), (ar[0], ar[1], 1.0), 35
    if shot == 's33':
        k = _u(t, 87.2, 88.2)
        lx, ly = -CAM_DIR[1], CAM_DIR[0]                    # a little to his side: the far bear shows beside him, not behind him
        a0 = (ah[0] - lx * 0.18, ah[1] - ly * 0.18, ah[2] - 0.2)   # framed toward his pointing hand (screen left)
        kk = A.smooth(k)                                    # 'rack to the bear behind': push past his shoulder onto
        tgt = _lerp3(a0, (bh[0], bh[1], bh[2] + 0.35), kk)   # the far bear (35 m) so its lifted face reads on a phone
        lo = A.lerp(0.42, 1.5, kk)                          # he steps out of the rack: no giant red blob, the bear is the subject
        return (ar[0] + CAM_DIR[0] * 2.7 + lx * lo, ar[1] + CAM_DIR[1] * 2.7 + ly * lo, 1.45), tgt, A.lerp(50, 280, kk)
    return (0, -10, 2), (0, 0, 0), 35


# ================================================================== sky + grades + world switches (pure)
SKY = [(0.0, (0.95, 0.80, 0.76), 24, -60), (1.6, (0.95, 0.80, 0.76), 24, -60), (2.15, (0.95, 0.80, 0.76), 24, -60),   # the sun
       (2.2, (0.92, 0.66, 0.58), 20, -62), (2.75, (0.92, 0.66, 0.58), 20, -62), (2.8, (0.80, 0.50, 0.52), 16, -64),      # drops
       (3.4, (0.80, 0.50, 0.52), 16, -64), (4.6, (0.86, 0.62, 0.62), 20, -64),                                           # at each cut
       (14.0, (0.86, 0.64, 0.64), 22, -60), (23.5, (0.62, 0.52, 0.66), 14, -60), (24.0, (0.06, 0.10, 0.22), 35, -140),
       (57.5, (0.06, 0.10, 0.22), 35, -140), (58.5, (0.40, 0.52, 0.75), 22, -100), (71.5, (0.52, 0.62, 0.82), 24, -100),
       (72.5, (0.99, 0.86, 0.62), 26, -80), (90.0, (1.0, 0.90, 0.70), 30, -80)]   # high enough: short, light shadows (L5)
PILE = [(1.6, 0.34), (2.17, 0.34), (2.2, 0.67), (2.77, 0.67), (2.8, 1.0), (5.29, 1.0), (5.31, 0.0)]   # 3 clear steps in s02
# sky gradient (horizon, middle, zenith) and the environment tint it throws on the snow / ice (lit, shade):
DAWN = ((1.0, 0.541, 0.314), (1.0, 0.369, 0.541), (0.42, 0.294, 0.784))          # #FF8A50 -> #FF5E8A -> #6B4BC8
DAWN_B = ((1.0, 0.47, 0.30), (0.92, 0.30, 0.50), (0.36, 0.24, 0.68))              # the sun drops (hook cut 2)
DAWN_C = ((0.95, 0.38, 0.30), (0.78, 0.25, 0.50), (0.27, 0.18, 0.55))             # and again (hook cut 3)
DUSK = ((0.85, 0.40, 0.45), (0.50, 0.30, 0.60), (0.20, 0.15, 0.45))
NIGHT_SKY = ((0.075, 0.29, 0.42), (0.06, 0.17, 0.32), (0.043, 0.07, 0.25))        # #134A6B -> #0B1240
DAWN2 = ((1.0, 0.72, 0.55), (0.92, 0.55, 0.70), (0.48, 0.36, 0.82))              # violet -> peach
MORNING = ((1.0, 0.765, 0.302), (1.0, 0.88, 0.62), (0.561, 0.827, 1.0))           # #FFC34D -> #8FD3FF
SKYG = [(0.0, DAWN), (2.15, DAWN), (2.2, DAWN_B), (2.75, DAWN_B), (2.8, DAWN_C), (3.4, DAWN_C), (4.6, DAWN), (14.0, DAWN),
        (23.5, DUSK), (24.0, NIGHT_SKY), (57.5, NIGHT_SKY), (58.5, DAWN2), (71.5, DAWN2), (72.5, MORNING), (90.0, MORNING)]
E_DAWN = ((1.0, 0.95, 0.93), (0.66, 0.77, 0.95), (0.557, 0.902, 0.941), (0.20, 0.62, 0.78))   # snow lit/shade, ice lit/shade
E_NIGHT = ((0.863, 0.902, 0.969), (0.30, 0.45, 0.85), (0.30, 0.60, 0.82), (0.12, 0.30, 0.62))   # lit #DCE6F7, blue only in shadow
E_DAWN2 = ((1.0, 0.94, 0.92), (0.68, 0.74, 0.96), (0.557, 0.902, 0.941), (0.20, 0.62, 0.78))
E_MORN = ((1.0, 0.98, 0.90), (0.66, 0.77, 0.95), (0.557, 0.902, 0.941), (0.20, 0.62, 0.78))
ENV = [(0.0, E_DAWN), (23.5, E_DAWN), (24.0, E_NIGHT), (57.5, E_NIGHT), (58.5, E_DAWN2), (71.5, E_DAWN2), (72.5, E_MORN), (90.0, E_MORN)]


def env_colours(t, shot=None):
    """sky gradient + snow / ice tint for time t (every set, never one flat colour; shadows a saturated blue)"""
    import toon as T
    flat = lambda v: tuple(x for c in v for x in c)
    sk = A.keys_value(t, [(k, flat(v)) for k, v in SKYG]); T.sky_grad(sk[0:3], sk[3:6], sk[6:9])
    ev = A.keys_value(t, [(k, flat(v)) for k, v in ENV])
    if shot == 's06': ev = (0.62, 0.78, 0.98) + tuple(ev[3:])         # top view = a map: pale-blue ground, not blank white
    for nm in ('snow', 'snowcap', 'snow_top', 'snowblock', 'trench'): T.retint(nm, ev[0:3], ev[3:6], edge=0.25)   # lit unless in a cast shadow (L4)
    for nm in ('ice', 'ice_block'): T.retint(nm, ev[6:9], ev[9:12])
    T.stars(A.keys_value(t, [(23.6, 0.0), (24.0, 0.9), (57.5, 0.9), (58.2, 0.0)]))


SNOWFALL = [('s01', 'light'), ('s02', 'light'), ('s04a', 'light'), ('s04b', 'light'), ('s12', 'heavy'), ('s14a', 'light'),
            ('s14b', 'light'), ('s21', 'storm'), ('s22', 'light')]
NIGHT = (24.0, 58.0)


def actor_positions(t):
    """root positions of all actors (for the overlap test and the cameras)"""
    out = {'bear': bear_state(t), 'seal': seal_state(t), 'fox': fox_state(t)}
    for n in HUMANS: out[n] = human_state(n, t)
    return out


# ================================================================== APPLY (Blender)
_BUILT = {}


SNOUT_LOCAL = (29.106, 5.145, 0.0)                     # head bone -> snout tip, bone-local (measured from the mesh)


def bear_snout():
    """world unit vector along the bear's real snout (the face frame is turned ~50 deg off it inside the head bone)"""
    import toon as T
    arm, pb = A.find_bone(T.O['bear'], _bones('bear', 'head'))
    return tuple(((arm.matrix_world @ pb.matrix).to_3x3() @ Vector(SNOUT_LOCAL)).normalized())


def _bones(key, part):
    return tuple(R[key]['bones'][part])


def _place(root, st):
    z_off = root.get('z_foot_offset', 0.0)
    root.location = (st['x'], st['y'], st.get('z', 0.0) + z_off)
    root.rotation_euler = (0, 0, math.radians(st['h'] + root.get('face_deg', 0.0)))


def _keys_rot(root, bones, t, keys, axis_pitch=(1, 0, 0), axis_yaw=(0, 0, 1)):
    if not keys or t < keys[0][0] or t > keys[-1][0]: return
    v = A.keys_value(t, keys)
    if isinstance(v, tuple):
        p, y = v
        A.bone_rot(root, bones, tuple(axis_pitch[i] * p + axis_yaw[i] * y for i in range(3)))
    else:
        A.bone_rot(root, bones, tuple(axis_pitch[i] * v for i in range(3)))


# animal acting: big cartoon eyes + brows over their own jaw/ear clips (film time, rewinds replay the same faces)
BEAR_FACE = [(0.0, 'focus'), (4.8, 'focus'), (5.15, 'brave'), (6.6, 'neutral'), (9.9, 'focus'), (12.6, 'focus'),
             (14.3, 'brave'), (15.9, 'uhoh'), (16.6, 'cold'), (17.8, 'panic'), (19.4, 'neutral'), (22.6, 'sleepy'),
             (24.0, 'sleepy'), (29.5, 'wonder'), (31.0, 'focus'), (58.0, 'focus'), (61.7, 'brave'), (68.4, 'scared'),
             (69.6, 'uhoh'), (72.0, 'neutral'), (74.0, 'cheeky'), (75.2, 'focus'), (80.0, 'happy'), (86.8, 'wonder')]
SEAL_FACE = [(0.0, 'neutral'), (3.4, 'wonder'), (5.0, 'scared'), (14.0, 'scared'), (15.0, 'relief')]
FOX_FACE = [(0.0, 'focus'), (11.0, 'cheeky'), (13.1, 'happy'), (13.4, 'scared'), (14.0, 'neutral'), (73.0, 'cheeky'), (75.2, 'happy')]


def apply(shot, t):
    import bpy, toon as T, motion as M, nature as N, shots as S
    from mathutils import Matrix
    O = T.O; W = O['W']
    cam = O['cam']
    bear = O['bear']; seal = O['seal']; fox = O['fox']; H = O['humans']

    # ---------------- sky, night, aurora, tent glow, snowfall
    A.sky_time(t, SKY); env_colours(t, shot)
    night = NIGHT[0] <= t < NIGHT[1]
    A.aurora_wave(O['aurora'], t, on=night)
    O['tent_glow'].hide_render = not night
    mode = dict(SNOWFALL).get(shot)
    N.snowfall(O['snow'], t, wind=(-2.5 if mode == 'storm' else -0.5, 0.0), on=mode is not None)
    W['corridor_lid'].hide_render = (shot == 's03')

    # ---------------- the bear
    bs = bear_state(t)
    A.reset_pose(bear); _place(bear, bs)
    if bs['lunge'] or bs['flinch']:
        hr = math.radians(bs['h']); d = bs['lunge'] + bs['flinch']
        bear.location = (bear.location[0] + math.cos(hr) * d, bear.location[1] + math.sin(hr) * d, bear.location[2])
    A.pose_clips(bear, bs['items'])
    A.breath(bear, t, *bs['breath'], bone=_bones('bear', 'chest'))
    arm_ = bpy.data.objects.get(bear.get('arm', ''))         # cartoon proportion: a rounder, bigger head (L3)
    for hb in (_bones('bear', 'head') if arm_ else ()):
        if hb in arm_.pose.bones: arm_.pose.bones[hb].scale = (1.12, 1.12, 1.12)
    ax = R['bear'].get('head_axes', {'pitch': [1, 0, 0], 'yaw': [0, 0, 1]})
    _keys_rot(bear, _bones('bear', 'head'), t, bs['head'], ax['pitch'], ax['yaw'])
    _keys_rot(bear, _bones('bear', 'jaw'), t, bs['jaw'], (0, 0, -1))      # measured: the jaw opens about -Z (X did nothing)
    _keys_rot(bear, _bones('bear', 'ear_l'), t, bs['ears'], (0, 0, 1)); _keys_rot(bear, _bones('bear', 'ear_r'), t, bs['ears'], (0, 0, 1))
    # world-space head aim on top of the clip: s14a wakes up (head lifts upright, turns to us), s33 looks at the camera
    O['F_bear']['wrinkle'] = A.keys_value(t, [(29.55, 0.0), (29.75, 1.0), (30.4, 1.0), (30.6, 0.0)]) if 29.55 <= t < 30.6 else 0.0
    A.face(O['F_bear'], t, BEAR_FACE, seed=7)
    jv = A.keys_value(t, bs['jaw']) if bs['jaw'] else 0.0      # the red mouth + tongue only while the mouth is open
    mo = jv > 4 or bs['seg'] in ('attack', 'attack2', 'eat')
    FPb = O['F_bear']['parts']                             # s14a: the nose twitches while it sniffs, streaks fly into it
    nk = 1 + 0.22 * max(0.0, math.sin(math.tau * 5.5 * t)) if 29.6 <= t < 30.8 else 1.0
    if 'nose' in FPb: FPb['nose'].delta_scale = (nk, nk, nk)
    fl = O['flake']; fl.hide_render = not (shot == 's01' and t >= 0.6)
    if shot == 's01' and t >= 0.6:                        # a snowflake drifts down and lands on the black nose at 1.3
        bpy.context.view_layer.update(); nz = FPb['nose'].matrix_world.translation + Vector((0, 0, 0.045))
        k_ = A.smooth(min(1.0, (t - 0.6) / 0.7)); w_ = (1 - k_) * 0.12 * math.sin(t * 7)
        fl.location = (nz.x + w_ + (1 - k_) * 0.1, nz.y + (1 - k_) * 0.05, nz.z + (1 - k_) * 0.7)
    sg_ = O['sniff']; A.show(sg_, shot == 's14a' and 29.55 <= t < 30.8)
    if shot == 's14a' and 29.55 <= t < 30.8:
        bpy.context.view_layer.update()
        nz = FPb['nose'].matrix_world.translation; sn = Vector(bear_snout())
        side = Vector((-sn.y, sn.x, 0)).normalized()
        for i, p_ in enumerate(sg_.children):              # 3 wavy lines fanned out, sliding into the nostrils
            u_ = ((t - 29.55) / 0.6 + i / 3) % 1.0; lane = (i - 1) * 0.07
            d_ = (sn * 1.0 + side * (i - 1) * 0.5 + Vector((0, 0, 0.15 + (i - 1) * 0.25))).normalized()   # line axis -> nose
            start = nz + d_ * (0.36 - 0.22 * u_) + Vector((0, 0, 0.02))
            p_.location = start; p_.rotation_euler = (-d_).to_track_quat('X', 'Z').to_euler()
            k_ = max(0.05, 1.0 - u_); p_.scale = (k_, 1, 1)
    for k in ('mouth_in', 'tongue'):
        if k in O['F_bear']['parts']: O['F_bear']['parts'][k].hide_render = not mo
    for nm in ('fox', 'seal'):                                  # their mouths stay closed (lip line only)
        for k in ('mouth_in', 'tongue'):
            if k in O['F_' + nm]['parts']: O['F_' + nm]['parts'][k].hide_render = True
    A.snow_pile_level(O['pile'], t, PILE)
    A.xray(O['X'], t, 16.4, 19.4)

    # ---------------- the seal
    ss = seal_state(t)
    A.reset_pose(seal)
    if ss.get('mouth'):
        bpy.context.view_layer.update()
        if ss['mouth'] == 'jaw':                           # seal's head held in the jaws, heading back toward the bear
            jp = A.bone_world(bear, _bones('bear', 'jaw')); hr = math.radians(bs['h'])
            ss = dict(ss, h=bs['h'] + 180.0, tgt=(jp[0] + math.cos(hr) * 0.06, jp[1] + math.sin(hr) * 0.06, jp[2] - 0.03))
        else:
            ss = dict(ss, tgt=(HOLE1[0], HOLE1[1], ss['head_z']))
        ss = dict(ss, x=0.0, y=0.0, z=0.0)
    seal.location = (ss.get('x', 0), ss.get('y', 0), ss.get('z', -200) + (seal.get('z_foot_offset', 0) if ss['vis'] else 0))
    # heading (world Z) * pitch (about the seal's own side axis) * the model's facing fix: pitch never rolls the seal
    seal.rotation_euler = (Matrix.Rotation(math.radians(ss['h']), 3, 'Z') @ Matrix.Rotation(math.radians(-ss['pitch']), 3, 'Y')
                           @ Matrix.Rotation(math.radians(seal.get('face_deg', 0.0)), 3, 'Z')).to_euler('XYZ')
    A.pose_clips(seal, ss['items'])
    if ss.get('tgt'):                                      # put the seal's HEAD bone exactly on the target point
        bpy.context.view_layer.update()
        hp = A.bone_world(seal, _bones('seal', 'head'))
        seal.location = tuple(seal.location[i] + ss['tgt'][i] - hp[i] for i in range(3))
    A.face(O['F_seal'], t, SEAL_FACE, seed=8)

    # ---------------- the fox
    fs = fox_state(t)
    A.reset_pose(fox)
    if fs['vis']: _place(fox, fs)
    else: fox.location = (0, 0, -200)
    A.pose_clips(fox, fs['items'])
    A.face(O['F_fox'], t, FOX_FACE, seed=9)

    # ---------------- the people (clips + arm poses + face + head look)
    for n in HUMANS:
        hs = human_state(n, t); root = H[n]
        A.reset_pose(root)
        if hs['vis']: _place(root, hs)
        else: root.location = (0, 0, -200)
        A.pose_clips(root, hs['items'])
        ta = hs['act_t']
        for bk, rot in pose_at(ta, hs['pose']).items():
            A.bone_rot(root, _bones('human', bk), rot)
        cur = [k for k in sorted(hs['pose'] or []) if k[0] <= ta]
        if cur and cur[-1][1] == 'point':                # index finger straight (rest pose), the others stay curled:
            arm_ = next(o for o in root.children_recursive if o.type == 'ARMATURE')   # reads as pointing, not a fist
            for i in (1, 2, 3):
                pb = arm_.pose.bones.get(f'index_0{i}_r')
                if pb: pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0)
        hx = R['human'].get('head_axes', {'pitch': [1, 0, 0], 'yaw': [0, 1, 0]})
        _keys_rot(root, _bones('human', 'head'), ta, hs['head'], hx['pitch'], hx['yaw'])
        A.breath(root, t, 0.3, 0.012, bone=_bones('human', 'spine'))
        A.face(O['F_' + n], ta, hs['face'] or [(0, 'neutral')], seed=HUMANS.index(n))
    ab = N.body_mesh('arjun'); k_ = H['arjun'].get('mitten_r_slot')   # Scene 6: glove off (40.5) until it flies back on (46.9)
    if k_ is not None:
        ab.material_slots[k_].material = T.MAT.get('arjun_skin' if 40.5 <= t < 46.9 else 'arjun_mitten_r') or ab.material_slots[k_].material
    O['scarf'].hide_render = not (47.2 <= t < 48.0)      # mask over the mouth only in s20b, then down on the neck
    bpy.context.view_layer.update()                    # the neck ring never covers the mouth: hidden while the head tips forward
    O['scarf_neck'].hide_render = t < 48.0 or O['F_arjun']['root'].matrix_world.col[0].z < -0.17
    for o in [O['phone']] + list(O['phone'].children_recursive): o.hide_render = not (40.75 <= t < 42.4)
    for o in [O['flaregun']] + list(O['flaregun'].children_recursive): o.hide_render = not (67.3 <= t < 72.0)
    for o in [O['flaregun_sam']] + list(O['flaregun_sam'].children): o.hide_render = not (72.0 <= t < 82.0)
    sp = WATCHP['sam']; O['bag'].location = (sp[0] - 0.1, sp[1] + 0.45, 0.15) if 72.0 <= t < 82.0 else (0, 0, -50)
    for o in [O['notebook']] + list(O['notebook'].children_recursive): o.hide_render = not (72.0 <= t < 79.0)
    tk = A.smooth((t - 42.6) / 0.5) if 42.6 <= t < 46.9 else 0.0       # fingertips turn white
    for o in O['tips']: o.hide_render = tk < 0.05; o.scale = (max(tk, 1e-3),) * 3
    for o in O.setdefault('horizon', [b for b in bpy.data.objects if b.name.startswith('horizon') and not (b.parent and b.parent.name.startswith('horizon'))]):
        o.scale = (1.0, 1.0, 0.3 if shot == 's33' else 1.0)   # H5: the 280 mm rack in s33 blew a ridge up into a huge slab
    if shot in ('s32', 's33'):                         # the camp sleds intruded at the frame edge there
        for o in O['sleds']: o.hide_render = True
    for c in [O['bino']] + list(O['bino'].children_recursive): c.hide_render = not (72.0 <= t < 79.0)
    bpy.context.view_layer.update()

    # ---------------- props and effects
    hs_a = human_state('arjun', t)
    st_cook = rewind_time(t) if t < 35.6 else t
    if t < 36.4: O['stove'].location = (STOVE_HOME[0], STOVE_HOME[1], 0)
    elif t < 37.2:
        hp = A.bone_world(H['arjun'], _bones('human', 'hand_r')); O['stove'].location = (hp[0], hp[1], max(0.0, hp[2] - 0.25))
    else: O['stove'].location = (KITCHEN[0], KITCHEN[1], 0)
    O['foodbox'].location = (CAMP[0] + 1.3, CAMP[1] + 1.0, 0) if t < 38.0 else (FOOD[0], FOOD[1], 0)
    if 33.0 <= st_cook < 36.2 and t < 36.2:
        A.puffs(O['steam'], st_cook, (STOVE_HOME[0], STOVE_HOME[1], 0.25), True, rise=0.35, spread=0.12, life=1.6, t0=33.0)
    elif 37.2 <= t < 38.0:
        A.puffs(O['steam'], t, (KITCHEN[0], KITCHEN[1], 0.25), True, rise=0.3, spread=0.12, life=1.6, wind=(-0.35, 0, 0))
    else: A.show(O['steam'], False)
    smell_path = [(CAMP[0] - 1.5, CAMP[1], 1.2), (75.0, -38.0, 2.0), (52.0, -39.0, 1.8), (SLEEP[0] + 1.6, SLEEP[1] + 0.4, 0.6)]
    A.puffs(O['smell'], t, None, 26.5 <= t < 30.2, life=3.2, path=smell_path, t0=26.5, spread=0.8)
    # scene 1 ripple + bursts
    O['ripple'].hide_render = not (4.6 <= t < 5.3)
    rk = 1 + 0.25 * math.sin((t - 4.6) * 18); O['ripple'].scale = (rk, rk, 1)
    hr = math.radians(bs['h'])
    A.snow_burst(O['burst'], t, 5.22, (bear.location[0], bear.location[1], 1.15), power=3.4, dur=1.0)   # visible AT 5.3
    A.snow_burst(O['burst2'], t, E['skid'], (bs['x'] + math.cos(hr) * 1.1, bs['y'] + math.sin(hr) * 1.1, 0.05), power=2.4, dur=0.9,
                 dir=(math.cos(hr) * 3, math.sin(hr) * 3, 0))
    # breath clouds in the cold (bear asleep / waiting, people at night)
    bh = A.bone_world(bear, _bones('bear', 'head'))
    sn = bear_snout()                                   # out of the real nose tip (not ahead of the body heading)
    A.puffs(O['breath_bear'], t, (bh[0] + sn[0] * 0.62, bh[1] + sn[1] * 0.62, max(0.06, bh[2] + sn[2] * 0.62)),
            shot in ('s04a', 's12', 's25') or (shot == 's01' and t >= 0.95), rise=-0.1 if shot == 's01' else 0.15,
            spread=0.05 if shot == 's01' else 0.15, grow=1.1 if shot == 's01' else 2.5,
            life=1.2 if shot == 's01' else 2.2, wind=(0.15, 0, -0.05) if shot == 's01' else (-0.2, 0, 0),
            t0=0.95 if shot == 's01' else 0.0)
    ah = A.bone_world(H['arjun'], _bones('human', 'head'))
    A.puffs(O['breath_h'], t, (ah[0] + math.cos(math.radians(hs_a['h'])) * 0.2, ah[1] + math.sin(math.radians(hs_a['h'])) * 0.2, ah[2] - 0.1),
            shot in ('s18', 's20b', 's24b', 's25', 's27'), rise=0.12, spread=0.08, life=1.6)
    # scene 2: holes pop, seal path, seal icon, smell lines
    for i, o in enumerate(W['holes']):
        k = 1.0
        if shot == 's06' and (i // 2) >= 1: k = max(1e-3, M.back_out((t - (8.2 + 0.06 * (i // 2))) / 0.12)) if t >= 8.2 + 0.06 * (i // 2) else 1e-3
        if shot == 's06': k *= 2.0                      # top view: holes drawn twice as big so they read on a phone
        o.scale = (k, k, 1)
    dash_on = shot == 's06' and t >= 8.3              # all 5 holes, the dashes and the seal icon are in by 8.5 s
    for d in O['dashes'].children: d.hide_render = not (dash_on and ((t - 8.3) * 250 > d['u']))
    O['seal_icon'].hide_render = not (shot == 's06' and t >= 8.4)
    if shot == 's06':
        loop = [(h[0], h[1]) for h in HOLES[1:]] + [HOLES[1][:2]]
        q, _ = A.path_point(loop, (t - 8.4) * 9.0 % sum(A._seglens(loop))); O['seal_icon'].location = (q[0], q[1], 0.03)
    A.puffs(O['smell_lines'], t, None, shot == 's06' and 10.0 <= t < 10.7, life=0.7, t0=10.0,
            path=[(0.0, 0.0, 0.1), (WALK_IN_START[0] + 1.4, 0.4, 0.6), (bh[0], bh[1], bh[2])], spread=0.1)
    # floating hole, hair, layers
    loc, rot = S.float_pose(t, 6.5, SKY_HOLE)
    O['hole_disc'].location = loc; O['hole_disc'].rotation_euler = tuple(math.radians(r) for r in rot)
    O['hair_tube'].hide_render = t >= E['hair_cut']; O['hair_cut'].hide_render = t < E['hair_cut']
    # x-ray, frost, magnifier bubble with the vessels
    fr = O['frost']; A.frost(fr, t, 42.4, 44.6)
    if not (42.4 <= t < 46.8): A.show(fr, False)
    bub = O['bubble']
    if 42.8 <= t < 45.0:
        hp = A.bone_world(H['arjun'], _bones('human', 'hand_r'))
        bub.location = (hp[0], hp[1], hp[2]); A.show(bub, True)         # ON the wrist
        k = max(1e-3, M.back_out((t - 42.8) / 0.3)); bub.scale = (k, k, k)
        thin = A.lerp(1.0, 0.3, A.smooth((t - 43.0) / 1.6))
        for c in bub.children: c.scale = (thin, thin, 1)
    else: A.show(bub, False)
    # scene 7: snow house builds itself, trench, ghost, cut-away, air arrows, thermometers
    SHd = O['SH']; ghost_k = A.keys_value(t, [(50.0, 0.0), (50.4, 1.0), (51.8, 1.0), (52.3, 0.0)]) if 50.0 <= t < 52.3 else 0.0
    T.set_ghost(T.ghost(), ghost_k); O['ghost_dome'].hide_render = ghost_k < 0.02
    built = t >= 50.0
    for pv in SHd['blocks']:
        t0 = 50.5 + pv['order'] * 0.024
        if not built: A.show(pv, False); continue
        M.fly_in(pv, t, t0, tuple(pv['home']), tuple(pv['rot']), frm=(0.0, 0.0, 3.0), spin=(0, 0, 160), dur=0.3)
        if shot == 's23' and pv.get('front'): A.show(pv, False)
    A.show(SHd['bench'], t >= 51.0)
    M.grow(SHd['trench'], t, E['trench'], axis='xyz', dur=0.35) if t >= 50.0 else A.show(SHd['trench'], False)
    for nm in ('trench_wallA', 'trench_wallB'): O[nm].hide_render = t < E['trench']
    for o in bpy.data.objects:                         # s20a: the sky-stage clouds read as stray white blobs at the edges
        if o.name.startswith('sky_layers_cl'): o.hide_render = shot == 's20a'
    if shot == 's23': O['trench_wallA'].hide_render = True          # cut-away: the near trench wall is cut off too
    air_on = shot == 's23'
    A.show(O['air'], air_on); A.show(O['therm_out'], air_on); A.show(O['therm_in'], air_on)
    if air_on:
        for c in O['air'].children:
            i = int(c.name[-1]); ph = ((t * 0.6) + i * 0.33) % 1.0
            cold = c.name.startswith('cold')
            c.location = (c.location[0], c.location[1], 1.0 - 0.75 * ph if cold else 0.8 + 0.6 * ph)
        N.therm_level(O['therm_in'], t, [(55.0, 0.12), (56.5, 0.55)])
    # scene 8: footprints, flare
    A.footprints_upto(O['prints'], 1e9, on=t >= 55.0)
    A.footprints_upto(O['bprints'], 1e9, on=t >= 56.0)
    A.flare(O['flare'], t, E['flare_fire'], E['flare_land'], (TRENCH_OUT[0] - 0.5, TRENCH_OUT[1] - 0.15, 1.35), (77.0, -32.3, 0.05),
            height=2.2, burn=4.0)
    # scene 10: the 5 rules around Arjun + the number on the snow
    ring = O['rules']
    if t >= 83.0 and shot != 's33':                    # s33 is a close-up: the ring's icons would sit right on the lens
        ring.location = (hs_a['x'], hs_a['y'], 1.05)
        for i, c in enumerate(sorted(ring.children, key=lambda o: o.name)):
            a_ = math.radians(180 - i * 45)                  # an ARCH in the camera's view plane around his head and
            lx, ly = -CAM_DIR[1], CAM_DIR[0]                  # shoulders (the ring had one icon right in front of his chest)
            c.location = (lx * math.cos(a_) * 0.6 + CAM_DIR[0] * 0.2, ly * math.cos(a_) * 0.6 + CAM_DIR[1] * 0.2, math.sin(a_) * 0.85 + 0.05)   # narrower: no card cut by the frame
            c.rotation_euler = (0, 0, math.radians(H_CAM + 90 + 8 * math.sin(t * 1.5 + i)))   # card faces the camera
            M.pop(c, t, 83.2 + 0.25 * i)
    else: A.show(ring, False)
    num = O['number']
    num.location = (hs_a['x'] + CAM_DIR[0] * 1.3, hs_a['y'] + CAM_DIR[1] * 1.3, 0.35)
    num.rotation_euler = (math.radians(90), 0, math.radians(H_CAM + 90))
    A.show(num, False)                                 # the number is a 2D sticker in post (the 3D sign read as a grey disc)

    # ---------------- camera last (actors are posed)
    bpy.context.view_layer.update()
    P = dict(bear=(bs['x'], bs['y'], 0.0), bear_h=bs['h'], bear_head=tuple(A.bone_world(bear, _bones('bear', 'head'))),
             arjun=(hs_a['x'], hs_a['y'], 0.0), arjun_h=hs_a['h'], arjun_head=tuple(ah),
             hand=tuple(A.bone_world(H['arjun'], _bones('human', 'hand_r'))))
    fm = O['F_bear']['root'].matrix_world                # the bear's FACE frame (the head turns away from the body heading)
    P['bear_face'] = tuple(fm.translation); P['bear_face_fw'] = tuple(fm.col[0][:3])
    P['bear_snout'] = bear_snout()
    P['bear_nose'] = tuple(O['F_bear']['parts']['nose'].matrix_world.translation)
    FP = O['F_bear']['parts']; fc = fm.translation      # the near (upper) eye and its outward direction
    ey = max((FP['eyeL'], FP['eyeR']), key=lambda o: o.matrix_world.translation.z)
    P['bear_eye'] = tuple(ey.matrix_world.translation); P['bear_eye_out'] = tuple((ey.matrix_world.translation - fc).normalized())
    loc, tgt, lens = cam_spec(shot, t, P)
    T.look(cam, loc, tgt, lens)
