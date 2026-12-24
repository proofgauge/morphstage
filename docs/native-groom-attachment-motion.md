# Real native scalp + eyebrow + beard + moustache moving-root attachment audit

**Sampled lifecycle/root attachment PASS; physical HOLD retained, no visual or between-frame certificate.** Exact research parent `e07c5e9b7a7714210ec0811decc5cc276972f675` (PR18 head `34852fe00aba4349f7dcf2271cda7858a62fae16`), 2026-12-25 JST. No new geometry, no altered root, no new contact exemption, no main/PR18 change. Rejected eyebrow distribution branch is not imported.

The user observed apparent hair detachment partway along a strand and wants human-like hair/beard under movement. Distinguish material root attachment, native evaluated update, connected shaft geometry, temporal shape variation, and actual skin contact. This is the first simultaneous measured scalp/facial moving condition for the shared evaluated-position lifecycle candidate, not a new hair physics solver.

## Exact actual condition and instrumentation

Actual GNM source pack body.bin SHA256 `562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf`, verified matching all 21 official face groups against local official weights. Current exact PR18 actor path and the released research shared native refresh (52 unchanged source/schema/preset blobs verified), not the separate formal eye-aware source and not the ear migration. Athletic preset actual walk_cycle, four consecutive 24fps instants 0, 1/24, 2/24, 3/24 s, same actor and source, scalp short_textured 35mm density .5, independent face full-density brows8/jaw25/moustache15mm, unchanged colors, no legacy cards. Existing actual body evaluator provides distinct body frames and wind vector at each instant. One real `GnmScene._sync_scalp` and `_sync_face` lifecycle (no surrogate renderer/binding) simultaneously creates/updates all 67,342 native curves.

All canonical roots directly computed from same posed source triangle+barycentric material coordinates; actual native85 root vs those canonical points and direct-authored first control read back for **all 67,342 roots at each frame (269,368 root frame measurements)**. Same IDs, source triangles, material barycentric, radii, live Object/Curves/material/modifier/group and binding identities; full actual native radius bit hashes constant. Motion-follow residual is the difference of actual root displacement and canonical root displacement; comparison to 1µm comes from the sum bound on two 0.5µm canonical root errors, not new acceptance relaxation.

Fixed trace sample by area-ID rank plus cap edge rank, selected from the immutable binding before later frames; 126 scalp, 43 brows, 54 jaw, 44 moustache = 267. Per frame complete real native evaluation before sample selection, then compare each sample actual85 to independent initial-creation plain native same-frame authored-oracle data, not replacing any live actor data. Temporary diagnostic oracle removed. All sample actual p85 and radius bits observed, 90,780 point/radius frame comparisons. Curve step lengths and arc measured, same region shader colors. Source triangle local orthonormal axes and true root subtract rigid material frame movement, leaving shape variation including actual pose deformation, wind and algorithmic effects; this is not a material dynamic simulation. Scalp actual guide correction count and divergence flag measured transparently from original unmodified `build_scalp_rest_comb` return.

## Real lifecycle and movement measurements — exit 0

| region | roots per frame | max root canonical error (µm) | max root follow residual (µm) | max world root step (mm) | max sampled local shaft step (mm) | adjacent arc ratio range |
|---|---:|---:|---:|---:|---:|---:|
| scalp | 60,000 | 0.200844 | 0.337668 | 55.226 | 0.719011 | 0.991808–1.008259 |
| brows | 761 | 0.203193 | 0.280125 | 54.178 | 0.000778 | 0.999966–1.000028 |
| jaw | 6,022 | 0.196876 | 0.300568 | 54.741 | 0.228584 | 0.999966–1.000105 |
| moustache | 559 | 0.170087 | 0.263938 | 53.565 | 0.199828 | 0.999937–1.000013 |

All existing reference/local scalp, ocular and oral control/centerline gates return normally at all four frames. All full actual root knot mismatches, canonical root-bound violations, sampled actual native fresh-oracle differences, sample collapsed segments, sample control discrepancies, full radius hash changes and identity/binding changes are zero. After final cleanup native resource counts return from active to initial (4 objects, 0 Curves, 2 materials, 0 node groups). Native source/binding and renderer representation unchanged. No positional root departure or disconnected sampled native shaft observed in readback; no image/view comparison is made and hidden temporal behavior may exist between frames; only 60k scalp, not full 120k. Root canonical correspondence within tolerance is also *not* strict exact source-plane incidence.

All observed sampled scalp divergence flags (46 trace rows) are constant in all frames; child-projected count 2 in all frames, guide repair 0. Largest scalp shape change is ID7538 at evaluated endpoint 84: approximately 0.719000 and 0.719010mm in consecutive transitions, with scalp arc extreme +0.8% then −0.8%; later ID39213 endpoint at 0.535164mm. The matched magnitudes suggest a possible tip transition, not yet a verified direction reversal or cause. A targeted actual guide/child correction diagnosis can inspect those two IDs rather than repeat 60k processing. Facial maxima are at or near tips, not evidence of a shaft break.

## Actual skin contact is still not solved

Separate predeclared subset of the trace samples: 10 scalp, 11 brows, 10 jaw, 12 moustache = 43 per frame. All 172 strand-frame combinations use the exact established continuous finite geometry helper (blob `4b272f24a605e60a6f8e691731872c7104748476`), exact dense explicit POLY readback solely as diagnostic of the actual evaluated tessellation, not substituted renderer output. No root hole model, no larger exemption, exact original 2r boundary, same exact source-plane/root-status/canonical source and radius tests. Actual posed skin with conservative union cull using the existing 24mm+radius/numeric search radius; cornea/oral actual full mesh with no root exemption. Four actual poses measured independently, not a swept-time or mathematically continuous Catmull certificate.

| region | strand-frame strict HOLD | definite radius-contact rows | definite skin spans | contacts beyond 1mm along curve | strict root HOLD rows |
|---|---:|---:|---:|---:|---:|
| scalp | 39/40 | 36 | 36 | 0 | 23 |
| brows | 44/44 | 44 | 160 | 0 | 13 |
| jaw | 40/40 | 40 | 84 | 0 | 24 |
| moustache | 48/48 | 48 | 154 | 0 | 19 |

**171/172 strict sample-frame HOLD**, 168 definite radius-contact rows, 434 definite spans (all proximal <1mm), zero uncertain radius spans, two sampled centerline intersection rows across brow/jaw, no new extra cornea/oral finite surface hits (14,448 spans clear on each actual auxiliary surface). Root status/exact source geometry uncertainty is retained even though actual material root positional correspondence is good. No evidence in the strict sampled frame tessellation of a *midshaft* skin hit (>1mm along curve), no proof all hair is naturally attached/clear. No between-frame or full120k claim. These physical results are present despite the old renderer's 8-control proxy success. Existing holds on alternate topologies and formal face mean .10m remain; no transfer of a prior positive result. This clarifies why apparent root tracking success must not be mistaken for real anatomical contact success.

## Reproduce

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_groom_attachment_motion.py -- FORMAL_PACK OFFICIAL_LOCAL_WEIGHTS
```

Actual Blender 4.3.2 CPU1 exit 0, in read-only authorized environment via source-equivalent in-memory modules, exact parent source hashes; fixed trace/strict ID lists, body frame digests, aggregate and scalar per-row witnesses in `docs/native-groom-attachment-motion-results.json`. No downloaded or committed official asset, paid package, rendered image or regenerated production state. No new groom change yet: same roots, radii, physics, source algorithm and strict contact contract.
