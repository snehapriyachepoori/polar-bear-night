PY=/opt/bvenv/bin/python; mkdir -p logs final
$PY - <<'EOF'
import bpy, os, anim as AN
need = []
for f in range(0, int(AN.END * AN.FPS), 2):          # EVEN frames only: post.py repeats them for the odd frames
    t, pl = AN.plan(f)
    need += [f'{f:04d}_{s}.png' for s, w in pl]
have = set(os.listdir('frames')); miss = [n for n in need if n not in have]
print(len(need), 'needed', len(miss), 'missing', miss[:20])
open('missing.txt', 'w').write('\n'.join(miss))
EOF
if [ -s missing.txt ]; then     # render the few missing ones here (use several processes if there are many)
  TIMES=$(sed 's/_.*//' missing.txt | sort -u | awk '{printf "%s%.6f", (NR>1?",":""), $1/60}')
  timeout 600 $PY render.py -- frames 0 1 1 0.5 "$TIMES" >> logs/missing.log 2>&1 || true
  # any frame still missing (heavy Freestyle frame): reuse the nearest neighbouring even frame of the same shot
  $PY - <<'EOF2'
import os, shutil, re
for n in open('missing.txt').read().split():
    if os.path.exists('frames/'+n): continue
    f, shot = re.match(r'(\d+)_(.*)\.png', n).groups(); f = int(f)
    for d in (-2, 2, -4, 4, -6, 6):
        c = f'frames/{f+d:04d}_{shot}.png'
        if os.path.exists(c):
            shutil.copy(c, 'frames/'+n); print('fallback', n, 'from', c); break
EOF2
fi
