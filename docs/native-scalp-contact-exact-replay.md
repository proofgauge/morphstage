# Exact-input sparse contact proof replay — experimental

This is a separate opt-in internal helper, not connected to GnmScene or any
renderer, and does not change the source binding or contact algorithm.

One real full accepted storage-precision contact check is required before
issuing a proof. The original comb's all-control radius and guide/arc gates
also have to pass. The proof fingerprints the actual posed body, source
positions, actual triangle indices/skin/head masks, binding arrays, guide
paths and lengths, every original point/radius and checker version. It
retains only the exact native float32 replacement rows, not the entire
corrected groom. Replaying rechecks the old comb gate and requires an
identical byte fingerprint. The resulting full geometry is compared to
the previously verified output digest. A changed pose, strand, source,
radius, geometry or corrupted cache cannot be accepted by tolerance; run
the whole proof again. There is no external certificate file format,
untrusted deserialization or security claim for arbitrary external Python
objects. The in-process helper is only for trusted application-created
proofs.

The benefit is repeated render evaluation of exactly the same geometry
(e.g., another camera/material or re-render), after the expensive initial
proof. It does not make novel animation poses safe without their own full
contact check. It cannot accept the known HOLD long hair or replace the
unproven continuous finite-radius/body/cloth collision and visual gates.

Two synthetic local pytest-style tests passed with in-process module
injection: exact replay/changed pose/radius/old gate/output integrity and
failure to issue a proof for an unaccepted result. A genuine full-count
certificate/replay is still pending. No renderer, dependency, asset, CI or
main change.

## Actual new-pool certificate and replay

Real Blender 4.3.2, official restored/calibrated body.bin SHA
`4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295`,
new coverage sampling source blob `1252b498e9137e3ad2f519e4aff73f4fd60bc5d6`,
athletic walk t=0, .035m, full 120,000 native strands. The helper itself
ran the original all-control/guide gate and the full unchanged V5
storage-precision triangle/ray/local-radius sample proof. Accepted; 69
changed rows. Corrected points+radii contiguous SHA-256 is exactly the
previous real V5 baseline:
`269dffb3c8cc224370b06466c23fe53e180267fc20c603118ac4f9e3cf2c82f9`.

The internal certificate input SHA-256
`3edc992f2d7e62f5b2beffefa7df525d9510e8ba64d1829e2336b0cffcdb7d70`,
output SHA-256 `2ef4c753dc77af878e16a6d86c37d6b589ab8b17fe4690643269333cc2d83bd0`.
Sparse row and position payload is 6,900 bytes vs 15,360,000 bytes for
all native points+radii (0.04492%, excluding small metadata). Initial
proof + certificate 167.19 process CPU seconds / 186.53 elapsed.
Three actual same-input replays with copied posed-body arrays produced
byte-exact full positions and radii; 0.0480 / 0.0885 / 0.0293 process CPU
seconds. A changed actual head vertex by one float ULP, a changed radius
by one ULP, and a corrupted stored replacement point by one ULP each
were rejected (no fallback or stale geometry).

This saves repeated proof work only when the actual input is identical;
the first full proof cost is still required for each distinct pose/groom.
No persistent or external cache trust, commercial performance guarantee,
long-hair acceptance or renderer integration. Concurrent CPU load varies.
