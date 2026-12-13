# QA round 2: 25 check stills vs SCREENPLAY.md (strict)

Rendered in the cloud, half size, `CHECK_TIMES=... bash render_cloud.sh check 0.5`. Contact sheet: `contact.jpg`. Pose sheet (Workbench, front + side): `poses.jpg`.
Rule: if the still does not show what the screenplay row asks for at that time, it is a FAIL.

| Still | Screenplay row: what the viewer must see / feel | What the still shows | Result |
|---|---|---|---|
| 1.0 s01 | Row 1: bear flat beside a small hole, chin near it, low beside its head; patient stillness | Low view, bear lying beside the hole, head toward it; reads as waiting | PASS |
| 5.3 s04b | Row 4: 5.3 SNAP, bear lunges head into the hole | Bear lunging forward and down toward the hole (camera close). Seal not out yet at this exact frame; probes at 5.4 / 5.8 / 6.2: seal comes up head-first, belly down, into the jaws, bear pulls it back, eyes open (`brave`) | PASS |
| 8.5 s06 | Row 6: top view, 5 holes pop, dashed seal path, bear sniffs, picks hole #3 | Straight-down view; at 8.5 only the first hole has popped (by the timing), bear tiny; frame mostly empty snow; no seal path yet | FAIL (too empty / too high at the start of the shot) |
| 13.2 s07 | Row 7: bear eats at the hole and walks away; fox creeps in to steal | Bear walking away from the hole, seal at the hole, fox sneaking in | PASS |
| 15.9 s08 | Row 8: bear skids to a stop, panting, steam | Cream bear braking, mouth open, low side view | PASS |
| 20.0 s10a | Row 10: one hair floats in the sky, cut open: a CLEAR hollow tube | Long tube cut along its length, but the inside is flat grey: it reads as a grey bar, not as a clear hollow hair | FAIL |
| 21.2 s10b | Row 10: black skin + thick yellow fat with a 10 cm ruler | Block: fur, thin black skin, yellow fat, red muscle, yellow ruler (the "10 cm" text is a post sticker) | PASS |
| 25.0 s12 | Row 12: sleeps curled under the aurora | Curled sleeping bear, aurora band above | PASS |
| 29.8 s14a | Row 14: face close-up; nose wrinkles, ears snap forward | Frontal face close-up, eyes now inside the head (fixed); but the head lies rolled on its side and no nose wrinkle or ear move reads | FAIL (the acting is not readable) |
| 33.4 s15 | Row 15: Arjun cooks noodles at the tent door; happy | Hooded Arjun (fur ring, face clear) crouching at the pot, steam, tent door behind | PASS |
| 37.6 s17b | Row 17: cooks FAR from the tent, downwind | Arjun at the stove, the glowing tent small far behind him | PASS |
| 41.0 s18 | Row 18: aurora selfie, glove off | Bare hand holding the phone up, aurora above; his arm covers part of the face | PASS |
| 43.5 s19 | Row 19: bare hand close-up, fingertips white, frost, body window with vessels; face behind | Bare hand in front of the face, glass body window with red vessels; white fingertips and frost do not read at this size | FAIL (white tips / frost not readable) |
| 46.0 s20a | Row 20: sky stage, parka layers vs bear layers, cut open | Two cut-open layered cylinders side by side (camera now inside the sky dome; it was outside it and saw only the dome) | PASS |
| 52.6 s22 | Row 22: dome closed, trench dug lower, they crawl in | Finished snow house, trench, the three at the entrance | PASS |
| 55.5 s23 | Row 23: cut-away; blue cold arrows sink into the trench, orange warm arrows stay up; thermometers | Cut-away: blue arrows going down in the trench, orange arrows up over the sleeping bench, thermometers; the people are cut by the left edge | PASS |
| 59.0 s24a | Row 24: crawls out, stretches | Arjun out of the trench, stretching (he had collapsed to 5 cm: the clip crossfade bug, fixed) | PASS |
| 62.0 s26 | Row 26: he runs, the bear gallops after him, both in frame | Low behind the galloping bear, Arjun running far ahead by the snow house | PASS |
| 65.8 s27 | Row 27: from low behind the bear, the group big and united, arms up | Bear's back in the foreground, three side by side with arms up in front of the snow house | PASS |
| 68.4 s28 | Row 28: wide high, flare onto the snow BETWEEN them and the bear | High view behind the group, the flare streak running out toward the small bear | PASS |
| 70.6 s28 | Row 28: the bear leaves, they breathe out, high-five | Same wide frame; Meera and Arjun high-fiving, bear small, walking off | PASS |
| 74.0 s29 | Row 29: the bear lies down at a hole, Scene 1 framing (callback) | Low framing beside the bear's head at the hole, like s01 | PASS |
| 78.5 s30 | Row 30: on the ridge, Arjun lowers binoculars and smiles, Meera writes, Sam packs the flare gun; the bear tiny below | High behind the three on the ridge, bear tiny at its hole. Faces, binoculars and notebook are not readable from behind (from the front the bear is behind the camera; lower cameras are blocked by the ridge blocks) | FAIL |
| 85.0 s32 | Row 32: sunrise, the 5 icons pop around him | The icons pop in an arch around his head and shoulders (they used to block his chest). One icon (layers) is a plain grey disc that doesn't read | PASS |
| 88.5 s33 | Row 33: points at the viewer, brow up; the bear far behind lifts its head and looks | Arjun points at the lens (index finger straight), the bear visible beside him far away, but it is still lying flat (its head does not lift) | FAIL (the bear doesn't look up) |

**19 PASS, 6 FAIL.**

## Fixed this round
- `dress_human`: hood plus fur ring. The scalp above the brows and the back of the head are hood cloth (no bald crown). The ring is centred on brows → mouth. Puff only on the parka (0.028); puff on the head pushed the face under the hood.
- Seal SNAP (s04b): the seal comes up head-first, belly down, into the bear's jaws (rotation composed as Rz(heading)·Ry(−pitch)·Rz(face_deg)), and the seal head is placed at the jaw bone.
- **Clip crossfade bug** (`arctic.pose_clips`): bones were keyed by Python `id()`, which differs per clip, so blends never summed and the last clip won at its own weight. Every crossfade shrank a character (Arjun at 59.0 s was 5 cm tall). They are now keyed by `as_pointer()`.
- Arm poses: re-solved from hand targets (`rig_map.json` human poses, `poses.jpg`). `point` straightens the index finger. The right mitten turns to bare skin while the glove is off (40.5–46.9 s).
- s14a: the eyes were ON the surface but seen 60° off the face, so they stuck out. The camera now looks at the face frame, not the body heading.
- s06 box outlines: Freestyle lines on the ice slab, lid and water box are off.
- s20a: the camera was outside the r=9 sky dome.
- Staging: s17b, s23, s26, s27, s28, s30, s32 (icon arch), s33 (the rules ring is hidden, the camera moved to his side). Meera has a notebook prop.

## Cannot be fixed with cameras, poses or props (needs a creative or animation decision)
- **s14a nose wrinkle / ears forward**: the bear model has no face or ear shape keys and no ear bones in rig_map; the sleep clip leaves the head lying on its side. It needs a head-lift key in `bear_state` (an animation change, not a camera change).
- **s33 bear looks up**: `bear_state` keeps the bear lying at HOLE2 to the end. "Lifts its head at 87.0" needs a new head key (animation).
- **s30 faces and the bear in one frame**: the bear is on the opposite side from the faces; a front view loses the bear, a back view loses the faces. Choose one, or move WATCH.
- **s10a clear hollow hair**: the inside of the cut tube needs a light or translucent material (a look change on the sky-stage prop).
- **s19 white fingertips / frost**: the mannequin hand is one mesh region; white tips need a vertex group or texture on the fingers, and frost is too small at 35–50 mm.
- **s06**: 8.5 s is before most holes pop; a lower start for the crane, or a later check time, would read better.
- **Mittens**: the point still reads as a fat mitten finger (the mannequin hand is painted, not modelled as a glove).
- **Pose limits**: hands land 6–17 cm off targets for point, aim and phone (the arms can't reach further).
