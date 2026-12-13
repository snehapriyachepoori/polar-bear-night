# QA round 3: 27 check stills (25 + 30.2 and 86.8) vs SCREENPLAY.md, strict

Rendered in the cloud at half size: `CHECK_TIMES=... bash render_cloud.sh check 0.5`. Contact sheet: `contact.jpg`.
Rule: if the face or the story beat does not read at phone size (270×480), it is a FAIL. Each still was checked for eyes visible, character consistency, colour match, size and story match.

| Still | Screenplay row | What the still shows | Result |
|---|---|---|---|
| 1.0 s01 | Row 1: the bear lies flat by a small hole, chin near it, waiting | Low view in front of and beside the snout. The bear is white, and the snout and brow read. The eye is a small dark dot at the top of the head (the head is rolled on its side), and the hole is half cut off at the right | FAIL (the eye is not readable at phone size) |
| 5.3 s04b | Row 4: SNAP, the head goes INTO the hole, snow bursts | Bear seen from behind, head and shoulders down in the dark hole, snow cloud over its back. The eyes are in the hole, as the beat requires | PASS |
| 8.5 s06 | Row 6: top view, 3+ holes, dashed seal path, the bear sniffs | 5 holes and the dashed path read. The holes are tiny black dots (no icy rim at this height), and **the bear is not in the frame** (only the seal icon is) | FAIL (no bear) |
| 13.2 s07 | Row 7: the bear eats at the hole, the fox creeps in | Bear at the hole, seal, fox sneaking in, all readable | PASS |
| 15.9 s08 | Row 8: skid stop, panting | Cream-white bear braking, mouth open, eye visible | PASS |
| 20.0 s10a | Row 10: one hair, a clear hollow tube cut open | Pale translucent tube, white hollow inside, blue end ring with outline | PASS |
| 21.2 s10b | Row 10: black skin and 10 cm of fat | Fur, black skin, yellow fat, red muscle, ruler | PASS |
| 25.0 s12 | Row 12: sleeps curled under the aurora | Curled white bear, aurora band. Asleep, so closed eyes are correct | PASS |
| 29.8 s14a | Row 14: the head lifts and turns to us, the nose wrinkles, the ears go forward | One open eye shows, but the head is seen from above and upside down. The snout points down-right and no nose wrinkle reads | FAIL |
| 30.2 s14a (added) | Row 14, as above | The eye is open and visible, but the head still lies rolled on the ice, not upright. No wrinkle or ear move reads | FAIL |
| 33.4 s15 | Row 15: Arjun cooks noodles at the tent door | Parka shell (no muscle lines), big face in the fur ring, the pot with steam | PASS |
| 37.6 s17b | Row 17: cooks far from the tent | Arjun at the stove, the tent small and far behind | PASS |
| 41.0 s18 | Row 18: aurora selfie, glove off | Phone raised high and to the side, his face clear, aurora above | PASS |
| 43.5 s19 | Row 19: bare hand, white fingertips, frost, body window with vessels, face | Bare hand with white tips and frost specks, a small body window on the wrist with thin vessels, the face behind is clear. The tips are small but read | PASS |
| 46.0 s20a | Row 20: parka layers vs bear layers, cut open | Both cylinders fully in frame with room for labels. A stray white blob at the left and bottom edge | PASS |
| 52.6 s22 | Row 22: snow house built, trench, they crawl in | Snow house, trench, the three at the entrance | PASS |
| 55.5 s23 | Row 23: cut-away, cold arrows sink, warm stay up | The whole cut-away is in frame (small): blue arrows down in the trench, people on the bench | PASS |
| 59.0 s24a | Row 24: crawls out, stretches, sees footprints | His pose reads as falling, not stretching, and **the yellow neck scarf sits over his mouth** (the G2 blob is back when the head tips forward) | FAIL |
| 62.0 s26 | Row 26: he runs, the bear gallops after him, both in frame | Arjun big in front, the white bear galloping behind | PASS |
| 65.8 s27 | Row 27: low behind the bear, the group big, arms up | Bear's back in front, three with arms up at the snow house | PASS |
| 68.4 s28 | Row 28: flare onto the snow between them and the bear | Bright orange-yellow streak with a glow running out toward the bear | PASS |
| 70.6 s28 | Row 28: the bear leaves, high-five | Glow and burst on the snow, the bear small walking off, the group together. The high five is small | PASS |
| 74.0 s29 | Row 29: the bear back at a hole (callback) | White bear, side eye clearly visible, the hole | PASS |
| 78.5 s30 | Row 30: front 3/4, binoculars lowered with a smile, notebook, flare gun | Front faces of Arjun and Meera read, but **no binoculars, notebook or flare gun reads**. Sam is a crouching green shape cut by the left edge | FAIL |
| 85.0 s32 | Row 32: sunrise, 5 icons pop around him | Food box, house, flare, binoculars and layers are each on a round card with ink, all readable. The cards render pale lilac, not pure white | PASS |
| 86.8 s33 (added) | Row 33: points at the viewer, eyebrow up | Arjun points at the lens, face and brow clear, parka with quilt seams and hem | PASS |
| 88.5 s33 | Row 33: rack to the far bear, which lifts its head and looks at us | The camera racks onto the bear (35 m away, now big enough), and the bear's face is turned toward us, but **the head stays on the ice**. Lifting it with a head or neck aim tipped the face into the snow | FAIL |

**20 PASS, 7 FAIL.**

## Global fixes
- G1 parka: a separate rounded shell (smoothed, displaced 0.07 m, no muscle definition), 2–3 darker quilt seams, a hem skirt to mid-thigh (now sized from the hips only, not the hanging hands, so it is no longer a barrel). No Freestyle under the parka, only a thin hull outline.
- G2 face: bigger face (r 0.105) in the fur ring, one skin tone. The scarf only covers the mouth from 47.2–48.0 s and then sits as a neck ring. **Still failing in s24a**, where the head tips forward over it.
- G3 bear: white with a cool blue-white shade in every shot (s08's warm cream comes from the low sun, not the material).
- G4 bear eyes: side eyes ray-snapped onto the head surface (bear 52°, fox 48°, seal 55°). Camera and head aims now use the real snout direction (measured from the mesh, `anim.SNOUT_LOCAL`). The face frame sits about 50° off the snout inside the head bone, which is why earlier cameras saw the back of the head.
- G5 holes: dark blue-black water disc, flush, with a thin icy rim.
- G6: the stray sled bars are hidden in s32 and s33.

## Still open (not fixed this round)
- **s14a / s33 head lift**: the bear model's lying clips keep the head on the ice. A head-bone aim turns the face to us (eye visible) but cannot lift it, and a neck aim twisted the face into the snow. It needs a sitting-up or head-raise clip, or a keyed neck chain (an animation change).
- **s14a nose wrinkle**: the wrinkle strokes are built and keyed (29.55–30.6 s) but are not visible from this angle.
- **s01 eye**: the lying clip rolls the head, so the near eye sits on the top contour. It needs the head un-rolled (same fix as above) or a much closer lens.
- **s06**: the crane must come lower, or the bear must enter the hole field earlier, to have the bear in frame at 8.5 s.
- **s30 props**: the binoculars, notebook and flare gun exist but are too small or hidden by the hands from the front camera.
- **s24a**: the scarf must hide when the head pitches forward, and the stretch pose reads as a fall.
