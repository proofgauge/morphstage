# CPU contact audit experiment — HOLD pending exact comparison

This branch only changes the experimental storage-precision contact inspector's
inner loop: it does not allocate unused push vectors for every strand, nor
convert the returned triangle normals to NumPy arrays when reporting contact
counts. The actual Blender BVH, point/segment queries, signed gap, root
anchoring exception, local radius samples, same float32-storage path
acceptance, route solver, whole-strand final checks and existing guide/all
control-point proxy checks remain. No renderer or default setting changes.

**Acceptance pending:** measured baseline on the actual new coverage pool
(official head/face-calibrated GNM, 120,000 strands, .035m athletic t=0)
passed all gates. In a profiled real run it took 215.33 process CPU seconds:
triangle BVH setup 0.063s, proxy setup 0.046s, initial full point/ray/radius
scan 132.08s, route search for only 69 bad strands 76.84s, final recheck/proxy/
shape guard 0.79s. A cloud connection reset interrupted collection of the
optimized comparison. Re-run both on identical input and require byte-exact
corrected positions/radii and all count/guard statistics before calling
the change equivalent.

There is no proof for reuse of danger rows across different actual poses.
A same-input exact sparse replay experiment is separate. Full continuity,
long hair and artistic quality limitations from the parent branch remain.

After reconnecting the cloud, the exact baseline was repeated with the same
source and new sampling. All 120,000 passed. Input SHA-256 over contiguous
actual body, indices, root-face mapping, barycentric, original points and
radii (in that order):
`ef0003e924371c2266a6785d7c404450a35d97c1ad5d79d665b19c36da2ec065`.
Corrected points then radii SHA-256:
`269dffb3c8cc224370b06466c23fe53e180267fc20c603118ac4f9e3cf2c82f9`.
Repeated baseline profile 189.17 CPU seconds / 241.21 elapsed; initial scan
114.09 CPU seconds, route 69.17, triangle setup .257, proxy setup .217,
final check .863. The optimized same-process comparison is still pending.
