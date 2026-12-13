# QA round 5: 33 check stills + colour pass (C1-C7), strict

Rendered in the cloud at half size (540x960). Contact sheet: `contact.jpg`. A still FAILs if its face or story beat does not read at 270x480.
Model sheets (checked BEFORE the stills): `face_sheet.jpg`, `prop_sheet.jpg`, `size_lineup.jpg`, `bear_face.jpg`.

## Commit each file was rendered from
| Files | Commit |
|---|---|
| 0060..2550 (27 stills: s02 to s32, incl. s14a x2, s26 x2) | f393382 |
| 0000, 0015, 0030, 0042 (s01 x4), 2604, 2655 (s33 x2) | 91e3b84 (s01 camera to the side, s33 jaw -45) |
| face_sheet.jpg | f393382 (sheets.py 5ae4bd1) |
| bear_face.jpg | f393382 (t=88.0; its mouth predates the s33 jaw -45 in 91e3b84) |
| prop_sheet.jpg, size_lineup.jpg | 91e3b84 |
| contact.jpg, color_check | after the last still (91e3b84) |

Between f393382 and 91e3b84 only the s01 camera, the s33 jaw (t >= 87) and sheets.py changed, so the f393382 stills show the latest fixes.

## Sheets
- **face_sheet.jpg** (6 heads x front/3/4/side x 16 expressions): PASS with notes.
  - Bear, fox and seal: white oval, black pupil and catch-light; brows above the eyes. joy_closed now shows a dark closed-eye stroke (round 5's first pass had a grey or skin blob there; fixed in f393382).
  - Human side views show only the hood shell and the edge of the face disc. The face is a front disc on the hood, so this is how the model is built (reported, not changed).
- **bear_face.jpg** (front, 3/4, side at 88.0): PASS on placement. Each eye sits about 40% of the way from the nose to the ear base, just above the snout bridge, turned forward-out; brows directly above. The mouth is slightly open there (jaw -32); s33 now uses -45 and the 88.5 still shows it closed.
- **prop_sheet.jpg**: PASS for the tent, stove and pot, cooler, sled, flare gun, bag, notebook, binoculars and phone, all in the PAL colours on the snow colour.
  - Rule icons 3 and 4 read. Tiles 1, 2 and 5 are a sheet framing bug: the camera lands behind the card and sees Sam's bag.
  - All 5 icons read in the s32 still (85.0).
  - The flare gun reads as a block; the phone as a black slab.
- **size_lineup.jpg** (ortho, 100 px = 1 m): PASS. Bear shoulder ~1.1 m, humans ~1.6 m, fox small, seal long. The seal is cut at the right edge of panel B.

## Stills
| Still | What it shows | Result | Notes |
|---|---|---|---|
| 0.0 s01 | Bear flat on its belly, head up and level, 'focus' eyes on the hole. Face and hole in the lower 2/3; the top ~30% is a free dawn gradient | PASS | Upper fangs hang below the lip (in the mesh, see below) |
| 0.5 s01 | Same; ear twitch window | PASS | |
| 1.0 s01 | Small breath puff by the mouth; the falling snowflake above | PASS | The flake reads as a white dot |
| 1.4 s01 | Flake on the nose, push-in 35 to 40 mm | PASS | |
| 2.0 s02 | Camera ~1.2 m high from the side-front of the real snout: bear >= 30% of frame height, the hole, dawn | PASS | Pile on the back is small |
| 3.0 s02 | Same, sky visibly darker (stepped sun drop) | PASS | Pile growth hard to see at this size |
| 5.3 s04b | SNAP lunge, snow burst off the back | PASS | |
| 8.5 s06 | Top view: holes, dashed path, seal icon | PASS | |
| 13.2 s07 | Bear eats, seal, fox creeping | PASS | Fox and seal faces small |
| 15.9 s08 | Skid, panting | PASS | |
| 20.0 s10a | Hollow hair tube on a #7FE3F0 to #2E7CF6 sky | PASS | |
| 21.2 s10b | Fur / black skin / fat #FFC93C / muscle #E8504A | PASS | |
| 25.0 s12 | Night (#134A6B to #0B1240 + stars), curled bear, green/cyan/magenta aurora | PASS | |
| 29.8 s14a | Bear up, eyes, black nose, sniff lines into the nose | PASS (note) | Lower teeth and upper fangs still show: they are modelled into the mesh |
| 30.2 s14a | Same, ears forward | PASS (note) | as above |
| 33.4 s15 | Noodles at the tent door, night | PASS | |
| 37.6 s17b | Cooks far from the tent | PASS | |
| 41.0 s18 | Aurora selfie | PASS | |
| 43.5 s19 | Bare hand, frost | PASS | |
| 46.0 s20a | Parka vs bear layer cylinders on a saturated sky | PASS | |
| 52.6 s22 | Snow house, trench | PASS | |
| 55.5 s23 | Cut-away, blue arrows (cold #2E7CF6, warm #FF8A2A) | PASS | |
| 59.0 s24a | Crawls out, stretch, dawn 2 violet to peach | PASS | |
| 62.0 s26 | Close 3/4-front of Arjun running at the camera, panic face | PASS | |
| 63.0 s26 | Chase wide: the bear behind; tent edge in the foreground | PASS | Tent is a large foreground shape |
| 65.8 s27 | Group arms up, bear's back in front | PASS | |
| 68.4 s28 | Flare streak between them and the bear | PASS | |
| 70.6 s28 | Burst, bear leaving | PASS | |
| 74.0 s29 | Bear back at a hole, morning | FAIL (color_check 19%) | A cream bear filling the frame on cream snow is honest morning colour. Fix proposal: lower camera to get more #FFC34D sky in frame |
| 78.5 s30 | Binoculars, notebook, flare gun | PASS | |
| 85.0 s32 | 5 rule cards around Arjun | PASS | |
| 86.8 s33 | Arjun points at you | PASS | |
| 88.5 s33 | Bear stands, eyes open and curious, mouth closed | PASS | |

**32 PASS, 1 FAIL (s29: colour only).**

## color_check.py (all stills)
```
frame                        colour%  grey%  dark%  meanSat  result
0000_s01.png                   60.0    0.2    0.2    0.40   PASS
0015_s01.png                   60.8    0.2    0.2    0.41   PASS
0030_s01.png                   61.0    0.3    0.3    0.42   PASS
0042_s01.png                   61.2    0.3    0.3    0.42   PASS
0060_s02.png                   66.2    0.4    0.0    0.42   PASS
0090_s02.png                   90.4    0.1    0.0    0.55   PASS
0159_s04b.png                  78.3    0.1    0.1    0.49   PASS
0255_s06.png                   99.7    0.0    0.0    0.54   PASS
0396_s07.png                   96.5    0.2    0.0    0.54   PASS
0477_s08.png                   89.7    0.4    0.0    0.52   PASS
0600_s10a.png                  88.0    0.4    0.0    0.49   PASS
0636_s10b.png                  81.6    6.2    1.3    0.45   PASS
0750_s12.png                   81.5    0.2    0.0    0.55   PASS
0894_s14a.png                  73.5    0.6    0.5    0.51   PASS
0906_s14a.png                  71.6    0.6    0.6    0.51   PASS
1002_s15.png                   91.4    1.3    0.0    0.60   PASS
1128_s17b.png                  96.2    0.4    0.0    0.55   PASS
1230_s18.png                   82.2    0.4    0.1    0.62   PASS
1305_s19.png                   89.3    2.3    0.0    0.60   PASS
1380_s20a.png                  92.5    3.6    1.2    0.58   PASS
1578_s22.png                   99.3    0.1    0.0    0.50   PASS
1665_s23.png                   97.0    0.2    0.0    0.56   PASS
1770_s24a.png                  45.6    1.8    0.0    0.26   PASS
1860_s26.png                   44.8    1.6    0.0    0.27   PASS
1890_s26.png                   82.2    0.8    0.0    0.51   PASS
1974_s27.png                   49.7    1.7    0.0    0.24   PASS
2052_s28.png                   34.3    0.7    0.0    0.21   PASS
2118_s28.png                   33.3    0.7    0.0    0.21   PASS
2220_s29.png                   19.2    0.3    0.0    0.20   FAIL dull
2355_s30.png                   35.2    0.6    0.0    0.26   PASS
2550_s32.png                   33.4    3.1    0.0    0.27   PASS
2604_s33.png                   56.9    2.3    0.0    0.39   PASS
2655_s33.png                   55.3    0.6    0.1    0.42   PASS

32/33 PASS
```

## Known limits (reported, not changed)
- **Fangs:** the bear's upper canines are part of its single flat-coloured mesh. With the jaw shut they still show a little (s01, s14a). Hiding them needs a vertex mask on that mesh.
- **Fox inner ear (orange-pink), seal spots, bear warm rim at dawn:** not done this round (C4 partly).
- **Snow sparkle glints (C2):** not added.
