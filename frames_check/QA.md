# QA round 6: 60 fps / 1440x2560 switch + look fixes L1-L11 + props that read at a glance

Check stills rendered in the cloud at half size (720x1280), file names are 60 fps frame numbers. Contact sheet: `contact.jpg`.
Sheets: `face_sheet.jpg`, `bear_face.jpg`, `prop_sheet.jpg`, `size_lineup.jpg`. Coverage proof for the 60 fps chunks: `coverage_60fps.txt`.

## Commit each file was rendered from
| Files | Commit |
|---|---|
| 1200 s10a, 1272 s10b, 2610 s19, 2760 s20a, 3156 s22, 3330 s23, 3540 s24a, 3720 s26, 3780 s26, 3948 s27 | f2e15df |
| 0510 s06, 4440 s29 | 46ea5d0 (s06 map-blue ground, s29 head in left third) |
| 14 bear stills: 0000, 0030, 0060, 0084 s01; 0120, 0180 s02; 0318 s04b; 0792 s07; 0954 s08; 1500 s12; 1788, 1812 s14a; 5208, 5310 s33 | 46ea5d0 (muzzle cover pulled back) |
| 7 prop stills: 2004 s15, 2256 s17b, 2460 s18, 4104, 4236 s28, 4710 s30, 5100 s32 | ed11022 (props rebuilt) |
| face_sheet.jpg, bear_face.jpg | 46ea5d0 |
| prop_sheet.jpg, size_lineup.jpg | ed11022 (rule-icon tiles pasted from the 5100 s32 still, see below) |
| contact.jpg, color_check | after the last still (ed11022) |

Between 46ea5d0 and ed11022 only prop models and labels changed; the bear and environment are the same.

## Look fixes L1-L11
| # | Fix | Status |
|---|---|---|
| L1 | Bear lit cream #F4EEDC, light-blue #C9D6F0 only underneath, no blue face patches | Done (fill 0.6, edge 0.12). Face rows in face_sheet are cream |
| L2 | No teeth/fangs; closed mouth = one soft ink line; open = dark red + pink tongue | Done: 335 tooth verts stripped, cream muzzle cover hides the mesh teeth. Note: in 3/4 and side views the lip arc sits a little below the model's own mouth crease, so a second short line shows |
| L3 | Front 3/4 camera s01/s02, head 1.12x | Done |
| L4 | Lit snow white/cream by day, #DCE6F7 at night, blue only in shadow, >=2 ground tones | Done (snow edge 0.25) |
| L5 | Lighter, shorter shadows | Done (sun raised to 14-30 deg) |
| L6 | Jagged ice ridges instead of horizon boxes | Done (26 saw-tooth ridges with white caps) |
| L7 | s14a 3 pale wavy scent lines into the nose | Done |
| L8 | Aurora as wavy green curtains, pink fringe, rays, fading up | Done in the model; in s18 (2460) the curtain is close and fills the sky as a bright cyan band, the rays read as noise at this size. Report: may want it further back/thinner in s18 |
| L9 | Human face ~1.3x, bigger eyes | Done (face radius 0.13, eye scale 1.3) |
| L10 | s15 pot lid removed | Done, noodles visible |
| L11 | s29 head in left third with sunrise sky | Done |

## Props read at a glance (user request)
- **Cooler:** white lid, teal body, red **FOOD** label on both long sides. Reads in the sheet and on the s32 card. In s15 (2004) the camera sees the short end, so the label is not visible there; it reads as a box only.
- **Pot:** no lid, yellow noodles and a fork, steam. Reads.
- **Phone:** dark case, bright blue screen with 4 app icons, camera bump. Reads in the sheet; in s18 it is small in the raised hand and its back faces the camera (selfie), so it is a dark slab with a bump.
- **Flare gun:** orange pistol with black muzzle, red bore, black grip. In s28 it reads as an orange object raised over the head, with the yellow streak out of it. On the prop sheet the camera angle hides the grip, so it looks like an orange tube (sheet framing, not the model).
- **Duffel bag:** navy with orange zip, pocket and handles. Reads as a bag in s30.
- **Notebook:** yellow cover, steel spiral rings, pencil. Reads in s30 (Meera). On the sheet it is seen from the back.
- **Binoculars:** reads.
- **Rule icons (s32 cards):** all 5 read: layered clothes, pot from above, flare with flame and sparks, FOOD box, binoculars.
- **Prop sheet rule-icon tiles:** the sheet camera kept framing Sam's bag because the icons are parked at z=-50 at the sheet time (ICON lines in the log). The 5 tiles in prop_sheet.jpg are therefore crops of the 5100 s32 still (labelled "from 85.0 still"), not separate renders.

## color_check.py (all 33 stills)
```
frame                        colour%  grey%  dark%  meanSat  result
0000_s01.png                   64.1    0.6    0.2    0.38   PASS
```
The only FAIL is 5100 s32 (23.9%): five white cards and cream snow around Arjun. The icons themselves are saturated; the cards are white by design (round 5 asked for white cards). Fix proposal (not done): tint the card discs pale yellow/blue.

## Timing and memory at 1440x2560, 60 fps (full quality, measured)
- Diagram (s20a): ~33 s/frame
- Bear close-up (s14a): ~55-65 s/frame
- Wide (s28): ~96 s/frame
- Busiest wide (s13): ~125 s/frame
- Peak RAM 13.2 GB per process: only 1 process fits on this 15 GB machine.

## Known issues (reported, not changed)
- Bear 3/4 and side: second short mouth line (lip arc below the mesh's own crease).
- joy_closed on bear/fox: a greyish lid patch shows around the closed-eye stroke.
- Human side views show only the hood (the face is a front disc on the hood).
- s32 colour 23.9% (white cards).
- s18 aurora reads as a flat bright band at this distance.
- Section renders and the full render are on hold, as asked. No frames pushed to frames-test.
