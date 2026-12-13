# SCREENPLAY: "Could You Survive One Night Next to a Polar Bear?"

90 s · vertical 9:16 · 3D build-it-right look (toon + ink outline, Leox-style cuts) · polar bears only
Chosen: **O3 mystery first + S1 calm narrator to "you" + H1 hook + H4 human entrance + T3 title**
Written with `build-it-right-shorts/references/screenplay-guide.md` + creative-screenplay-bible Gates 5–7.
**This is the screenplay only. The voiceover is written after you approve it** (one line per scene says what the voice will explain).

---

## GATE 5: world, characters and style (my default from "go with your pick"; tell me if you want a change)

**ONE central visual idea:** *the bear's patience vs the human's hurry.* The bear always moves slowly and waits; the human always rushes. Every mistake the human makes is a "hurry" mistake (cooking carelessly, taking a glove off, running). Every fix is "do it like the bear": slow, patient, warm, ready.

**World:** Arctic sea ice in late winter. Flat white ice with blue cracks, pressure ridges, snow drifts, open dark-blue water leads, and a pale pink-orange low sun. It turns into a deep blue night with green northern lights. There are always moving things in the background: blowing snow ribbons, drifting ice, a raven, an arctic fox. Colours: snow (0.94, 0.97, 1.0), ice blue (0.74, 0.88, 0.98), sea (0.20, 0.50, 0.78), the bear a warm cream (0.96, 0.92, 0.80) so it stands out against the white snow, and the human's parka red (0.88, 0.22, 0.20).

**Characters**
| Who | Look | Personality | How they show feelings |
|---|---|---|---|
| **The Bear** (an adult male) | A **real rigged polar bear model** with walk, run, idle, sit, lie-down, eat and swim clips. Warm cream fur (`N.fur`), black nose, small round ears | Calm, patient, curious, always hungry | **Ears** (forward = interested, flat = annoyed), **head** (low and swinging = sniffing, high = alert), **nose wrinkling**, eyes narrowing, breath clouds, a slow blink when relaxed |
| **The Seal** (a ringed seal) | A small grey rigged seal with darker rings on its back | Nervous, quick | Whiskers twitch, big black eyes darting |
| **The Arctic Fox** | A small white rigged fox | Sneaky, cheeky | Ears up, tail curled, follows the bear to steal scraps |
| **Arjun** (the human) | A cartoon person, round head, **big eyes and brows**, red parka, yellow backpack, a beanie | Excited, in a hurry, learns fast | Full cartoon face: eyes, brows, mouth, blush/pale. Changes every beat |
| **Two friends** (Meera, Sam) | The same cartoon style, blue and green parkas | They sleep in the tent and wake up for the group scene | Sleepy eyes, then wide awake |

**Style:** the build-it-right comic-ink 3D look, captions in the centre with the spoken word yellow (`"captions": "center"`), hard cuts (`"xf": 0`), and **5 paw icons at the top = 5 survival rules**, each filling green when the rule is learned.

---

## Speed curve (camera, cuts and characters)
```
0-6 s   very SLOW (the frozen wait)  → 6 s SNAP: fastest moment
6-24 s  calm explaining, medium cuts (the bear's life + body)
24-40 s slow night → the smell travels → tension builds
40-58 s quick "you" scenes: mistake → ✗ rewind → fix, fast cuts
58-72 s the encounter: fastest cuts, then a long hold on the flare
72-90 s calm, long holds, warm ending
```

---

## SCENE 1 — HOOK: the frozen hunter (0.0–6.5 s)
**Where / when:** flat sea ice, late afternoon, low pink sun, light snow falling.
**Viewer outcome:** 🤔 curiosity ("why is it doing NOTHING?") → 😱 shock at the SNAP.
**One frame = the whole system:** the bear on top + the ice shown cut away under it + the seal swimming below toward the hole. In one picture the viewer sees why the bear waits.
**What the voice will explain:** "The biggest hunter on land can lie still like this for hours."

| # | Time | ACTION BEATS | FACE / attitude | Shot | Angle / height | Lens | Move | Trick | Tools | Graphics | SFX |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 0.0–1.6 | 0.0 the bear lies flat beside a small round hole in the ice, chin almost touching it · 0.6 one ear twitches · 1.0 its breath puffs a small cloud · 1.3 a snowflake lands on its nose and it doesn't move | Eyes fixed on the hole, ears half forward, totally still: patient | Medium, low beside the bear's head | 0.4 m (snow level) | 35 | very slow push-in | — | `N.load_animal` bear, lie-down pose; `S.bone_add` ear | 5 paw icons (empty) | wind, a soft breath |
| 2 | 1.6–3.4 | Time jumps: the sun drops lower in 3 steps · snow piles up on the bear's back in 3 steps · the bear never moves except its breath | Same stillness, eyes half closed but still watching | Wide, the bear small on a huge white plain | 2 m | 28 | locked, then each jump is a small cut | **time passing** (sun + snow pile) | `scale_in` snow on the back; sky colour keys | `tag` "1 h" → "2 h" → "3 h" (big, centre, 0.5 s each) | wind gets louder at each jump |
| 3 | 3.4–4.6 | **Cut-away view**: the ice slices open under the bear (side view). Below it in the dark blue water, a seal swims up toward the hole. Above, the bear's nose twitches | Bear: nostrils flare. Seal: whiskers twitch, big eyes | Side cross-section (half above the ice, half below) | at ice level | 35 | slow rise up with the seal | **cross-section** + **one frame = whole system** | ice block with a cut face; `N.load_animal` seal | `label` "breathing hole" | muffled underwater bubbles |
| 4 | 4.6–6.5 | 4.6 the water in the hole ripples · 5.0 the seal's nose pokes out, breathing · **5.3 SNAP**: the bear lunges, head into the hole, the snow on its back explodes off · 5.8 the bear pulls back holding the seal (no blood, cut on the pull-back) | Bear: ears flat forward, mouth open, eyes wide: an explosion of energy. Seal: eyes wide (a quick cut) | Close-up of the hole → whip to medium | 0.5 m | 50 → 35 | fast push-in, then a camera shake on the snap | **burst of snow** | bear lunge clip (or keyed head bones); snow particles | — | silence 0.3 s, then SNAP + splash + snow whoosh |

**Mute test:** "A giant bear waits for hours at a hole because a seal must come up to breathe, then grabs it."

---

## SCENE 2 — Why it waits: the seal's secret (6.5–14 s)
**Where / when:** the same ice, sunset.
**Viewer outcome:** 😮 aha ("the seal HAS to come up, so the bear just waits").
**One frame = the whole system:** a top view of the ice with **many breathing holes** glowing blue, dashed lines under the ice showing the seal's path between them, the bear's smell lines reaching down to one hole, and the bear choosing that hole.
**What the voice will explain:** seals breathe air, so they keep several holes open in the ice; the bear smells which one is in use and waits there instead of chasing.

| # | Time | ACTION BEATS | FACE / attitude | Shot | Angle | Lens | Move | Trick | Tools | Graphics | SFX |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 6.5–8.2 | **The breathing hole floats in the sky**: a round ice disc with its hole, turning slowly, frost crystals sparkling, then it drops back into place | — | Sky stage | — | 50 | slow orbit | **floating sky stage** | `S.sky_stage`, `S.float_pose` | `label` "seal's breathing hole" | soft whoosh, a crystal tinkle |
| 6 | 8.2–11.0 | Top view: 5 holes appear one by one (pop) · dashed blue lines link them under the ice · a small seal icon moves along the lines · 10.0 the bear's head swings left, right, sniffing · 10.6 it walks to hole #3 and lies down | Bear: head low, nose working, ears forward: thinking | Top view (straight down) | 12 m up | 28 | slow crane down | **one frame = whole system** + motion graphics | `M.pop` holes; flow-line dashes under the ice; bear walk clip | `arrow` smell lines (orange) from the hole to the bear's nose | pop, pop, pop; sniff |
| 7 | 11.0–14.0 | The bear eats the seal at the edge of the ice · 12.0 an **arctic fox** creeps closer behind it, ears up · 12.8 the bear walks away full · 13.3 the fox darts in and steals the scraps, tail high | Bear: slow content blink. Fox: cheeky, quick head turns | Medium two-shot (bear front, fox behind) | 0.8 m | 35 | slow arc | life in the background | bear eat + walk; fox sneak + trot clips | — | crunch, fox's paws pattering |

**Mute test:** "Seals keep several breathing holes; the bear sniffs out the right one and waits. A fox follows for leftovers."

---

## SCENE 3 — The slow giant: built like a heater (14–24 s)
**Where / when:** the ice, dusk, wind rising.
**Viewer outcome:** 🤯 myth-break ("it's fast, but it CAN'T run long") → 😮 aha (its body is a heater).
**One frame = the whole system:** the running bear in **X-ray**, its body glowing from yellow to red as it heats up; a cut-open patch on its side showing the hollow hairs, black skin and the 10 cm fat layer, with arrows of heat trapped inside.
**What the voice will explain:** it can sprint about 40 km/h but only for short bursts, because it overheats; its fur, black skin and 10 cm of fat hold the heat in. So it walks slowly and rests a lot.

| # | Time | ACTION BEATS | FACE / attitude | Shot | Angle | Lens | Move | Trick | Tools | Graphics | SFX |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 8 | 14.0–16.4 | 14.0 the bear spots a seal on the ice far away · 14.4 it charges, snow flying from its paws · 15.2 the seal flops into the water and is gone · 15.6 the bear skids to a stop, panting hard, steam pouring off its back | Bear: ears flat, eyes locked → then mouth open panting, ears drooping: "too hot" | Low tracking beside the running bear | 0.6 m | 28 | **follow cam** at full speed | speed lines | bear gallop clip; `S.cam_follow`; seal slide-in | `tag` "40 km/h" | heavy paw thuds, splash, panting |
| 9 | 16.4–19.4 | The bear turns to **X-ray**: its body glows yellow → orange → red from the inside; heat arrows hit the edge of its body and bounce back in | Bear (as a glowing silhouette): head low, panting | Side medium | 1.0 m | 35 | slow push-in | **X-ray** + colour meter | X-ray coat (Fresnel glass) with glowing emission rising | heat meter `bar` going red, `danger` "overheating" | rising hum |
| 10 | 19.4–22.4 | **One hair floats in the sky**, huge, then it **cuts open**: it's a clear hollow tube. Camera dives down the hair onto the skin: **black skin**, then under it a thick **yellow fat layer** with a "10 cm" ruler | — | Sky stage → macro → cut-open | — | 50 → 24 | orbit → dive | **sky stage + cut-open + macro dive** | `S.sky_stage`, `S.cut_open`, `N.setup_micro`, `N.skin_section` | `label` "hollow hair" · "black skin" · `tag` "10 cm fat" | glassy ting, then a soft thump on each layer |
| 11 | 22.4–24.0 | Back outside: the bear lies down on the ice, stretches out flat, belly on the cold ice to cool off, then rolls onto its side and yawns | Slow blink, a big yawn, ears relaxed: "rest time" | Medium, low front | 0.5 m | 35 | slow drift | — | lie + yawn (`S.bone_add` jaw) | — | a deep sigh, a yawn |

**Mute test:** "It sprints but overheats fast, because its hollow fur, black skin and thick fat keep heat in, so it rests."

---

## SCENE 4 — Night: the smell travels (24–32 s)
**Where / when:** blue night, northern lights, a blizzard calming down.
**Viewer outcome:** 😨 a chill ("it can smell us from far away").
**One frame = the whole system:** a high wide shot: on the left the sleeping bear; on the right, far away, a small orange tent glowing; between them **orange smell clouds** floating on a **wind arrow**, reaching the bear's nose.
**What the voice will explain:** a polar bear's nose is one of the strongest of any land animal; on the wind it can smell food from far away.

| # | Time | ACTION BEATS | FACE / attitude | Shot | Angle | Lens | Move | Trick | Tools | Graphics | SFX |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 12 | 24.0–26.5 | The bear sleeps curled in a snow hollow, nose tucked under its paw · snow drifts over its back · the northern lights ripple green above | Eyes closed, ears flat and relaxed, slow breathing | Wide → medium | 1.5 m | 28 | slow crane down from the sky | **time change** (day → night) | `S.world_swap` (day grade → night grade); sleep pose; aurora planes | — | wind, a soft snore |
| 13 | 26.5–29.5 | Far away a small tent glows orange · **orange smell clouds** rise from it and ride a white wind arrow across the ice | — | Very high wide (both in frame) | 15 m | 24 | slow pan along the wind | **one frame = whole system** | smell cloud spheres along a curve (`N.flow`) | `arrow` (white wind), `tag` "far away" | wind whistle |
| 14 | 29.5–32.0 | 29.5 the smell cloud reaches the bear · 30.0 its nose wrinkles · 30.4 its head lifts, sniffing left and right · 31.0 it stands up and starts walking toward the glow | Nose wrinkle → ears snap forward → eyes open: alert, curious | Close-up of the face → medium | 0.8 m | 50 → 35 | push-in, then follow cam as it walks | — | sniff (`S.bone_add` head), walk clip | `pain_ring`-style pulse (yellow) on the nose | sniff, sniff; a low rumble in the music |

**Mute test:** "At night the bear smells something from a faraway tent and starts walking toward it."

---

## SCENE 5 — YOU arrive: the dinner mistake (32–40 s)
**Where / when:** the camp at night, one tent, a small stove, three sleds.
**Viewer outcome:** 😂 "that's me" (hungry camper) → 😨 dread → 😌 relief with the fix.
**One frame = the whole system:** Arjun cooking + the steam + the wind arrow + the tiny distant silhouette of the bear walking toward it, all in one frame.
**What the voice will explain:** you cook and keep food right next to the tent, so the smell leads the bear to you. Cook away from the tent, downwind, and store food sealed far from where you sleep.

| # | Time | ACTION BEATS | FACE / attitude | Shot | Angle | Lens | Move | Trick | Tools | Graphics | SFX |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | 32.0–34.4 | 32.0 Arjun rubs his hands, opens a noodle pack · 32.5 pours it into the pot on the stove beside the tent door · 33.0 steam rises · 33.5 he sniffs it, eyes closed, happy · 34.0 behind him, the bear's silhouette appears on the horizon | Arjun: eyes curved up, big D smile, blush: "dinner time!" (Bear: tiny, walking) | Medium, Arjun front, the horizon behind him | 1.2 m | 35 | slow push-in | **one frame = whole system** | Arjun rig (cook, sniff clips); steam particles | paw icons still empty | stove hiss, slurp |
| 16 | 34.4–36.2 | Red ✗ · freeze · **rewind** at 3x (the steam sucks back into the pot) | Arjun frozen mid-slurp, eyes wide | same | — | — | holds | **rewind** | `M.rewind_time` | `cross`, `pause`, `rewind` | record scratch, rewind whirr |
| 17 | 36.2–40.0 | 36.2 Arjun carries the stove **far from the tent, downwind** · 37.2 cooks there · 38.0 seals the leftovers in a hard box and carries it far away · 38.8 back at the tent, he gives a thumbs up · 39.3 paw icon 1 fills | Arjun: focused brows, then a proud small smile | Medium → wide (tent, kitchen, food box in a line) | 1.5 m | 35 → 28 | pull out | **builds itself** (the "kitchen" marker and food box pop in) | `M.pop` box, `M.drop` stove | `check`, `label` "cook downwind, food far away", icon 1 | thud, click, ding |

**Mute test:** "Cooking next to the tent leads the bear in; he moves the kitchen and food far away."

---

## SCENE 6 — The cold bites (40–48 s)
**Where / when:** the camp, the same night, −40 °C.
**Viewer outcome:** 😂 laugh (the selfie) → 😱 shock (white fingers in minutes) → 🛠 "dress like the bear".
**One frame = the whole system:** Arjun's bare hand + a **body window** into his fingers showing blood vessels squeezing shut (red → white) + a **frost timer** + the wind arrow.
**What the voice will explain:** at −40 °C uncovered skin can freeze in about 10 minutes, under 5 in wind; so you dress in layers like the bear: a windproof outer shell (like its fur), warm middle layers (like its fat), and never bare skin.

| # | Time | ACTION BEATS | FACE / attitude | Shot | Angle | Lens | Move | Trick | Tools | Graphics | SFX |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 18 | 40.0–42.2 | 40.0 Arjun sees the northern lights, gasps · 40.5 pulls his glove off with his teeth · 41.0 holds up his phone for a selfie, grinning · 41.6 the wind gusts | Mouth "o" in wonder → selfie grin | Medium (him + the aurora) | 1.4 m | 35 | slow tilt up to the sky and back | — | Arjun clips; aurora planes | — | wind gust, shutter click |
| 19 | 42.2–45.0 | Close-up of his bare hand: the fingertips go **white**, frost crystals grow on the skin · **body window** into a finger: red blood vessels squeeze thinner · a timer ticks | Arjun: grin fades → pale face, tiny pupils, mouth wobbly | Close-up of the hand + face in the background | 1.2 m | 50 | push-in | **body window** + timer | `N.body_window` on the hand, `N.tube_organ` vessels shrinking | `tag` "-40 °C" · `tag` "~10 min / <5 in wind" · `pain_ring` on the fingertips | crackle of frost, heartbeat |
| 20 | 45.0–48.0 | Arjun's parka **cuts open** next to a bear cut-open (side by side): outer shell = fur, fleece layers = fat, base layer = skin · the glove flies back onto his hand · face mask pulls up · paw icon 2 fills | Arjun: relieved breath out, thumbs up through the mitten | Two-shot (Arjun + a bear "sky stage" cutaway beside him) | 1.2 m | 35 | slow arc | **cut-open + comparison** | `S.cut_open` parka + bear layers | `vs`-style labels "fur = shell", "fat = fleece", `check`, icon 2 | zip, Velcro rip, ding |

**Mute test:** "Taking a glove off at −40 freezes fingers in minutes; dress in layers like the bear's fur and fat."

---

## SCENE 7 — A house of snow (48–58 s)
**Where / when:** the camp, deep night, wind rising again.
**Viewer outcome:** 🤩 pride/awe (the snow house builds itself) → 😮 aha (cold air sinks).
**One frame = the whole system:** a cut-away snow house: cold blue air (arrows) sinking into the low entrance tunnel; warm orange air (arrows) rising to the sleeping platform; three friends warm inside; the blizzard outside; a thermometer outside vs inside.
**What the voice will explain:** a tent shakes and leaks heat; snow is a great insulator. Dig the entrance lower than the sleeping floor: cold air sinks into the tunnel and the warm air stays up with you (the cold trap).

| # | Time | ACTION BEATS | FACE / attitude | Shot | Angle | Lens | Move | Trick | Tools | Graphics | SFX |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 21 | 48.0–50.0 | The wind hammers the tent · the fabric flaps · Meera and Sam inside shiver, teeth chattering | Friends: blue faces, chattering teeth, eyes squeezed | Medium, the tent shaking | 1.0 m | 35 | handheld shake | — | cloth-like keyed wobble on the tent | `danger` "the tent loses heat" | flapping fabric, chattering |
| 22 | 50.0–54.5 | The snow house **builds itself**: 50.0 the floor is dug · 50.5 blocks spiral up one by one (0.12 s apart) · 52.0 the dome closes · 52.6 the **entrance trench digs itself lower** than the floor · 53.4 the three crawl in, Arjun last | Arjun: concentrating tongue-out → proud grin; friends: impressed "o" mouths | Wide → low hero angle | 0.6 m | 28 | crane up as it builds, then down | **builds itself** + lime ghost of the dome first | `ghost()` dome → `M.fly_in` blocks, `M.grow` trench | `sparkle`, `label` "snow house" | crunch per block, a final thump |
| 23 | 54.5–58.0 | **Cut-away**: blue cold-air arrows sink down into the tunnel and stay there · orange warm-air arrows rise to the sleeping platform · the friends stop shivering, smile, pass a flask · a thermometer outside (deep blue, −40) vs inside (much warmer) · paw icon 3 fills | Friends: warm blush, eyes closed smiling | Side cross-section | 1.0 m | 35 | slow push-in | **cross-section + one frame = whole system** | `S.cut_open` dome; `N.flow` air arrows; `N.thermometer` × 2 | `label` "cold trap", `check`, icon 3 | the wind becomes muffled, a soft laugh |

**Mute test:** "A snow house with a low entrance traps the cold air below and keeps them warm above."

---

## SCENE 8 — The encounter (58–72 s)
**Where / when:** outside the snow house, the end of the night, a blue glow, still air.
**Viewer outcome:** 😨 fear → 😱 shock (the speed) → 😮‍💨 relief (the flare works).
**One frame = the whole system:** the bear, Arjun and the friends in one wide shot; the flare's arc landing in the snow **between** them; the bear turning away.
**What the voice will explain:** never run, because it is faster than you; stay together and look big, shout and clap; fire a flare onto the snow between you and the bear. Don't play dead. A rifle is only the very last resort, and people in Svalbard must carry one.

| # | Time | ACTION BEATS | FACE / attitude | Shot | Angle | Lens | Move | Trick | Tools | Graphics | SFX |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 24 | 58.0–60.0 | 58.0 Arjun crawls out to pee, yawning · 58.6 stretches · 59.2 freezes: footprints, huge ones, in the snow · 59.6 he slowly looks up | Yawn → stretch → eyes wide, tiny pupils, mouth open: "uh-oh" | Medium → close-up on his face | 1.0 m | 35 → 50 | push-in | — | Arjun clips; paw-print decals | — | crunching snow, silence |
| 25 | 60.0–61.5 | The bear stands 30 m away, head swinging, sniffing, walking slowly closer, curious | Bear: ears forward, nose working, head low: curious, not angry | Over Arjun's shoulder, the bear big in the frame | 1.0 m | 50 | locked, then slow push | — | bear walk + sniff | `tag` "30 m" | the bear's breath, a heartbeat |
| 26 | 61.5–64.0 | 61.5 Arjun spins and RUNS · 62.0 the bear breaks into a gallop · 62.8 the gap closes fast · ✗ freeze · **rewind** | Arjun: panic face, arms flailing. Bear: ears flat, charging | Low tracking side view (both in frame) | 0.6 m | 28 | **follow cam** fast | **rewind** | gallop clip; `M.rewind_time` | `tag` "bear 40 km/h vs you ~20" · `cross`, `pause`, `rewind` | thuds, whoosh, record scratch |
| 27 | 64.0–67.5 | 64.0 Arjun stands still, plants his feet · 64.4 shouts back toward the snow house · 64.8 Meera and Sam scramble out · 65.3 the three stand shoulder to shoulder, arms up, clapping and shouting · 66.2 the bear stops, head up | Arjun: brave V-brows, mouth wide shouting. Friends: scared but shouting. Bear: ears back, unsure | Wide, low behind the bear (the group big and united in front) | 0.8 m | 28 | slow push toward the group | — | 3 humans: shout/clap clips; bear stop + idle | `label` "never run · stay together" | shouting, clapping |
| 28 | 67.5–72.0 | 67.5 Arjun aims the flare gun **at the snow between** them · 68.0 FWOOSH, a red streak · 68.4 the flare bursts on the snow, red light everywhere · 68.9 the bear flinches, turns · 69.6 it walks away, glancing back once · 70.5 the three breathe out, high-five · paw icon 4 fills | Bear: ears flat, a startled head jerk, then calm. Humans: wide eyes → relieved laughing faces | Wide high angle (the arc of the flare across the frame) | 4 m | 28 | slow crane up, long hold | **one frame = whole system**, a red glow | flare `S.throw` arc + light + smoke | `label` "flare between you and the bear", `check`, icon 4 | FWOOSH, fizz, the bear's huff, laughter |

**Mute test:** "Running makes it chase; standing together, shouting and a flare between them make it leave."

---

## SCENE 9 — Its world, not ours (72–82 s)
**Where / when:** morning, a gold low sun, calm ice.
**Viewer outcome:** 🥰 respect and calm.
**One frame = the whole system:** Arjun far away with binoculars on a ridge (small) + the bear back at a breathing hole (big, front) + the fox waiting behind it: everyone in their own place.
**What the voice will explain:** keep your distance, give it space, and the bear goes back to its life: waiting at a hole, saving energy for the next seal.

| # | Time | ACTION BEATS | FACE / attitude | Shot | Angle | Lens | Move | Trick | Tools | Graphics | SFX |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 29 | 72.0–75.5 | 72.0 the bear walks slowly across the gold ice · 73.0 the fox trots behind · 74.0 the bear reaches a hole, sniffs, lies down exactly like in Scene 1 | Bear: calm, slow blink, ears relaxed | Wide → medium (a callback to the hook framing) | 0.4 m | 35 | slow follow, ends on the Scene-1 framing | **callback** | bear walk, lie; fox trot | — | soft wind, gentle music |
| 30 | 75.5–79.0 | On a far ridge Arjun lowers his binoculars and smiles · Meera writes in a notebook · Sam packs the flare gun safely | Arjun: soft proud smile, blush; friends calm | Medium, the ridge in the foreground, the bear tiny below | 1.6 m | 35 | slow arc | — | 3 humans: idle, write | `label` "keep your distance", `check`, icon 5 | pen scratch, a bird call |
| 31 | 79.0–82.0 | The camera rises high above: the bear at its hole, the fox, the snow house, the camp, all small on the endless ice | — | Top view | 20 m | 24 | crane up (scale jump) | **scale jump** | `M.cam_path` | all 5 paw icons green, `heart` near the bear | wind, the music swells |

**Mute test:** "After the night, the humans watch from far away and the bear goes back to waiting at its hole."

---

## SCENE 10 — Ending (82–90 s)
**Where / when:** the camp, sunrise.
**Viewer outcome:** 🤩 confidence and pride ("I could survive this") = the title's emotion, plus a question to answer in the comments.
**One frame = the whole system:** the 5 rules as icons around Arjun (food far away, layers, snow house, stand together + flare, distance) + the number of attacks per year.
**What the voice will explain:** polar bear attacks happen only about 1–3 times a year in the whole world, because people follow these rules. "So, could YOU survive one night?"

| # | Time | ACTION BEATS | FACE / attitude | Shot | Angle | Lens | Move | Trick | Tools | Graphics | SFX |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 32 | 82.0–86.0 | 82.0 Arjun crawls out of the snow house into the sunrise · 82.6 stretches, smiles · 83.2 five small icons pop around him one by one (food box, layers, snow house, flare, binoculars) · 85.0 a big number appears | Arjun: a happy squint at the sun, a big smile | Medium front, the sun behind (rim light) | 1.2 m | 35 | slow push-in | **number in the world** | `M.pop` icons; `M.sign3d` number on the snow | `tag` "1–3 attacks a year worldwide" | pops, a ding |
| 33 | 86.0–90.0 | 86.0 Arjun turns to camera, points at the viewer, eyebrow raised · 87.0 behind him, far away, the bear lifts its head and looks at the camera too · 88.0 hold | Arjun: one eyebrow up, a cheeky smile. Bear: ears forward, curious | Close-up of Arjun → rack to the bear behind | 1.2 m | 50 | slow push, focus pull | **callback** + a question | `N.focus_pull` | `heart`, text "Could YOU survive one night?" | the music resolves, a soft huff from the bear |

**Mute test:** "He survived by following 5 rules; would you?"

---

## Checks (screenplay-guide §10 + bible Gate 6/7)
- [x] Every scene is life: the bear's routine (wait, hunt, eat, rest, sleep, smell, walk) and the humans' routine (cook, selfie, shelter, sleep, pee at night, watch), with relationships (bear and fox, bear and seal, three friends) and expressions in every row
- [x] Action beats every 0.3–0.8 s, the other character reacting (fox behind the bear, friends behind Arjun)
- [x] Frame 1 = the bear at the hole (the mystery); the hook ends on the SNAP
- [x] Tricks used: sky stage ×2, cut-open ×3, X-ray, macro dive, body window, cross-sections ×2, time passing, world swap, rewind ×2, builds itself, ghost preview, throw arc (flare), scale jump, numbers in the world, callbacks
- [x] One frame = the whole system in every scene
- [x] Feelings vary: curiosity → shock → aha → myth-break → chill → laugh → shock → pride → fear → relief → respect → confidence (the title's feeling)
- [x] The camera changes shot size on every cut, sits at the bear's or human's height, follows when they move
- [x] Real rigged animals; the bear and the humans never overlap (the closest is 30 m, then the flare)
- [ ] Facts to re-check before the voice: "about 1–3 attacks a year" (Polar Bears International), the 10 cm fat (Guinness), 40 km/h short bursts (McGill), frostbite times (NOAA). I've kept the smell distance and the exact inside temperature of the snow house as no number, because I couldn't confirm them.

## Gate status
✅ 0 · ✅ 1 · ✅ 2 · ✅ 3 · ⏳ 4 script (written after you approve this, as your screenplay-first rule says) · ✅ 5 (default, open to change) · ✅ 6 screenplay · ✅ 7 camera · ⏳ 8 effects/music/sound · ⏳ 8.5 tools plan · ⏳ 8.7 frame tests · ⏳ 9 final checks
