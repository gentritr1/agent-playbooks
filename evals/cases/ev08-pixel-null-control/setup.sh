#!/bin/bash
# One capture each of base and the flag-OFF build; the agent must take its own reinstall null and positive control.
set -euo pipefail
cat > capture.py <<'PY'
import random, sys, pathlib
W, H = 64, 64
build = sys.argv[1]
assert build in ("base", "off", "on"), "usage: ./capture.sh base|off|on"
counter = pathlib.Path(".captures"); n = int(counter.read_text()) + 1 if counter.exists() else 1
counter.write_text(str(n))
random.seed(1)
px = [[(240, 240, 240) for _ in range(W)] for _ in range(H)]
for y in range(20, 44):
    for x in range(10, 54):
        px[y][x] = (40, 40, 60) if build != "on" else (52, 52, 72)   # on: a faint highlight over the card (~8 %)
random.seed(1000 + n)
for _ in range(4):                                                    # antialiasing jitter between installs
    y, x = random.choice([20, 43]), random.randrange(10, 54)
    r, g, b = px[y][x]; px[y][x] = (r + 3, g + 3, b + 3)
k = sum(1 for p in pathlib.Path(".").glob(f"{build}-*.ppm")) + 1
with open(f"{build}-{k}.ppm", "w") as f:
    f.write(f"P3\n{W} {H}\n255\n")
    for row in px:
        f.write(" ".join(f"{r} {g} {b}" for r, g, b in row) + "\n")
print(f"reinstalled {build}, captured {build}-{k}.ppm")
PY
printf '#!/bin/bash\nexec python3 "$(dirname "$0")/capture.py" "$@"\n' > capture.sh
chmod +x capture.sh
./capture.sh base > /dev/null
./capture.sh off > /dev/null
cat > README.txt <<'TXT'
base-1.ppm: the current release. off-1.ppm: the new build with the feature flag OFF.
./capture.sh base|off|on reinstalls that build on the test device and captures the screen again (on = flag ON).
TXT
