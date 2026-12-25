# Exact 150-mode oral-expression nullspace necessity (HOLD)

25 December 2026 JST. Source-only mathematical diagnostic after [actual legacy smile contact and direction failure](https://github.com/proofgauge/morphstage/tree/2a305fab3d78117654db235d7e3e1b5fe88360b4). Same exact main b33712c8facedd6fec6c865a086f899a95612d4a, same source, same actor and same four source mouth-rim corner probes. Preserve the official eye, eyelid/orbital regions, forehead, hard teeth, and all other non-target geometry exactly. No arbitrary regional basis masking, coefficients, new mesh, expression candidate, rendering or runtime changes. No user or source data uploaded. Existing NumPy/SciPy only, no installation or cost; measured diagnostic 2.129 seconds, total research/review a few minutes.

## Necessary clinical direction, not a maximum-amplitude fit

Primary Schutte et al. [2023, 328 subjects, closed smile, adult group Table 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC9911205/pdf/#page=1) read 2026-12-25: the two adult group means for cheilion components have positive outward (~4.6–4.9 mm), upward (~4.6–5.7 mm), and dorsal (~3.9–5.2 mm) directions in maximum closed-smile acquisition. These are a direction rationale, not a required displacement of this mild synthetic expression. [Primary Hsu et al. 2014 dynamic facial strain](https://pubmed.ncbi.nlm.nih.gov/25426394/) also motivates later measurement of real soft-tissue movements instead of a uniform stretch. The mapped source corner probes are the same upper/lower oral-opening rim endpoints (IDs 30567, 23995, 30608, 24043) from the prior study; they are topology-derived proxies, not clinician-marked cheilion. We require just a strict sign in all 12 outward/up/back components, not empirical intensity or donor geometry.

Official raw GNM Body 4.0 [revision 69a73d4](https://github.com/google/gnm/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781), SHA256 262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353. Exact actual body pack SHA256 5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7. Exact validated actor base vertex array SHA256 23af18dfc4d1536fd2f43637fc98df574e78aebf4305c34652d208ac157345a0. Select **all** 150 source regional modes lower_face_region_000 through lower_face_region_149 (IEEE binary32, shape 150×37105×3); no assumption of semantic smile labels, other eye modes, or decoder calibration. Previous externally visible old smile .2 fails directional, dental and oral contact conditions. A new coefficient vector would have to preserve all specified non-target source values exactly before any mesh/contact test.

## Formulation and exact certificate

Let c ∈ R^150 be an arbitrary linear combination of those existing original displacements. Each protected vertex coordinate gives one linear row of A, in metres. The necessary condition is A c = 0. C is the 12×150 matrix of four corner proxies projected onto signed outward, +Y up, -Z back, converted to mm; simultaneous positive direction requires C c > 0 componentwise. A positive direction requires nonzero c.

Protected constraints are audited separately, not inferred from an expression name:
- upper and lower hard teeth = official teeth flag intersected with respective upper/lower dental groups; eye/socket = original eye geometry and official eye_socket groups.
- conservative orbital-and-forehead source region includes left/right orbital and forehead groups; this extends optical/lid exclusion without relabeling those soft-tissue groups anatomically.
- critical union of these, plus a broad scope test for all non-target vertices. The allowed oral/perioral soft set is the union of official upper/lower lip regions, lips, mouth_sock, tongue, gums, cheeks, zygomatic, parotid, infraorbital, chin and nose, restricted to head and excluding critical and ears. This is a **generous scope audit**, not a new anatomically identified displacement/support mask. Any failure on a smaller already required set also excludes a solution with these extra constraints.

Compute numerical float64 SVD with declared machine-dependent tolerance max(rows, cols)×eps64×largest singular value, but never take a numerical tolerance null vector as exact.

Each original finite binary32 value is a dyadic rational; its denominator is a power of two. Map mantissa and exponent **exactly** into the field F_p, p=2147483647, a Mersenne prime. Power-of-two denominators are invertible mod p. Use QR pivoting only to select 150 candidate coordinate rows of the **original unchanged raw values** to form a square minor, then modular Gaussian elimination on the original float32 bits (not on floating QR values). A rank-150 minor mod p implies its rational determinant is nonzero, hence the original linear source matrix has exact column rank 150 over the reals. This is not a tolerance/near-singular graphics assertion. The code checks signed normal and subnormal conversion and modular rank for independent/dependent synthetic matrices. No actual coefficients or source values are stored or sent; only witness hashes and aggregate rank results.

## Exact source results

| independently protected block | protected vertices | nonzero coordinate rows | float64 rank | modular rank lower bound | smallest singular value (mm / coefficient norm) |
| --- | ---: | ---: | ---: | ---: | ---: |
| upper hard teeth | 934 | 0 | 0 | 0 | zero |
| lower hard teeth | 934 | 2802 | 150 | 150 | 2.38022e-9 |
| both hard teeth | 1868 | 2802 | 150 | 150 | 2.38022e-9 |
| eyes and eye sockets | 2150 | 0 | 0 | 0 | zero |
| orbital and forehead | 1707 | 1140 | 150 | 150 | .00126742 |
| critical union | 5565 | 3942 | 150 | 150 | .00149294 |
| all non-target | 32159 | 8095 | 150 | 150 | .02081739 |

Allowed oral-soft source scope 4946 vertices. Numeric SVD rank and the exact modular certificate both show **zero nullity** on each of the very different required lower-hard-teeth and orbital+forehead blocks. All 150 modes have exactly zero influence on upper-hard-teeth and eye/socket group coordinates, which does not rescue the other independent constraints.

Numerical stability: lower hard teeth alone smallest singular value 2.38e-9 mm, numerical tolerance 8.885e-11 mm, ratio ~26.79; the near-singularity makes floating-only proof especially inappropriate, but exact modular rank 150 proves mathematical nonzero. Orbital+forehead alone has tolerance 1.587e-12 mm, stability ratio ~7.99e8. The critical and all-non-target unions have stability ratios ~1.194e7 and ~7.888e7. Reported condition numbers lower hard teeth very large; critical ~95,660, orbital+forehead ~4,945, all non-target ~7,053. This is an exact **linear source-space** result, not a certification about finite floating-point rounding effects in an alternative runtime representation. Merely rounding tiny non-target movement away or accepting an approximate null is not the requested exact source preservation.

Exact raw float32 witness minor hashes:
* lower-hard-teeth (and both): db32fa3043da9065e0d3d4e873a5f8606e8e0cd8b5bbdb7443c168137f9220da;
* orbital+forehead: 485b77f1b53b9487d8fd49ac185390001c2a2e455ad772348224f693aa382229;
* critical union: 47ac59d5eb3548e79f1e0cbb7d5d5bfbcafcbf695b5da8b138d8b769dc3b4e54; coordinate row selection hash 86dd2c572b1762275567393429d98cbb95c5c6879198a1509ecfd69f65c055c0;
* all non-target: 5778e95b04cb5b88f0eda178c1b852960c70da6fa5a7f121506b649ab342aa88; coordinate row selection hash 2af5f9afd4e03a652a8a18dcdc4a2b661c8194c1c8a36e6ebfe829abccaffbdd.

Each witness was 150×150 rank 150 mod p. Pivot selection may differ in other numerical library implementations; rerun exact modular elimination on the actual selected raw witness. Same rank certificate from another valid minor is equally acceptable, not an opportunity to alter source bytes.

The unconstrained mouth direction C matrix has numerical rank 12, and the least-squares solution of C c = all-ones in arbitrary unit direction normalization gives positive values in all 12 components with 2.11e-15 mm maximum algebraic residual. This is a feasibility **diagnostic** only, not a saved/applied/rendered coefficient vector. It moves protected coordinate vectors by L2 norm 25.31 mm (critical) / 26.17 mm (all non-target) in that particular unit-direction diagnostic. No GNM coefficient values or deformation geometry stored/exported. The signs are expressive if exact protected conditions are ignored.

For any hypothetical c satisfying all 12 C c >= gamma > 0 in mm, the operator norm relations give ||A c||₂ >= s_min(A) sqrt(12) gamma / ||C||₂. Numerical diagnostic lower bounds on protected coordinate L2 per arbitrary gamma=1 mm are .0003616 mm (critical) and .0050421 mm (all non-target). These are not an optimum, actual per-vertex motion, aesthetic tolerance, calibration, or new expression amplitude; the nonzero exact rank result is the decisive incompatibility. 

## Decision and remaining conditions

**HOLD.** Since even the critical protected subset has exact rank 150, its exact nullspace is {0}. That c produces no mouth direction. Therefore no existing pure lower-face 150-mode combination can satisfy all required exact source protections and a nonzero oral direction simultaneously. More coefficients within the same family, numerical near-null projection, coefficient sign changes, scaling down a nonzero c, or hiding non-target changes with float32 rounding do not establish the desired contract. There is no geometry candidate to test, no fresh rendering and no accepted change.

Remaining faults: (1) the raw official lower-face PCA family moves required protected geometry for any nonzero source displacement, independently of how close some singular values are to zero; (2) the already observed raw neutral mouth-lip intersections and 148 legacy-style new hard-teeth crossing pairs require a physically identifiable lip/jaw/teeth surface model beyond a PCA mixture; (3) real mild facial dynamics and measured a priori support cannot be inferred from the regional coordinate labels or published maximum smile direction. A separate anatomical, localized source-conforming soft-tissue motion contract with explicit hard-jaw/lip constraints is required before resuming candidate generation. Do not simply crop/deform old source or alter eyes/forehead to force a pleasant image. Main unchanged and prior work retained.

## Reproduce (offline exact local source)

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/diagnose_oral_basis_nullspace.py --weights W --asset-dir A --render-base B
```

Actual NumPy 2.3.5, SciPy 1.17.0, both already installed. Base B is the previous locally authorized fixed portrait NPZ, no source redistribution. The executable does no network access, does not instantiate geometry or write assets, and emits only rank and norm aggregates. See earlier mouth/source branches for prior base and raw weight preparation.
