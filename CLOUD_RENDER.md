# Cloud render plan (never on the laptop)

Every session: Cloud, environment "Default", model Sonnet. Blender 5.3 is the Python package bpy:
run scripts with `/opt/bvenv/bin/python script.py -- args` instead of blender.exe.
Setup (once per session): `python3 -m venv /opt/bvenv && /opt/bvenv/bin/pip install "bpy==5.3.*" numpy pillow scipy soundfile` and the apt line in render_cloud.sh.

## Phase 1 — check session (1 session)
1. `/opt/bvenv/bin/python inspect_assets.py` → asset_report.txt, rig_measured.json.
2. Fix rig_map.json from it: face_deg, clip names, stride speeds, bone names.
3. Test stills (gate 8.7): `CHECK_TIMES="1.0,5.3,8.5,13.2,15.9,20.0,21.2,25.0,29.8,33.4,37.6,41.0,43.5,46.0,52.6,55.5,59.0,62.0,65.8,68.4,70.6,74.0,78.5,85.0,88.5" bash render_cloud.sh check 0.5`
4. Contact sheet, 12 checks; push fixes + frames_check/ to main. The user approves the look here.

## Phase 2 — 20 render sessions (after approval)
Session K (K = 0..19): `bash render_chunk.sh K 20` → pushes branch frames-KK.

## Phase 3 — assemble session (1 session)
`bash assemble.sh 20` → renders anything missing, post.py, mix.py, encode → out.mp4. Send out.mp4 to the user.

## Memory (measured in phase 1, 4 CPU / 15 GB machine)
One render.py process (Eevee on llvmpipe + Freestyle) peaks at ~11-12.7 GB at half size, so run ONE worker per
~13 GB of RAM (render_chunk.sh / render_cloud.sh now cap the worker count by RAM). render.py leaves the sky stages
out of ice shots and the ice world out of sky-stage shots (beyond clip_end anyway). Expect a few OOM kills; the
retry loops resume where they stopped.
