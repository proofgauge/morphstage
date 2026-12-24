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
