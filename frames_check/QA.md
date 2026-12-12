# Phase-1 QA: 25 test stills (half size, 540x960)

`contact.jpg` shows all 25 stills, each labelled with its time, shot and screenplay line.

## Global checks

| check | result |
|---|---|
| Flat toon colours, no photo fur | **OK after fix.** The first render still had the bear's brown photo-fur texture because `arctic.flatten` only searched 3 parent levels, and Sketchfab meshes sit 5–6 deep. It now uses `children_recursive`, and every model is flat. |
| Ink outlines | OK on every model and set piece (Freestyle). |
| Cartoon eyes/brows ON the face | **OK after fix.** The bear's eyes were 7 cm *inside* the head, the humans' 2 cm inside, and the seal's 6 cm floating in front. `face_rig` now snaps eyes, brows, blush and mouth onto the head surface in rest pose, and animals get a `pitch` so the face follows the forehead. Measured afterwards: every eye centre is 3–6 mm under the skin in every pose checked (1.0, 5.3, 13.2, 36.6, 65.8 s). |
| Facing direction | Fixed: human and seal glbs face −Y, so `face_deg` is now 90. Bear and fox face +X (0). Everyone walks head-first in the stills (13.2, 52.6, 65.8, 78.5 s). |
| Feet on the ice | OK in every still where feet are visible. |
| Sharpness | Nothing blurry. Only the snow/breath puffs are soft, which is intended. |

## Per still

| t | shot | verdict | notes |
|---|---|---|---|
| 1.0 | s01 bear frozen at hole | OK-ish | Bear lies chin-down by the hole. It is mostly on the shadow side, so it reads **grey-brown, not white**. No eyes visible (head on the ice, lids shut?). |
| 5.3 | s04b SNAP | **PROBLEM** | The seal lies belly-up on the ice *beside* the bear's head instead of being pulled out of the hole into its jaws. The bear's head is hidden behind its own body. The seal's 'pale' fear sphere reads as a **blue glass bubble** over its head. |
| 8.5 | s06 top view, 5 holes | **PROBLEM** | Almost empty: only the cut-away slab and corridor outlines (they read like a table) plus one hole. The bear is small; the other 4 holes are out of frame. The seal path starts at 9.2 s, so it is correctly not there yet. |
| 13.2 | s07 eat + fox steals | OK-ish | Bear seen from behind at the hole. The seal lies whole on the ice and the fox creeps toward it; it reads. The fox is small and greyish. |
| 15.9 | s08 skid, panting | OK | Good bear pose, mouth open, eyes sit on the forehead (small; one is visible). The lead is visible on the right. |
| 20.0 | s10a hair in the sky, cut open | OK | The hollow tube reads, though as a grey beam that runs out of frame on the right. |
| 21.2 | s10b black skin + fat | OK | Clear layer cut and ruler. The hairs read dark grey, not 'clear'. |
| 25.0 | s12 night, sleeps under aurora | **PROBLEM** | Not a night shot: top-down onto bright white ice with no sky, so **no aurora in frame**. The bear is tiny. |
| 29.8 | s14a face, nose wrinkles | OK-ish | Dark night sky. The eyes and blush are on the face, but seen nearly in profile they **bulge sideways out of the silhouette**. Breath puffs cover the forehead. |
| 33.4 | s15 Arjun cooks at tent | **PROBLEM** | Humans: see "Humans" below. Steam, stove and tent read; the bear is far behind (good). |
| 37.6 | s17b cooks downwind | OK-ish | Aurora visible but blocky (flat slabs). Arjun is seen from behind. |
| 41.0 | s18 aurora selfie | **PROBLEM** | Arjun is **cut off at the bottom edge**; the frame is 90 % aurora. A breath puff covers his face. |
| 43.5 | s19 white fingers, frost | **BROKEN** | Camera inside/behind Arjun: a huge pale translucent sphere plus arm and back fill the frame. No hand or fingers are readable. This may also be the `hand_look` arm pose pointing the wrong way now that the model is turned 90°. |
| 46.0 | s20a parka vs bear layers | OK-ish | Both cut cylinders read. Each is **cut at the frame edges** (left and right). |
| 52.6 | s22 snow house, trench | OK | Igloo, trench and three people walking in; it reads. |
| 55.5 | s23 cut-away inside | OK-ish | People sit inside and the arrows are visible. The three overlap (Sam hides the others). Cold/warm air is not obvious. |
| 59.0 | s24a Arjun crawls out | **PROBLEM** | **Arjun is not visible**: only trench walls, and a pair of green feet at the igloo. |
| 62.0 | s26 he runs, it chases | **PROBLEM** | Far too wide: the bear and Arjun are tiny specks, Arjun is cut at the right edge, and the top half is empty sky. |
| 65.8 | s27 stand still, look big | OK | Over the bear's shoulder; people at the igloo. Good. |
| 68.4 | s28 flare | **PROBLEM** | Same over-wide framing: tiny bear, tiny people at the right edge, flare barely visible. |
| 70.6 | s28 bear leaves | **PROBLEM** | As 68.4. |
| 74.0 | s29 morning bear at hole | OK-ish | Bear reads, but in shade (grey). Its back half is cut by the right edge. Eyes not visible (closed?). |
| 78.5 | s30 on the ridge | OK-ish | Three people from behind. Binoculars and notebook are not readable at this size. |
| 85.0 | s32 sunrise, 5 rules | OK-ish | The face sits well on Arjun's head. A big grey disc covers his chest (a rule sticker placeholder?). |
| 88.5 | s33 points at you | OK-ish | Good face. He is not pointing (arm across chest). A big grey disc is in the foreground. |

## Humans (all human shots)

- **They read as naked red/green/blue muscle men.** The Quaternius mannequin has a single body material (`M_Main` + `M_Joints`), so `flatten` paints head, hands and body all in the parka colour. There is no parka, no skin on the face or hands, and the head is red.
- **The backpack box sits above the head.** It reads as a box hat, and together with the big beanie sphere it looks like a helmet or hood.
- Fixing this means building a parka (hood/jacket shell), separating skin by vertex group, or using a clothed character. That is a creative change, so I have not made it.

## Other notes

- **Bear colour:** the bear's flat colour is cream, but in most shots it is on the shadow side of the 2-tone toon ramp. The result is grey-brown (1.0, 5.3, 29.8, 74.0 s). Brighter shade or a lighter shade tint would keep it white.
- **Stride speeds:** the measured clip speeds are much lower than the old guesses: bear walk 0.85, run 3.0; fox run 1.0 m/s. `anim.py` keeps its original travel speeds (1.3 / 10 / 1.35 / 5.5 m/s), so the story timing is unchanged; the clips simply play faster. The bear's 40 km/h charge plays the Run clip ~3.3× fast, which may look frantic in motion.
- **Seal shuffle/swim speeds:** still guesses, since the seal has no foot bones.
