# Conditional material station DP, isolated diagnostic

This candidate extends the previously recorded [bounded-search NO-GO](chiton-ring-reallocation-real-evidence-20261225.md), not by changing material length or clearance, but by replacing fixed cumulative material fraction on the target polygon only for rows with no local options.

Use the same cached actual .55 s section hull, support halfplanes and perimeter scale set; no raw data is committed. Polygon corners are exact stations plus samples at most 3 mm apart. For each material ID, allow strictly increasing stations around exactly one revolution, including the closing edge. A transition must satisfy its *original* 3D edge length ratio .92–1.08 (with original per-vertex Y) and convex hull's minimum inward signed planar distance at least 8 mm. Arc advance bounded to twice each edge's maximum length and 40 initial phases per perimeter scale; smallest original-pre XZ displacement path per selected start, exact final verification, deterministic ties. These limits are explicitly a finite search, not a proof of material infeasibility. No modifications to existing accepted waist rows, rest coordinates, topology, Y, longitudinal/shear link gates or thresholds.

If local candidates exist in every row, the unchanged adjacent material-link DP must still pass. Only a fully passing **conditional** path can proceed to true body vertex/triangle/interior checks, original waist, all-layer collision, hem/coverage, real image and actual-time motion verification. As before, no production integration or lag claim. Cache identity must match source geometry: pack changes such as morph-aware bind require fresh independent full/pre validation and derived cache.

Local-only invocation, from an isolated source checkout, no output file:
```sh
PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -p no:cacheprovider tests/diagnose_chiton_ring_stations_math.py -q -s
PYTHONDONTWRITEBYTECODE=1 python -B tools/diagnose_chiton_ring_reallocation.py --local-only --station-dp --cache /local/private/chiton-pose-envelope-v1.npz --time .55
```

No new dependencies. Actual station search and new tests not yet executed at first candidate save.
