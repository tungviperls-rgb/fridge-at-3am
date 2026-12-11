# Strategy — One Image: The Fridge at 3 A.M.

## The one joke (readable at thumbnail size, no text)

A milk-carton night guard (police cap with gold star, badge, hand on hip,
stern angled brows) shines a flashlight on a cake slice caught sneaking
around the middle shelf at 3 a.m. The cake has its hands up, eyes darting
sideways, a scalloped bite already taken out of its tall corner, and crumbs
around its mouth and plate — caught red-handed. The wall clock (hour hand
right, minute hand up) says 3:00 without a single letter.

Supporting cast, each one glance: eggs asleep in their carton, a carrot
hiding behind a worried jam jar, cheese pretending to sleep, a shocked
tomato, pickles watching from their jar, and ketchup/mustard/soda/jar
watching from the swung-open door. Warm fridge glow against a dark blue
night kitchen; light pool on the floor.

## Technique

- Pure stdlib: own scanline rasterizer (rect / rounded rect / ellipse /
  polygon / thick line / arc) on an RGB bytearray; own PNG encoder
  (`zlib` + `struct`, filter-0 rows).
- Drawn at 2× supersampling (2048²), box-downsampled to 1024×1024 for
  smooth edges.
- Glow and floor light use pre-blended solid colours (fast slice fills);
  alpha blending is kept only where translucency matters (flashlight beam
  cone drawn *behind* the cake so the slice keeps full saturation, floor
  shadow, wall specks).
- Output: `$MAKEFUN_OUTPUT_DIR/entry.png`, default `/output`, chmod 0644.
  Deterministic — no randomness, no network.

## Revision history (viewed renders, same session)

- v1: joke read well, but the spotlight halo + beam overlay washed the cake
  out, the bite was hidden behind the flashlight, glow bands looked like a
  brown picture frame, and large-area alpha made rendering take 8.5 s.
- v2: smaller solid halo, deeper sponge colour, cake outline, bigger eyes,
  guard moved left, glow as pre-blended ellipses (3.3 s).
- v3: glow became a 14-step concentric gradient (no hard disc edge, clear
  of the clock); beam cone moved behind the cake so its colours stay
  saturated; flashlight arm shortened so the head no longer touches the
  bite; bite scallops shrunk so they read as a notch, not a cloud.

## Verification

- `MAKEFUN_OUTPUT_DIR=/tmp/fridge-test python3 -S -P -s main.py` → exit 0.
- `entry.png` is 1024×1024, ~50 KB (< 1 MiB), identical SHA-256 across
  repeated runs.
