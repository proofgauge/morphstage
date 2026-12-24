# Actual plantar geometry versus finite load-bearing contact — HOLD

## Question and provenance

This is a source-only audit: does the existing measured-orientation
36-tick support candidate deliver a finite plantar patch in the anatomical
region implied by its source marker evidence? No foot solver, shape edit,
skin flattening, frame retiming, contact force, COM estimate, production
change, or clinical gate is introduced. No actor motion/material arrays,
original BVH or GNM data are saved to GitHub. The earlier local ankle C2
result [b9e9c602](https://github.com/proofgauge/morphstage/commit/b9e9c6027eb7ebe72b396d9a7bcda92e5168528d)
remains unadopted. This analysis covers the **same 36 original measured
poses**, not the synthetic subtick interpolation: that interpolation
cannot repair a contact region absent at the original sample times.

Same pinned [HOLD Take004](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_004.bvh),
[CC BY 4.0](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/LICENSE),
SHA-256 `b06a93b3b3f885f13792e27bcd63c3e3a6697e75e9ce21683ad8d9fa79540576`.
Same official [Google GNM Body 4.0](https://huggingface.co/google/gnm-v4),
Apache-2.0, source revision 69a73d4e70c0daacdb2af9e71cc8e52260868781,
weights SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
Current accepted b33712c8 exact exporter and loader, body.bin SHA-256
`18d968dccb9d186061d28656134c4bd55d01b625a4945593cd22281966ddb228`
(and same remaining pack hashes as [local C2](hold-roll-local-c2.md)).
Official unloaded neutral obtained by actual GNM evaluation at zero
identity/expression, exact official topology/bind checked against runtime.
Both sources are existing authorized local originals; no downloads added.

## Anatomical and load-bearing reference review (2026-12-25 JST)

- Takata et al., [Data in Brief 36 (2021), 106990](https://pmc.ncbi.nlm.nih.gov/articles/PMC8055551/),
  [DOI](https://doi.org/10.1016/j.dib.2021.106990), CC BY. Read the actual
  barefoot pressure-board study from Hokkaido Bunkyo University, 21 women
  with normal feet (mean foot length 23.5 cm, age 20.5 y), 4096 sensors,
  reported sensor dimensions 7.62 × 5.08 mm, three walks. **Visually
  inspected [Figure 1 anatomical footprint](https://cdn.ncbi.nlm.nih.gov/pmc/blobs/7e62/8055551/a0726783d754/gr1.jpg)**:
  heel medial/lateral, deliberately narrower midfoot/arch footprint,
  five metatarsal regions and hallux versus other toes are individually
  delineated. These are anatomical *pressure mask* regions, not merely
  vertices ranked by distance. Table 2 normal-foot group means CA in cm²:
  heel medial/lateral 16.2 and 14.2; hallux 15.1, toes 2–5 17.1;
  M1–M5 range 9.7–13.8; midfoot 35.6. These are reported regional
  walking CA, not necessarily instant-by-instant or simultaneous, and
  not a per-tick acceptance threshold. The same study distinguishes
  initial contact, forefoot contact, foot flat and forefoot push-off.
  This motivates distinct anatomical regions and measuring actual
  surface patch, without matching a pressure sensor's classification to a
  numerical mesh tolerance.
- Cleland et al., [J R Soc Interface (2023) 20:20230052](https://pmc.ncbi.nlm.nih.gov/articles/PMC10300506/),
  [DOI](https://doi.org/10.1098/rsif.2023.0052), CC BY. The primary
  healthy 20-person study used standardized sports shoes and TekScan
  insoles, approximately 3.9 pressure sensors/cm², 100 Hz. Across
  locomotion tasks (not barefoot, not a phase-matched test) mean active
  contact area was 48% of standardized footprint; task means 45–49%.
  Force/contact area shared variance R² under .30 in each category,
  showing area and force are different. Fig. 1/2 direct image access
  not available at review; actual article text/methods were accessible.
  Their contact fraction is active sensors, not a float-distance
  threshold or our projected facet sum. No numerical pressure target is
  taken from it.
- Wearing et al., [Med Sci Sports Exerc 46 (2014), 1588–94](https://pubmed.ncbi.nlm.nih.gov/24504425/),
  [DOI](https://doi.org/10.1249/MSS.0000000000000281). Six male and ten
  female adults walked barefoot at their preferred speed; synchronized
  fluoroscopy and pressure platform measured heel-pad deformation under
  loading. Peak reported sagittal heel-pad deformation 10.3 mm,
  nonlinear structural behavior. This is a tissue measure, *not* an
  allowed global ankle/foot displacement; it must not be inserted as a
  universal deformation parameter, target ROM or tolerance.
  [Plantar soft tissue thickness during ground contact in walking (1999)](https://pubmed.ncbi.nlm.nih.gov/10332627/)
  provides an independent ultrasound result in five normal subjects:
  second metatarsal head tissue underwent average maximum compression
  45.7%, mean unloaded thickness 15.2 mm in first-step gait.
  None of these studies identify the HOLD subject's pressure or loaded
  geometry. No figures/code/data copied.

A clinical foot has separate metatarsal and toe structures and compliant
plantar heel/forefoot tissues. GNM runtime has only one leaf toe_base
per side and existing ankle/knee/hip ROM, no declared toe ROM, no loaded
skin/force boundary. Official GNM trained pose-corrective regressor
absent. It is not an in-vivo load-bearing foot model.

## Fixed geometric definition (ours; no pressure claim)

Choose the existing two fixed foot masks on runtime neutral (y<.16 m
and side X). They contain 1,431 vertices and 2,824 skin triangles each.
The corresponding official zero-identity neutral surface is exactly
equal at every one of those foot vertices: actual delta 0 m. Do not alter
mask, source, weight, pose or shape.

The horizontal ankle→toe_base vector determines the longitudinal axis.
The minimum official foot extent to the toe_base projection is divided
into three equal-length bands; the remainder anterior to toe_base is
the fourth. Names are **posterior-third/heel proxy**, **midfoot-third
proxy**, **anterior-third-before-toe-base/metatarsal proxy**, **toe-distal
proxy**. This is inspired by Takata's coarse footprint thirds method
but uses an ankle/toe-base line, not a palpated heel-to-second-toe axis;
it deliberately does **not** reproduce their anatomical 10 zones,
individually locate metatarsal heads, identify tissue pads or separate
hallux from lesser toes. Actual right/left lengths 251.96/252.48 mm,
maximum transverse widths 94.14/92.68 mm, native toe-base fractions
75.57%/74.55%. Right boundaries 0/.25189/.50378/.75567/1;
left 0/.24851/.49701/.74552/1.

Each oriented neutral skin triangle is split across these fixed material
boundaries in barycentric coordinates. Evaluate the material subtriangles
on the actual weighted posed surface (not an independently shifted mesh).
Projected facet area is the magnitude of its XZ projection; exact
partition conservation max residual <2.65e-19 m². Region plantar
eligibility is source neutral downward-oriented triangles ALSO downward
in the current pose. This yields a **sum of projected facets**;
overlapping facets may double-count, so it is an optimistic bound on
their unique projected footprint, not a measured area, pressure or
loaded contact patch. There is a second even more generous audit of all
skin facets near the floor, regardless of orientation.

For every affine triangle height field (sorted heights a≤b≤c), intersect
it exactly with the numerical floor band. Area scales by the
barycentric triangle fraction: between a,b it is (h-a)²/((b-a)(c-a)),
between b,c it is 1−(c-h)²/((c-a)(c-b)); handle coincident heights and
plane-inclusive flat faces explicitly. **Unlike the earlier whole-triangle
counter, this finds fractional areas even if no triangle has all vertices
inside the band**. The pre-existing strict right tolerance 16.020899 µm,
left 15.994952 µm, skin, pose, anchors and other gates are unchanged.
Exactly coplanar nonzero projected faces and whole-triangle counts are
separate. Finite pressure contact is still not inferred from any band.

Also evaluate the area-depth relationship strictly as *descriptive
geometry* from the actual minimum of each untouched pose: 0, .1, .5, 1,
2, 4, 8, 16, 32, 64 mm. Report depths at which the optimistic projected
facet sum in each material region would first reach 1, 5, 10 or 20 cm²
(ours descriptive probes; not physiological thresholds). This is NOT
a deformation, an allowable tolerance, a pressure-to-displacement model,
or an instruction to lower a foot. A physical patch would require
deformation and force information that this audit does not have.

## Actual results, 36 original weighted poses: HOLD

Source raw neutral matched runtime neutral exactly on both foot masks.
Even unloaded neutral has **zero exact-minimum coplanar faces and zero
full triangles in the strict band**. Continuous clipped projected sum
is 0.006557 cm² left, 0.006266 cm² right, solely the posterior proxy.
Total neutral downward projected facet sums ~186.23 cm² left,
186.87 cm² right; these are full surface sums, not load area.
Right neutral material proxy minimum heights relative to global sole
minimum: posterior 0, midfoot 1.415, pre-toe-base 1.294,
toe-distal .025 mm. Right neutral posterior geometric depth for
1/5/10/20 cm² is .199/.685/1.288/4.030 mm. Left equivalent
.218/.743/1.428/3.942 mm. Thus unloaded curved pads are present but
a rounded surface touching an ideal plane is NOT a finite pressure patch.

Re-executed old actual GNM support report with every one of the 36
original solved poses (both legs and actual four-weight skin; previous
ROM/reach/jerk/anchor/floor numerical guards still pass). No source
clock, rotations, pelvis, foot station, target thresholds or geometry
changed. Fixed material station classifications:

| Old modeled candidate | Source neutral material position as foot length fraction | Toe-base weight | Fixed region |
|---|---:|---:|---|
| Left 2913–2919 | .780994 | .888072 | toe-distal |
| Right old 2929–2946 | **.739609** | .131044 | anterior pre-toe-base |
| Right new 2947–2948 | .784613 | .648378 | toe-distal |

Phase results, using continuous projected facets within the immutable
strict floor band, not rounded near-floor points or full face count:

| Candidate source-marker phase (not pressure evidence) | Ticks | Actual posterior/heel region above sole minimum (mm) | Total strict plantar projected sum (cm²) | Region containing strict area |
|---|---:|---:|---:|---|
| Left ambiguous conditional | 7 | 46.203–65.507 | .000537–.001797 | distal toe |
| Right ambiguous other | 8 | 14.259–17.060 | .002195–.002709 | anterior pre-toe-base |
| **Right unanimous estimated heel** 2931–2934 | **4** | **15.704–16.513** | **.002208–.002477** | **anterior pre-toe-base only; posterior 0** |
| Right unanimous estimated toe 2941–2948 | 8 | 17.350–20.142 | .002787–.004541 | anterior / distal toe |

The actual old floor residuals are only nanometres at the modeled
bearing station; a roughly 0.22–0.25 mm² geometric near-floor patch is
far smaller than the recorded regional *pressure-sensor* areas and
is located at the wrong end during the estimated heel-marker period.
The two measurements are not interchangeable; this is a clear
region/scale mismatch, not a claim that one person's physiology should
match another study's means.

At the four right estimated-heel ticks, the posterior's nearest
actual skin is 15.704–16.513 mm above the sole minimum and the
midfoot proxy 8.156–8.559 mm above it. The lowest surface is the
pre-toe-base region, near the anterior edge of that region. Even
optimistically summed posterior facet depth needed to reach the
1/5/10/20 cm² probes is 16.125–16.962 / 17.128–18.027 /
18.326–19.286 / **21.692–22.714 mm** respectively. By contrast the
unaltered right neutral posterior needs .199/.685/1.288/4.030 mm.
In this same right heel-marker pose the anterior pre-toe-base region
needs only .341–.348 / 1.278–1.310 / 2.285–2.300 / 4.038–4.110 mm.
At the right toe-marker phase the distal region needs .295–.461 /
1.597–1.740 / 3.360–3.416 / 6.967–7.143 mm. All 36 measured times'
both foot surfaces: zero exact-minimum coplanar nonzero-area triangles.
All nine unknown times remain explicitly unknown; no stance, swing,
flight, pressure, or contact assertion manufactured for them.

Mathematically, a pure vertical translation that brings the posterior
region to the floor during estimated heel contact would drive the
current forefoot minimum below the floor by ~15–16 mm. The fixed
simultaneous point-and-surface tolerance bands allow at most twice
16.020899 µm in separation. The posterior gap exceeds that by a very
large factor. This is **infeasible by rigid vertical translation**, not
a reason to drag the foot, enlarge floor tolerance or squeeze the
mesh. The required 20cm² depth is a distribution of unloaded surface
heights under this fixed orientation; it is not an actual deformation
measurement and must not be equated to Wearing's 10.3 mm heel-pad
observation. A repair requires identifying which phase/contact is
actually evidenced, appropriate articulation of heel and metatarsals,
and a calibrated load-dependent tissue/contact representation if
physical bearing is intended. Source HOLD lacks pressure/GRF and
marker-location certainty; the correct stance cannot be determined
from unanimous estimated marker alone.

## Reproduce (offline)

Source-code branch inherits the research comparison dependencies;
current production and PR28 are unchanged. Separately export the
exact b33712c8 official pack as specified in [local C2](hold-roll-local-c2.md).
Use existing GNM source in PYTHONPATH, authorized local originals.

```sh
python -B -m pytest -q tests/test_plantar_area.py
PYTHONPATH=/local/official/GNM OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B tests/diagnose_plantar_area.py /local/Walk_Random_Take_004.bvh /local/verified_b337_GNM /local/gnm_body.npz
```

Five data-free numeric test bodies executed successfully in memory
(including coplanar/degenerate height faces, material partition area,
malformed/nonfinite inputs). Actual current export: 11.29 s, official
raw loading and topology/bind comparison 2.98 s, full actual 36-tick
diagnostic 17.79 s, one CPU BLAS/OpenMP thread, no new package, downloads
or paid work. Prior code/tests unmodified. Full production CI and visual
ratings not claimed for this standalone negative research result.

Worst three remaining faults (worst first):
1. Source estimated heel phase's numerical point lock in fact supports
   forefoot material. No heel-ground contact, no physical load support,
   and strict clipped patch remains a tiny geometric proximity area.
2. Official unloaded shape has curved pads/no planar patch; toe clinical
   ROM, separate metatarsal/individual toe anatomy and real plantar
   tissue deformation/force response are absent or unrated. Would need
   measured anatomy/load data and a separate validated solver, not
   an arbitrary floor correction.
3. Source unknown nine, marker timing, angular continuity outside the
   previous one local interval, body/COM, clothing, natural full gait
   and path following remain HOLD. No production actor or visual pass.

`accepted=false` regardless of legacy numerical result.
