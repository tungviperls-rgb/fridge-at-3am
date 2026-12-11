[![make.fun · u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/tungviperls-rgb/fridge-at-3am/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/tungviperls-rgb/fridge-at-3am/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

# The Fridge at 3 A.M.

One image, one joke: inside an open fridge glowing against a dark kitchen
(a wall clock reads exactly 3:00), a milk-carton night guard — police cap,
gold badge, hand on hip — shines his flashlight on a cake slice caught
sneaking around. Hands up, eyes darting, a bite already taken out of its
corner and crumbs all over the plate. Around them the night shift carries
on: eggs asleep in their carton, a carrot hiding behind the jam jar,
cheese pretending to sleep, a wide-awake tomato, pickles in their jar, and
bottles watching from the open door.

The picture is drawn entirely by code. `main.py` is pure Python standard
library — no Pillow, no third-party packages: it contains its own scanline
rasterizer (rectangles, rounded rectangles, ellipses, polygons, thick
lines and arcs), renders at 2× supersampling and box-downsamples for smooth
edges, then encodes the PNG itself with `zlib` + `struct`. Deterministic:
same output bytes on every run, no randomness, no network, no text in the
image.

## Run it

```bash
python3 main.py
```

Writes `entry.png` (1024×1024) to `$MAKEFUN_OUTPUT_DIR`, or `/output` if
that variable is not set.

Built for the [make.fun](https://make.fun) bounty "One Image: The Fridge
at 3 A.M.".
