# How v4 works

## Dynamics

The executable entry point is `wardrobe.py`. Run in a fresh Blender process. The renderer uses Cycles on CPU. The garment calculation uses NumPy and Blender's triangle trees directly, so it needs no cloth cache or viewport.

1. `wear.py` supplies moving reference coordinates, fixed connectivity and UVs. These serve as a fitting guide and bound the collision search. The simulator keeps displacements and velocities across frames. It warms up before the first pose, including the end of the clip for loops.
2. `loom.py` takes a fixed reference length per edge and diagonal from the sequence. Each step includes gravity, tensile and compressive strain, bias shear, bending from the second graph Laplacian, and long-range warp tension along the surface. A small directional bending bias seeds the gathers. The elastic support to the reference surface varies across the panel and is strongest near the belt. Changes to the clip can affect the inferred rest metric. Fit one complete shot at a time.
3. The belt has shorter rest lengths and applies inward pressure. At each relaxation step it exchanges normal impulses with the tunic on the same material columns. Its knot and tails have their own free vertices. The exposed sleeve is loaded across the measured shoulder–elbow axis. When a long warp reaches the floor, compressed yarn buckles and can return over the lower layer.
4. `outer.py` routes the free-edged sheet. `sheet.py` carries warp, weft and bias strain over the solved tunic, shoulders and arms. The edges can roll under bending. When the lap takes the load, both branches of the large fold slide, exposing a different amount of tunic on either side. A final mean path-length constraint redistributes tension after contact.
5. Contact uses local support planes, triangle overlap queries, spatially distributed step limits, and a time window across adjacent samples. New length or acceleration impulses must clear the surfaces again. The final audit is separate. The solver is a guided position-based approximation. It does not implement the Blender cloth modifier or a calibrated wool constitutive model.

The following papers informed the use of separate internal and contact solves and the choice to examine time discretisation. The numerical scheme here is custom.

- [Bridson, Fedkiw and Anderson, Robust Treatment of Collisions, Contact and Friction for Cloth Animation](https://www.cs.ubc.ca/~rbridson/docs/cloth2002.pdf)
- [Macklin and colleagues, Small Steps in Physics Simulation](https://diglib.eg.org/bitstream/handle/10.1145/3309486-3340247/02-14-macklin.pdf)

## Recreate the comparisons

Start in this directory with a local GNM 4.0 export and Blender on PATH. Use separate, trusted source folders for [delivery](https://github.com/proofgauge/morphstage/tree/ec11918422b811fec528cc0945d78aa90036131b) and [delivery-v3](https://github.com/proofgauge/morphstage/tree/205f5935187ac4b782bd128df3a633fba47ec0d6). The comparison script uses only the procedural examples. It takes no cast archive or existing scene as input.

```
python baselines.py all ../delivery ../delivery-v3 assets/gnm plates
python examples.py all study --views --film
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P test_stop.py -- study assets/gnm
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P inspect_cloth.py -- study walk sit prayer clasp pick --frames study/audit.csv --summary study/summary.csv
python inspect_film.py study/prayer.mp4=90
```

`plates.py` exposes each panel separately at the same origin under the same lights and orthographic camera. It combines linear pixels before colour conversion. Three versions appear left to right in release order. Each comparison is 2560 pixels wide. For each direction and motion, the body array, frame, lighting, camera and dye are identical. The first release only offered elbow-length sleeves, including on the clasp pose. Movies use the selected row's colours. The dye override in each comparison gives the three geometries equal contrast.

| Motion | Frame | Dye row | Initial release validation |
|---|---:|---:|---|
| Walk | 3 | 3 | Passed its original tests |
| Sit | 33 | 3 | Body and belt, 13 pairs at frame 20 |
| Prayer | 42 | 2 | Body and tunic, 8 pairs at frame 22 |
| Clasp | 24 | 14 | Passed its original tests |
| Pick up | 32 | 2 | Body and belt, 58 pairs at frame 25 |

The original validation stops at the first failure. A failed baseline is saved only as a diagnostic. Never use it as a certified garment. The v4 path stops before writing the requested costume on a failed check.

## Upper-arm clearance

Run `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P arm_clearance.py -- plates` after the comparison above. Each value below is the median unsigned distance in millimetres from 2,108 GNM vertices assigned to upper-arm segments 9 and 33 to the nearest triangle on the tunic, before rendering. Walk pools all 28 samples. Other rows use the listed pose. A smaller distance indicates a closer fit, without assessing whether the folds look good. The independent intersection tests still apply.

| Motion | First release | v3 | v4 |
|---|---:|---:|---:|
| Walk | 41.0 | 50.7 | 11.6 |
| Sit | 25.8 | 44.7 | 10.7 |
| Prayer | 21.6 | 45.5 | 15.7 |
| Clasp | 26.7 | 51.2 | 14.3 |
| Pick up | 27.9 | 50.3 | 12.0 |

## Run record

The 17 generated clips contain 917 frames. The five three-version studies account for 303 frames. The outer-layer studies add 215 veil frames and 199 mantle frames. The remaining 200 frames cover raising an arm, presenting an object, turning and the articulated lead study. All archived clothing was re-opened with freshly generated, coordinate-identical bodies and tested in a separate Blender process.

[The frame table](checks.csv) contains zero crossing pairs, zero floor violations and zero one-frame failures. The largest measured sheet errors are 1.052% across and 1.801% along the sheet, rounded up. The largest frontal ratio for the mantle is 1.089, rounded up. These results cover the listed fixtures only.

[Clip averages](motion-results.csv) run from 0.534 to 2.843 seconds per frame, or 1.561 seconds weighted across samples. The timer starts before fitting and includes collision checks. Archive compression and Cycles rendering are separate. Timings depend on other CPU work. One concurrent run of the seated mantle took 3.090 seconds per frame. Without concurrent rendering the same shot took 1.453 seconds per frame with identical vertex arrays for all three layers. These are clip averages, not bounds on individual steps.

## Limits of the checks

- Values in `checks.csv` refer to the sampled meshes at 24 Hz before render-time subdivision and 2.4 mm solidification. Each wardrobe surface is tested against itself and the others, the body, the specified bench and the floor. Body self-contact is outside this audit. It does not guarantee continuous collision detection between samples or certify an arbitrary new movement.
- A reversal is half the excess length of two consecutive displacements over their chord. The midpoint test measures distance to the midpoint of the neighbouring positions. Limits are 30 and 65 mm multiplied by body scale. The loop seam is included for a cyclic input. Motion refinement uses tighter internal thresholds.
- Sheet size is estimated from the mean 3D path length along each material direction. Both errors must be strictly below 5 percent in magnitude. This measure does not certify local strain. The mantle silhouette includes the underlying body, tunic and belt and must be less than 1.35 times their frontal width.
- The bench is fixed at x from −0.245 to 0.245 m and z from −0.690 to −0.300 m. Use a shot aligned to this convention. The optional lead-in checks an articulated transition and is excluded from the output timeline.
- The folded edge can still look heavy at the back of the knees. A frontal seated mantle can still hide individual knees. Inspect the side profile and the shoulder silhouette in a new shot. The narrow end of the sash may sit slightly above a seated thigh. Face, hair, hands and skin styling are unchanged.
