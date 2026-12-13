"""timing.py - every cut and event time (seconds) of the 90 s film, straight from polar-bear-screenplay.md.
Screenplay FIRST: these picture times are fixed; the voice lines are placed into the scenes by voice_place.py.
python timing.py  prints the table."""
END = 90.0
FPS = 60

# (shot, t0, t1, scene, what)   one row per camera set-up; hard cuts (style.json "xf": 0)
SHOTS_FULL = [
    ('s01', 0.0, 1.6, 1, 'bear frozen at the hole, low beside its head'),
    ('s02', 1.6, 3.4, 1, 'time jumps 1h/2h/3h, wide, snow piles on its back'),
    ('s03', 3.4, 4.6, 1, 'side cut-away: seal swims up under the ice'),
    ('s04a', 4.6, 5.3, 1, 'close-up: the water in the hole ripples, nose pokes out'),
    ('s04b', 5.3, 6.5, 1, 'SNAP: lunge, snow explodes off the back, pull back'),
    ('s05', 6.5, 8.2, 2, 'the breathing hole floats in the sky'),
    ('s06', 8.2, 11.0, 2, 'top view: 5 holes, seal path, bear sniffs and picks the hole'),
    ('s07', 11.0, 14.0, 2, 'bear eats, fox creeps in and steals'),
    ('s08', 14.0, 16.4, 3, 'charge at 40 km/h, the seal escapes, skid, panting'),
    ('s09', 16.4, 19.4, 3, 'X-ray: heating yellow -> red'),
    ('s10a', 19.4, 21.0, 3, 'one hair floats in the sky and cuts open: hollow'),
    ('s10b', 21.0, 22.4, 3, 'dive: black skin + 10 cm fat'),
    ('s11', 22.4, 24.0, 3, 'lies on the ice to cool, yawns'),
    ('s12', 24.0, 26.5, 4, 'night: sleeps curled under the aurora'),
    ('s13', 26.5, 29.5, 4, 'high wide: smell clouds ride the wind from the far tent'),
    ('s14a', 29.5, 30.4, 4, 'face: nose wrinkles, ears snap forward'),
    ('s14b', 30.4, 32.0, 4, 'stands, walks toward the glow (follow cam)'),
    ('s15', 32.0, 34.4, 5, 'Arjun cooks noodles at the tent door, bear far behind'),
    ('s16', 34.4, 36.2, 5, 'red X, freeze, rewind'),
    ('s17a', 36.2, 37.2, 5, 'picks up the stove, walks off'),
    ('s17b', 37.2, 38.0, 5, 'cooks far away, downwind'),
    ('s17c', 38.0, 38.8, 5, 'seals the food in the hard box, further out'),
    ('s17d', 38.8, 40.0, 5, 'wide: tent - kitchen - food in a line, thumbs up'),
    ('s18', 40.0, 42.2, 6, 'aurora selfie, glove off'),
    ('s19', 42.2, 45.0, 6, 'white fingers, frost, timer'),
    ('s20a', 45.0, 46.8, 6, 'sky stage: parka layers vs bear layers, cut open'),
    ('s20b', 46.8, 48.0, 6, 'glove back on, mask up, thumbs up'),
    ('s21', 48.0, 50.0, 7, 'tent shakes, friends shiver'),
    ('s22', 50.0, 54.5, 7, 'snow house builds itself, trench digs lower, they crawl in'),
    ('s23', 54.5, 58.0, 7, 'cut-away: cold air sinks, warm air stays up'),
    ('s24a', 58.0, 59.4, 8, 'Arjun crawls out, stretches, sees footprints'),
    ('s24b', 59.4, 60.0, 8, 'his face: uh-oh, looks up'),
    ('s25', 60.0, 61.5, 8, 'over the shoulder: curious bear 30 m away'),
    ('s26', 61.5, 64.0, 8, 'he runs, it chases, X, rewind'),
    ('s27', 64.0, 67.5, 8, 'stand still, call the group, look big, shout'),
    ('s28', 67.5, 72.0, 8, 'flare onto the snow between them, the bear leaves'),
    ('s29', 72.0, 75.5, 9, 'morning: bear back at a hole (Scene 1 framing), fox behind'),
    ('s30', 75.5, 79.0, 9, 'on the ridge: binoculars down, notebook, flare gun packed'),
    ('s31', 79.0, 82.0, 9, 'crane up: the whole world small'),
    ('s32', 82.0, 86.0, 10, 'sunrise, the 5 rules pop around Arjun, 1-3 a year'),
    ('s33', 86.0, 90.0, 10, 'points at you; the bear far behind looks too'),
]
SHOTS = [(n, a, b) for n, a, b, _, _ in SHOTS_FULL]
SCENES = {1: 0.0, 2: 6.5, 3: 14.0, 4: 24.0, 5: 32.0, 6: 40.0, 7: 48.0, 8: 58.0, 9: 72.0, 10: 82.0}

# rewinds (motion.rewind_time): (t_pause, hold, back_to, speed)
REWINDS = [(34.4, 0.4, 32.0, 3.0),          # cooking at the tent  -> pause 34.4-34.8, rewind 34.8-35.6
           (63.0, 0.3, 61.5, 3.0)]          # running from the bear -> pause 63.0-63.3, rewind 63.3-63.8

# key events (used by anim.py, make_cues.py for stickers and SFX)
E = dict(
    snap=5.3, seal_nose=5.0, pull_back=5.8,
    charge=14.4, seal_flop=15.2, skid=15.9,
    hair_cut=20.0, skin_dive=21.0,
    smell_hits=29.5, wake=30.0, stand=31.0,
    steam=33.0, cross1=34.2,
    glove_off=40.5, selfie=41.0, frost=42.4,
    build=50.0, trench=52.6, crawl_in=53.4,
    prints=59.2, run=61.5, cross2=62.8,
    stand_firm=64.0, friends_out=64.8, clap=65.3, bear_stops=66.2,
    flare_fire=68.0, flare_land=68.4, flinch=68.9, turn_away=69.0, high_five=70.5,
    rule1=39.3, rule2=47.4, rule3=57.0, rule4=70.8, rule5=77.5,
    number=85.0, point=86.0,
)

if __name__ == '__main__':
    for n, a, b, sc, w in SHOTS_FULL: print(f'{n:5s} {a:5.1f}-{b:5.1f}  ({b - a:3.1f}s) scene {sc:2d}  {w}')
    gaps = [(x[2], y[1]) for x, y in zip(SHOTS, SHOTS[1:]) if abs(x[2] - y[1]) > 1e-6]
    print('shots', len(SHOTS), 'end', SHOTS[-1][2], 'gaps', gaps or 'none')
