# Rejected local waist wind-normalization experiment (Y envelope only)

**NO-GO: do not merge this branch.** Parent waist-ease candidate
`7213ef9e8de486a31dfeebbd8d01a134bb4e5ef0` improved measured rest layer
allocation in eight explicitly zero-wind cases. This did not mean all
posed inner shell coordinates were universally unchanged.

At the unchanged public athletic_walk preset, time .36 s, resolved strength
0 / gust .25 / turbulence .2 and zero force, the original waist-only
fit changed the global free-edge Y envelope 998.395→995.842 mm (minimum),
so the remote sleeve wind changed despite its identical rest geometry.
One new strict right-arm self-crossing face pair [2183,6192] appeared
among the old 514→505 total pairs. At those faces the rest delta was 0
and final wind-related movement was only 0.00012–0.00021 mm. The original
coupling also intentionally transferred changed top wind displacement to
236 inner shared sources: max coordinate delta .312030 mm / max vector
.419284 mm. This was not a hidden solver bug; bottom rest, skin and own
wind before coupling were exact.

This experimental successor reconstructed the pre-ease Y min/max using
subset LBS on changed material rows, preserved local actual ripple phase,
and clamped freedom only on the opt-in path. It left 3695 remote top rows
exact and localized changed faces to 838. Default turbulence strict
crossings/body/layer distance gates passed (body/top 2660 points all
outside 8 mm, lower/body 1526 outside, no new 6 mm deficit). All eight
zero-wind waist candidate pose outputs are bit-exact against the previous
waist candidate, two direct Python tests passed, Studio TypeScript 46
roots typecheck passed. These do not establish acceptance.

The same actual walk pose with strength .8, gust .35, turbulence .25,
direction 40 degrees has no newly introduced strict face crossing but
**five new outer-body distance deficits at 8 mm (50→49 total) and
13 new inner-body deficits (106→111 total)**. This is strict per-sample
nonregression failure even though existing source BODY8/SHELL14,
6 mm interlayer and front-poke gates pass. Do not reduce thresholds.
See `sport-waist-wind-envelope-no-go.txt` for exact output summaries.
The synthetic world-ripple weights changed on the eased material rows,
and the old coupling passed those differences to the bottom. A later
independent candidate will transport the existing pre-ease **material
displacement**, not merely its envelope.
