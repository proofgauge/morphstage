# Actual material-area XPBD mass comparison — informative NO-GO

This is an isolated physical comparison after the previous [native Blender resolution NO-GO](blender-cloth-resolution-20261225.md). We stop searching time-step counts and hold one mathematical model, material geometry, support, collision surface and wind protocol fixed. **Only vertex mass distribution changes.** Both mass choices have the same total mass and the same area-based compliance and pressure law; both are tested in matched zero and pulse arms. Neither pulse passes every unchanged acceptance condition.

![Actual measured scalar curves](xpbd-area-mass-curves-20261225.svg)

The accompanying [scalar results](xpbd-area-mass-results-20261225.json) contain actual summary/25-frame curves, measured checkpoints, full internal-state extrema and actual raster hashes, not raw official or derived mesh coordinates. The SVG shows the authored-frame curves and separate all-internal-state extrema; no claim about unobserved intervals. XML syntax was verified; scalar chart was not visually raster-inspected in the read-only environment.

## Scope and actual inputs

Exact `bd97aae1537e3a8d0f2148bd6bfaa051378fae8f` lab source, fixed source blobs and official GNM pack, source weights SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`. Same `greek_chiton`, youtube_safe linen idle .36 s pre-collision actual body and material as the previous Blender probe. The original 520-vertex/960-triangle full lower/belt pre-pair was not accepted (628 ordered pokes). We use the **same bounded actual free hem band** rows 3–12, original generated source IDs 120–519, 400 vertices / 720 original triangles, no remeshing or rewritten material edges. Initial actual output equals the original posed strip; its independent body samples and body-coverage proxy are safe. The 40-vertex top cut boundary is pinned exactly, as a reference probe rather than the full garment's waist dynamics.

Installed Blender 4.3.2 is only the Python + exact triangle BVH backend here; this is **not Blender's native cloth solver**. No new dependency, external script, model, cost, filesystem workaround, or GPU. Actual official skin mesh is compacted with exact original source correspondence (31,750 vertices / 63,496 triangles) without changing faces. It and the genuine upper chiton/fold/belt/left-right sandals are static triangle colliders. No actual body animation or route in this bounded comparison. Full official assets remain local.

## Mechanism, physical assumptions and real material audit

For every genuine rest triangle with area A, give A/3 to its three vertices and A/3 to its three edge dual areas. Their sums each equal true sampled material area. With provisional areal density rho=.18 kg/m²:

- A_vertex is the sum of the incident triangle thirds.
- Area mass m_i=rho A_vertex; uniform m_i=mean(area mass), **same total mass**.
- Actual material area 1.140646868 m²; total mass .205316436 kg. Uniform per-vertex mass .00051329109 kg; area mass range .000130616–.001259338 kg.
- For an independent **1 Pa** coherent material-area pressure, F_i=A_vertex N and acceleration F_i/m_i: uniform mass across free real vertices gives 1.51685–13.63032 m/s² (median 5.01049); area mass gives 5.55556 m/s² at every free vertex. This is a direct mathematical and actual-rest quantitative cause of load-distribution disparity, not a claim that all native Blender strain failures were caused by it.
- Membrane modulus K=500 N/m is a **provisional reference-model value**, not measured historical linen. An actual rest edge of length L and dual area A_e gets stiffness K_e=K*A_e/L², distance compliance 1/K_e. Same stiffness/compliance in both arms. Measured K_e range 26.62–985.95 N/m, retaining true L and material topology. This follows edge strain energy 1/2 K A_e (deltaL/L)² rather than treating every uneven grid edge identically.
- XPBD distance projection uses total per-step multipliers, inverse masses and compliance divided by dt² (see Macklin et al., [XPBD](https://matthias-research.github.io/pages/publications/XPBD.pdf)). The 1120 original undirected triangle-edge constraints and 720 ring/column cosine-curvature proxies use deterministic independent groups (6 colours each). The rotation-invariant cosine gradient was independently checked by finite differences on four actual rest triplets. Bend proxy energy .002 J is **not a calibrated textile dihedral law**. No per-frame new material rest.
- Same fixed 120 Hz integration (120 steps over 1.0 s), eight constraint passes per step, gravity 9.81 m/s², air density 1.225 kg/m³, unit normal drag, damping .6/s and tangential contact-correction friction proxy .25. These choices are not tuned between arms or asserted to be measured textile/aerodynamic constants. Use material reference triangle area and current triangle normal to distribute normal relative-air pressure: 1/2 rho_air A_triangle(v_relative dot n)|v_relative dot n| n, divided among the three vertices. Body/cloth velocity feedback is real; the prescribed airflow law/clock is identical across masses. This is deliberately different from the prior native Blender normalized-force units.
- Zero and pulse each start from identical actual geometry and zero free velocities. The pulse wind speed (experimental physical units) rises from 0 at .25 s to 2 m/s at .5 s, holds through .75 s, and returns to 0 at 1 s. Direction is the same 40° authored azimuth; no camera/time-order motion proxy.

## Actual contact implementation and independent gates

The physical contacts use the installed exact triangle BVH. Of the 63,496 actual skin triangles, 920 face normals initially oppose their averaged official skin normals; use the official normal sign to orient the contact normal while retaining the actual triangle coordinates/indices. Independent legacy sampled skin tests still use the original official normals without modification. Nearest triangle signed Euclidean distance uses the oriented face side and fixed body clearance 8 mm; real other garment surfaces use two-sided 6 mm clearance. Every solver pass projects body, external garment, and material constraints together in deterministic order, for vertices + original edge midpoints + triangle centres, not a cropped set of convenient contacts. Body is static in this test; cloth motion may generate active contacts.

Distance to a fixed surface is 1-Lipschitz. A previous positive-side body nearest-distance query may certify a skip only if its distance exceeds the unchanged clearance plus actual sampled displacement since that query (plus numerical guard). Otherwise the actual BVH is queried again, including points marked negative. This reduces broad-phase work without changing the geometric safe-distance condition. Every arm has exactly 2,150,400 body sample visits (2240 samples × 8 passes × 120 steps). The cache is process-local and independently reset per arm; no collision candidates in the contact margin are skipped. This is not proof of true signed interior classification on every possible concave/inverted source face or continuous collision; independent real body sampling/triangle overlap remains mandatory.

Check **all 121 internal states per arm** for the true edge ratio limits [.92,1.08], all 25 authored output frames for the same original body vertex/edge midpoint/triangle centre penetration, unchanged pins, floor and actual body/other-layer triangle BVH overlaps; conservatively count nonadjacent triangle overlap of the cloth itself (not a full continuous self-collision solver). No shape rest redefinition. In addition, query the actual original nearest-cover test on the full original body-vertex/face-centre sample set (95,246), capture the original covered source sample subset (21,611) once, then retain that exact subset for 5 matching checkpoints with unchanged >.5 mm poke criterion and ≥95% retention. This is a **conservative body-coverage proxy for the same free hem strip**. Its spine-facing nearest-cover result is not identical to a real skin-triangle overlap, and is not the full undergarment ordered-pair production test; do not call its positive values confirmed tissue penetration. The 5-checkpoint proxy is not a continuous coverage proof.

## Actual 4-arm result (484 internal states, 100 authored frames)

| Mass / force | Internal min edge ratio | Internal max | <.92 internal edge-state count | >1.08 internal count | Body source proxy retained | Max proxy pokes | Result |
|---|---:|---:|---:|---:|---:|---:|---|
| uniform zero | .978591 | 1.028077 | 0 | 0 | 100% | 0 | bounded zero PASS |
| area zero | .977738 | 1.025526 | 0 | 0 | 100% | 0 | bounded zero PASS |
| uniform pulse | **.910805** | 1.070452 | **23** | 0 | 100% | **2373** | FAIL |
| area pulse | .936886 | **1.087556** | 0 | **25** | 100% | **1004** | FAIL |

Every authored frame in all arms: body vertex/edge/center penetration max 0/0/0; actual body triangle overlap max 0; other actual chiton/fold/belt/sandal triangle overlap max 0; nonadjacent cloth triangle overlap max 0; exact pinned cut boundary displacement 0; hem min positive .120185–.125504 m. The pulse arms made 1051 and 958 actual body-contact projections respectively (counts are projection activations across iterations, not distinct contact points); no external garment collider was activated in this strip. Uniform zero/area zero needed none. Therefore the comparison did exercise actual body contact under wind, but not a complete self-fold collision solver, moving knee collision, or upper/lower garment coupling.

Uniform pulse authored min/max .910805/1.070080, 5 authored under-limit states; area pulse authored min/max .942257/1.087556, 6 authored over-limit states. Area-weighting eliminates the sampled compression defect and reduces the maximum conservative proxy pokes by 1369 (57.69%), with fewer contact projections. But extension exceeds the original strict upper limit. **Neither material arm passes the entire pulse gate; do not adopt either.** The proxy's positive source-poke counts do not override the separately observed absence of actual body/garment triangle intersections. Both observations are retained.

Worst internal stretching edges:

| Arm | Source IDs / class | time | true rest L | true edge dual area and K_e | absolute stretch |
|---|---|---:|---:|---:|---:|
| uniform pulse | 229–269 / longitudinal rows 5,6 | .591667 s | 67.0757 mm | 2257.39 mm², 250.87 N/m | +4.7256 mm |
| area pulse | 198–199 / ring row 4 | .700000 s | 20.7185 mm | 467.16 mm², 544.15 N/m | +1.8140 mm |

The refined mass model shifts the worst relative extension to a much shorter ring edge despite its already greater area-based stiffness. A smaller absolute deformation is not grounds to relax a relative material gate. The preceding actual mesh audit shows ring edge lengths 10.765–159.401 mm versus longitudinal 67.065–69.008 mm; short-edge geometric anisotropy and coupled curvature/contact constraints remain plausible contributors. The uniform compressive worst edge ID was not captured, so do not invent it.

## Causal motion and actual projections

Both mass models had exactly 0 mm positional difference between their own zero and pulse arms before onset through .25 s. The relative forcing is physically direction-consistent in both tested strips after onset; both retain motion when airflow returns to zero. Selected hem RMS difference vs **its own matched zero**:

| Time | Uniform RMS / signed along wind | Area RMS / signed along wind |
|---|---:|---:|
| 0, .25 s | 0 / 0 mm | 0 / 0 mm |
| .5 s | 24.879 / +20.762 mm | 26.613 / +21.198 mm |
| .75 s | 102.247 / +69.207 mm | 97.197 / +67.560 mm |
| 1.0 s | 83.768 / +31.722 mm | 66.495 / +26.469 mm |

Area mass reduced residual hem RMS at 1.0 s about 20.6%. The no-wind area vs uniform hem mean displacement at t=1 is 8.18 vs 11.25 mm; mass can change the gravity-only transient because it changes constraint weighting, not merely wind acceleration. The area vs uniform wind hem RMS differences at t=.25/.5/.75/1 are 7.37/15.25/22.53/32.77 mm; the zero-arm differences are 7.37/15.90/17.65/14.32 mm, separating the effect of mass-only gravity settling from the later wind transient. No independent full replay or longer free decay was measured. Neither a causal displacement curve nor retained motion proves natural aesthetic quality or production gait/route response.

24 actual cloth-only CPU projection views (4 arms × 3 times × front/side) generated in private memory, montage 800×1056×3 PNG SHA-256 `b4c842f72964c1549783cfde7302813e8ea510387506bed3523a430bbd37d486`. Initial views match across all arms, later views differ. Read-only geometry/image output not stored and no direct aesthetic visual inspection. Optional authorized private-local image supports later review. Fixed 400-vertex topology and source identity retained; no exported actual model or derived array.

The four runs took about 58.7/49.1/64.5/64.1 s including independent checks and varying machine load; not an isolated timing benchmark. Exact BVH vs certified skip counts (of 2,150,400 body sample visits per arm):
- zero both: 2240 / 2,148,160.
- uniform pulse: 4805 / 2,145,595.
- area pulse: 5090 / 2,145,310.
Cache skipping does not change geometry, material or acceptance conditions.

## Decision / next method

**NO-GO for adoption** but a directly supported root-cause result. Same physical cloth, same model, same pressure and total mass, changing only the vertex distribution causes measurable differences: area-mass improves compression, conservative coverage observations and residual response, but moves the remaining strain violation to short ring extension. Direct acceleration disparity under uniform load is proved on actual rest, not inferred from Blender settings. The trial does **not** attribute all earlier native Blender failures to mass, because it is a different solver/law and native mass controls are different.

Do not continue brute-force step counts, weaken the [.92,1.08] bounds, stretch the rest, change the physical face/coverage, move fixed supports, or certify a selected snapshot. The next meaningful design must combine area-consistent mass and material energy, geometric curvature/bending and coupled contact/strain constraints with actual short-edge conditioning. Material parameters are provisional; independent physical textile calibration or a truly audited material discretization remains needed. Once a fixed static full-garment contact case passes, move actual knee/upper garment collision and support trajectories on the same canonical authored clock; relative airflow should follow real route/body motion and actual wind, not camera or phase. Both production Python/TS parity and authentic full outfit layer/coverage/movement gates remain required. No full route trial here.

## Reproduction

Run in the existing fixed lab with official assets, no new dependency. Installed Blender is used only for exact triangle BVH and embedded NumPy, no disk cloth bake. This source retains the executed numerical comparison, the additional scalar worst-edge compliance/absolute-stretch audit was independently measured from the same original rest; cache visit-count assertion describes the recorded exact totals. The optional PNG write was not executed in read-only environment; no filesystem write workaround. No CI or production changes.

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  blender -b --factory-startup --offline-mode --threads 1 \
    --python tools/diagnose_xpbd_area_mass.py
```

Optional authorized local-only output: append `-- --local-render-dir /private/local/xpbd-area-reference`, a pre-existing private (0700) directory outside checkout. Exclusive 0600 diagnostic PNG creation; never export actual coordinates, the model, or private render without permission.
