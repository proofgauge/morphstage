# Current-morph two-panel sewn upper dressing seed: HOLD

2026-12-25 JST. Research successor to [7726d74e](https://github.com/proofgauge/morphstage/commit/7726d74e0bfe8ea8a4aaf131f5a7653dbee759ec), revisiting the [09606f35 genuine planar whole-chiton pattern](https://github.com/proofgauge/morphstage/commit/09606f35) on the current evaluated body. This is **one static geometric dressing seed**, not body-source shell extraction or offset tuning, not an attractive garment, not a real textile material model, not adoption. Existing validated same-walk-rest lower initialization retained in full. No main/runtime edit.

## Primary construction reference and actual body dimensions

[Harold Koda, Met Costume Institute, *The Chiton, Peplos, and Himation in Modern Dress* (2003)](https://www.metmuseum.org/essays/the-chiton-peplos-and-himation-in-modern-dress), checked 2026-12-25 JST: the common documented two-rectangle chiton has joined side edges and fastened portions of the upper edges, leaving head and arm openings. Historical variants exist; no unique ancient cut or garment size is presumed. Prior 09606 study's Fitzwilliam/Kadoglou references distinguish fastening and fullness; the new candidate follows the two rectangular sheets and upper-edge joins, not the other side-armhole variant or a peplos overfold. Every new numerical dimension below is ours, derived from this authorized current body geometry, the existing diagnostic clearances and geometric construction; not artifact measurements or measured historic cloth.

Actual authorized GNM (source SHA verified, 37,105 vertices, 63,496 true skin triangles) in the same old compatible runtime, Blender 4.3.2 CPU. Current `studio_turntable` body morphs and actual authored `idle` .36 setup, not merely the neutral weight geometry. Matched posed skin and joints; compare old neutral skin + neutral bind joints independently. Eight sampled upper-arm cross sections along their actual arm/elbow bone axis in each pose, dominant-joint-classified skin. Twenty-seven trunk transverse cuts using matching trunk joints; actual head projected skin convex hull, not a generic mannequin. No raw model arrays exported.

| Dimension | Old neutral design source | Current actual morphed idle |
|---|---:|---:|
| Arm-span-derived panel width (bone measure) | .868380 m | .868380 m |
| Bone shoulder span | .351577 m | .351577 m |
| Left upper arm sampled max girth | .291707 m | .383341 m |
| Right upper arm sampled max girth | .294357 m | .382497 m |
| Projected head convex perimeter | .602462 m | .635488 m |
| Head projected width/depth | .182775/.215308 m | .188806/.225823 m |
| Maximum sampled trunk convex perimeter | 1.045707 m | 1.297642 m |

Left and right arm girths grow approximately 31.4% and 29.9%; trunk grows 24.1%, head perimeter grows 5.5%. Unchanged bone lengths do **not** mean unchanged skin or fabric fit. The prior neutral panel formula with 25mm shoulder joins, applied to current amounts, gives desired neck loop .725754m, arm loop .455503m. Its current sampled-arm perimeter margin is .072163m instead of the old neutral .177657m. These are still only perimeter measures: no rigorous head passage, forearm/hand passage, actual circumferential fit, body collision or drape follows.

The existing 400-band same-walk-rest setup fitted to the actual idle cut anchors remains geometrically and materially clear (old finite skin/other layer pairs zero, source ratio .946422–1.064926 edges, .946332–1.064877 individual face areas, total ratio 1.000018734, all 40 pins exact). Preserve the **entire** previously tested connected 520-vertex source lower geometry, including retained upper material rows. Max actual y of this lower piece is .943267226m. Set this experiment's upper lower-cut plane at .949287226m (6.02mm above the retained lower maximum). This is a **numerical split garment boundary for independent static testing**, not a historical two-piece claim, not a joined whole dress or coverage proof. It deliberately separates the two geometric experiments; seam assembly and actual waist coverage must be established separately.

## One deterministic sewn flat pattern and dressing seed

Derive a symmetric circumscribed convex polygon for each proposed opening from actual cross-section projections: 16 fixed direction supporting lines contain the projected sampled points plus an 8.02mm geometric padding (existing 8mm body and twice the existing 0.01mm uncertainty band, not fabric thickness). Neck envelope from head projection centered on actual neck joint. Arm envelopes from the union of the eight measured upper-arm transverse sections, placed at the 30% position along the corresponding actual upper-arm axis. These section envelopes are necessary geometry screens/conservative sampled offsets, not a continuous proof of a hand, head or torso passing through a real sewn opening. At the top, opposite polygon half-arcs give equal material path lengths for the two panels. Distinct front/back paths from actual outer arm points through shared short-or-long-by-measurement shoulder seam paths, then around neck and opposite arm. Candidate shoulder join geometry passes over the actual maximum local shoulder/upper-arm height; it is an unverified geometric route choice, **not** an actual sewing reconstruction or claimed ideal route. Define two real equal rectangular 2D material sheets from these sewn/arclength curves; use the old lower cut as an independent collider, not a cloth bone anchor.

The upper cut's new bottom polygon is a conservative projected trunk cut at the declared split height, scaled once to the exact (2W) material boundary length. Both top and bottom sampled path corners are retained in a common material-x grid (uniform maximum 35mm step plus actual boundary arclength breakpoints); material-y uses an even uniform grid along H (35mm target maximum). H is the greater of measured upper height budget (neck to split + prior authored 85mm allowance) and the maximum actual corresponding upper/lower column chord length. In 3D one analytic two-segment outward crease is constructed per vertical column so the column arc is H, with common side seam paths. This single ruled/creased loft is a numerical seed, no solver, springs, gravity, pins, extra fabric properties or motion. It does not enforce the other metric directions by construction, so actual true horizontal/diagonal edges and material triangle areas are independent mandatory gates. Upper seams welded only at identical corresponding material arclength samples; no floating world-space pins and no material length resets to the proposed 3D shape.

### Exact proposed geometry and declared design defect

| Candidate quantity | Value |
|---|---:|
| Equal panel width W | 2.143562 m (old bone-based .868380 m) |
| Equal upper panel height H | .904577 m (prior upper budget .537941 m) |
| Upper-only two-panel material area | 3.878034 m² (previous neutral full-length reference 2.34253 m²) |
| Neck loop | .987845 m |
| Arm loops | .632669, .635899 m |
| Shared shoulder seam lengths | .509962, .505393 m (old authored join .025 m) |
| Upper cut bottom loop | 4.287124 m |
| Minimum circumscribed bottom envelope | 1.322432 m; scale 3.241847× |
| Source unsewn/sewn vertices | 6,750 / 6,654 |
| Original planar material triangles | 12,896 |
| Boundary topology | connected oriented 4 loops, Euler −2 |
| Side / shoulder matched material sewing pairs | 54 / 42 |
| Max pre-weld seam-position disagreement | 2.22e−16 m |
| Max difference of lengths on matched material edges | 0 |
| Material edge lower length observed | .464861 mm |

Four loop lengths are independently integrated from actual planar edge lengths and match the generated neck, both arm, and separate waist-cut curves. All nonboundary edges have two opposing directed incidences and boundary vertices have degree two; one source-connected chart. This is a real mathematical sewing topology rather than the prior measured annulus-like body shell. The upper cut's fourth loop is a future material connection boundary, not a hem asserted to be a historic separate blouse. **But its dimensions are obviously excessive.** Our centrally symmetric envelope centered about actual neck joint and expansive shoulder route choices are not anatomically efficient dress construction. Width and height were derived before any trial shape, not tuned to hide results; their oversizing is a design failure in itself, not claimed historical allowance or visual improvement. The triangle count follows the single predetermined mesh rule and expanded curves, not a comparison to claim higher detail or to hide gaps.

## Actual static geometry result: fail

All true rest edges including diagonals measured in original planar metres prior to welding, individual face areas from original 2D material, and total material area retained as reference throughout. No source shape or rest reset. Actual stored float32 geometry still violates them:

| Gate | Measured candidate |
|---|---:|
| True edge ratios min/max | .226731 / 5.759747 |
| True edges outside [0.92,1.08] | 8,004 |
| Face area ratios min/max | .016232 / 5.751900 |
| Faces outside [0.92,1.08] | 9,870 |
| Total area ratio (±.001 unchanged) | .876511699 |
| Degenerate output faces at numerical threshold | 0 |

The vertical crease design preserves the column arc analytically, but the divergent top/bottom paths cause severe horizontal, diagonal and local-area compression/extension. This is **not** material preservation. Exact sewing does not fix these geometrical metric defects.

Full actual finite skin and retained real other garment pair audit at the static candidate, body 8mm / different layers 6mm and original 0.01mm uncertainty band unchanged:
- Actual complete skin: 42,339 finite candidates, **1,250 strict crossings and 14,393 bad clearance or threshold-band pairs** (14,340 deficits +53 bands). No claim of outside/clear dress state.
- Complete prior lower, belt, sandals left and right: zero finite candidates/deficits in the separated configuration. The lower fitted state was not altered or connected; this doesn't certify a subsequent full joined dress or waist coverage. Old invalid upper shell is the replaced comparator, not a phantom obstacle for the new candidate.
- Complete upper self-contact swept/static candidate set 109,568, beyond the predetermined 50,000-pair finite diagnostic budget. **HOLD, not tested clear.** No narrowing to favorable subfaces, no loosening self criteria and no false statement that there are no self-crossings.

Old source-derived complete upper contact defects are not fixed by this inadmissible replacement candidate. Signed supplemental checks are not needed on already failed geometry and were not run for this seed. No rendered images, no visual grade, no coverage claim, no animation, no wind. The entire actual run completed in 94.63 seconds after the measured preparation fixture was available, within the fixed external timeout; shared CPU elapsed not performance benchmark. Existing lower material/geometric clearance remains as before. One candidate only, no geometry parameter sweep.

## Three largest remaining faults / next research boundary

1. **Anatomical opening placement and seam routing are wrong.** The current conservative symmetric head-pass envelope is not the worn neck opening; the arm hole planes and inflated contour plus over-shoulder route give ~0.5m shoulder seam length each, unacceptably inflated for this proposed historical cut. Need separate a measured head-entry aperture/fastening procedure from actual worn neck-loop geometry and construct a physically located short shoulder joining path around actual shoulder surface with independent finite checks. Refine the anatomical opening geometry before inflating sheet width. Do not turn the measured inflated seam length into a history claim.
2. **Material metric fails independently of seams.** A true rectangular width/height and exact upper/side welds are necessary only. The divergent loft and crease with differing top/bottom cross sections fail both horizontal/diagonal in-plane rest limits and actual total area dramatically. Next geometry should respect actual intrinsic material length/area during dressing, not merely preserve vertical arc or increase mesh count. No Drape/Hold/Acceptance from boundary loops alone.
3. **Actual finite skin intersects heavily and self topology not finished.** Valid static openings/shoulder passage and the full upper garment must be demonstrated before any dynamic or visual work; the prior lower remains separate and safe in its own measured scope only. A full cloth pattern needs a valid seam continuation to the lower, physically valid support/contact and audited whole skin coverage, not artificial separated plates.

The previous research using a source shell cannot be salvaged by another arbitrary push (7726d74e); this alternative shows the true sewn topology while falsifying one specific overly conservative dressing geometry. It does not prove the intended historical class of two-panel garments cannot be dressed. Do not optimize this enormous loft's offsets or claim success based on exact seam topology. A better shaped launch must come from the actual matched wearable openings and material chart; verify local opening placement first and only then construct remaining surfaces. No guessed material properties, new dependencies or costs.

## Reproduce

Use exact compatible old runtime and authorized genuine GNM pack, supplied research script from this branch. It verifies relevant source and asset hashes, runs entirely offline. Actual read-only environment loaded exact source bytes in memory. One bounded geometry run, CPU only:
```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 timeout 160 blender -b --factory-startup --offline-mode --threads 1 --python <candidate-checkout>/tools/probe_morphed_two_panel_upper_dressing.py
```
For quick measurement-only verification, `tools/probe_morphed_chiton_dimensions.py` on the same authorized setup. Aggregate numerical record `docs/qa/morphed-two-panel-upper-dressing-20261225.json`. No body/source coordinate arrays, images, protected model files or source identities published. No original geometry or production code modified.
