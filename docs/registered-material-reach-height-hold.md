# Registered material anchors: one authored reach-height candidate — HOLD

Measured in the actual GNM neutral export on 2026-12-25 UTC/JST workflow. This is
the independent authored one-step, **not** a captured or reconstructed walk.
It replaces only the previous modeled-hip-midpoint Y witness of
[ed9e068](authored-calibrated-world-material-anchor.md). The official symmetrical
hip-width identity registration and fixed native-root reference transform
remain identical. HOLD004 provides rest anthropometry only; no captured
pose, contact phase, speed, unsupported time interval or root trajectory is
copied.

## One design decided before fitting

- Authored centerline: X=0, Z=0→0.25 m; rest→0.25 m/s→rest, 2 s,
  241 ticks at 120 Hz. Left swing 0.95–1.75 s, the previous 35 mm C2 bump,
  flat neutral foot orientation and zero native toe rotation.
- The exact ed9e material sites at floor-reference Y=0 are initial left
  (0.1599530503,0,-0.0921002505) m, right
  (-0.1605748609,0,-0.0904728426) m and terminal left
  (0.1599530503,0,0.1578997495) m. Fixed throughout each stance; no
  reselection after solving. Right stance lasts all 241 ticks.
- New Y is the previous defined reach-envelope lower soft-min, not a
  framewise correction to a rendered body. For each time derive the two
  exact hinge-distance upper ceilings from the actual registered hip
  offsets and authored ankle goals. With `m=min(U_left,U_right)`,
  `Y=m-0.001*log(sum(exp(-(U_i-m)/0.001)))-0.001` metres. Same one-mm
  smoothing scale and one-mm reserve as the previous reach-height study.
- Conservative analytic interval (all original route times, not just
  samples): [0.323326568, 0.819117580] m. The lower soft-min lies at least
  0.494097865 m above the worst lower reach bound and at least 1 mm below
  both upper bounds. Actual Y in [0.818675426,0.882347077] m; compared to
  the rejected prior midpoint Y [0.852585755,0.889082782] m the new design
  differs by -33.9103 to -6.6856 mm. This solves a geometric problem, not
  a clinical pelvis prescription.
- Original route is C1, not C2: acceleration changes at its acceleration/
  cruise/hold boundaries. Upper height roots stay nonsingular so Y is
  C1. The sole fixed zero-twist branch from prior research is used with
  the unchanged solver; unique monotone hinge root, no antipodal
  alignment for both sides over the entire bounded domain. No floating
  discontinuous lattice switch, no clipping, no extra smoothing,
  no toe articulation prescribed without ROM.

## Real weighted full skin — numerical result

Official source SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`
(GNM Body 4.0, fixed revision 69a73d4e70c0daacdb2af9e71cc8e52260868781).
Export based on exact main b33712c8facedd6fec6c865a086f899a95612d4a
exporter (blob 944f7672f2f6ef1de9509dda7c9a3454e5e9d83d) with localized
knee corrective, ocular default maintained. Actual pack body.bin SHA-256
`18d968dccb9d186061d28656134c4bd55d01b625a4945593cd22281966ddb228`,
body.json `03b6fcee6592ab796d7af1a799b44a0a92828e7a682d05a638fd0006eba9fb13`,
rig.json `2c7c400d75f8000915270c0a6bbad0ec0ef1825f4f50aa2dad9ca56b284ac017`.
Original 004 fixed hash and license per earlier registered reference audit;
no original, derived mesh, or local data shipped. 241 whole-body weighted
meshes of 37,105 vertices evaluated in memory using exactly registered
official identity coefficient -0.025362037122249603 and old pose correctives.

| Metric | Left | Right |
|---|---:|---:|
| Existing rated ROM and fixed0 branch on grid | 241/241 | 241/241 |
| Ankle reconstruction maximum | 2.51e-16 m | 2.12e-16 m |
| Ankle peak velocity / acceleration / jerk | 0.58579 m/s; 2.35728 m/s²; 34.22549 m/s³ | numerical zero; 3.59e-14 / 6.41e-12 / 1.39e-9 |
| Existing ankle jerk gate | ratio 1.00000000000244 (limit 1.15) | zero-reference numerical gate passes |
| Fixed material patch anchor max residual | 26.248 nm | 24.660 nm |
| Fixed patch horizontal slip max | 3.576 µm/s | 3.576 µm/s |
| Stance min/point floor gap | +1.967 nm | +1.967 nm |
| Max full actual foot corridor (limit 0.30 m) | 0.245860 m | 0.238759 m |
| Knee flex range | 5.460–49.351° | 4.115–6.567° |
| Stopped initial → terminal knee flex | 5.553→44.824° | 6.567→4.115° |
| Peak hip/knee/ankle angular velocity | 72.815/151.159/85.178°/s | 37.638/39.953/18.770°/s |
| Peak hip/knee/ankle angular acceleration | 1251.95/2406.58/1154.72°/s² | 550.81/1152.71/601.93°/s² |
| Peak hip/knee/ankle angular jerk | 30438.68/64341.32/33902.78°/s³ | 35204.58/73541.18/38337.96°/s³ |

All 64 joint bones (every parent link) length-drift max 1.6653e-16 m.
Modeled midpoint path reconstruction max 8.67e-19 m. Full-skin fixed
hold samples byte-identical (coordinate difference zero). Whole skin
minimum +1.863 nm from floor. Rated other joints neutral and inside
existing ROM; missing toe ROM acknowledged. Upper body is held neutral,
not healthy arm swing. All existing partial kinematic gates passed
without reducing any gate. Root midpoint total velocity/acceleration/
jerk finite differences 0.26426 m/s, 0.57927 m/s², 32.79158 m/s³;
Y-only 0.08569, 0.57927, 32.32256 respectively. Finite angular values
are diagnostics, not a physical torque/age/body-motion acceptance
threshold. The original route's acceleration discontinuity remains.

## Why this is still not a walk

1. The actual unloaded rigid sole still has **zero nonzero-area
   exact coplanar faces at its minimum on every stance sample**.
   In the old about-16 µm floor band the anatomically partitioned
   downward facet projected upper-sum is only 0.6555 mm² (left)
   and 0.6265 mm² (right), not a unique contact or load area. True
   finite support cannot be inferred from point contact or a tolerance.
   The official sole / tissue limitations and clinical sources are
   recorded in [plantar area anatomy audit](https://github.com/proofgauge/morphstage/commit/cea62d94f609b31b38234b3f859ccda9fa3a631d).
2. Reference area-weighted skin surface centroid is outside even the
   optimistic 4-mm near-floor convex hull on every right-only support
   sample (96/96), distance 156.114–197.933 mm. This is deliberately
   **not** human mass COM, COP, force or a balance test. The unsupported
   natural body shift remains unresolved; no new lateral root motion,
   foot anchor change or proxy tuning was applied.
3. Last stopped left knee remains flexed 44.824°, visibly implausible
   for a normal standing stop; right foot is still flat and fixed,
   arms neutral, no verified heel-toe roll, contact force or continuous
   non-kinematic body dynamics. No whole-body visuals, cloth, or human
   aesthetics accepted. Original route acceleration steps and local
   angular rates remain diagnostic weaknesses.

**Decision:** partial fixed-point geometric/weighted solver demonstration
only. Finite-contact and natural-motion gates HOLD. Do not merge into
actor, do not infer unsupported captured phases, do not advertise a
completed gait or path-following person.

## Reproduce

Use only previously authorized fixed 004 BVH, official GNM source and exact
exported pack with source license. Run locally after checking their hashes:

```sh
python -B -m pytest -q -p no:cacheprovider tests/test_registered_reach_height.py
python -B tests/diagnose_registered_reach_height.py /path/Walk_Random_Take_004.bvh /path/verified-pack /path/gnm_body.npz
```

This controlled run evaluated exact current exporter + fixed authorized model
in memory (single BLAS thread, no additional packages, no network).
Actual export 7.26 s, model load 1.81 s, diagnostic 27.38 s. Four synthetic
test bodies passed in-memory; formal CI not run. No media or raw material
committed; main unchanged. 
