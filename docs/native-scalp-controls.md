# Experimental native scalp controls (opt-in)

Legacy scenes and their default visible card-hair path remain the same. Native
scalp hair is an explicit experimental choice, not a default quality
upgrade or a claim of production motion readiness. Facial native controls
are not included in this isolated scalp integration; existing beard and eye
settings are untouched.

Character and inherited cast fields:

- `hair_detail`: `legacy` (default) or `native_strands`.
- `hair_present`: boolean, defaults true. Set false to remove scalp hair.
- `hair_density`: existing authored 0–1. The existing .45 minimum density is
  preserved for visible hair. Density zero is not absence. At full detail
  density 1 requests 120,000 native independent hair strands; 0 requests
  54,000; 0.5 requests 60,000, all with eight control points per strand.
- `hair_length_m`: optional nominal .01–.30 metres, only available for
  native detail. Omitted uses the existing style's nominal length. Individual
  strand lengths vary with style and hairline. Explicit invalid/legacy length
  raises instead of being clamped or silently ignored.
- Existing `hair` style and `hair_color` remain available. A cast member that
  explicitly overrides native detail with legacy does not retain the
  inherited native-only length; explicit member length in legacy is invalid.

The Studio panel exposes presence, density, detail and length controls,
with actual visible preview object count and requested offline native count
separately. Native preview is a lightweight V2 surface-bound clump proxy,
including nominal length changes; no false claim that those clumps are the
120,000 offline curves, contact simulation, or final visual look. Legacy card
stride now responds to the existing density field in the Studio preview
with the original offline minimum and even rounding; default stride is
unchanged. Looks that previously hid scalp hair still hide it.

## Offline lifecycle and limitations

Native detail is accepted only with Cycles and PNG sequence or MP4 format.
It does not add hair to the existing body-only GLB or to FBX; Eevee is not
silently substituted. User scene color and length changes regenerate the
native curves from the **same final posed body** and stable barycentric root
binding. When density or asset changes, the owned surface is explicitly
replaced. When presence is disabled, the owned scalp object is removed; old
curve geometry is not left visible. Same-topology native updates use the
actual Blender Hair Curves position/radius API with exact point/offset
validation, not the mesh-coordinate update. Per actor `GnmScene.hair_diagnostics`
reports actual rendered native curve and control-point counts, nominal length,
and local proxy contact result; no fallback hair is rendered on failure.

The static genuine rest-comb proof passed at .035/.10/.30 m on the measured
athletic shape, and the actual .10 m matched idle close images improved the
gravity direction markedly while retaining visible ear-side style defects.
However, the first actual animated athletic walk build at t=0, .035 m,
density 0 (54,000 requested strands) **failed the strict local guide-contact
check** even with zero wind: 11 guide points on five frontal hairline roots,
worst local signed gap −3.573 mm. All 377,953 nearby native child control
points passed the local radius-gap criterion, minimum +0.0860 mm, but that
does not validate the intermediate guide curves. The integration deliberately
aborted rather than rendering stale or fallback hair. The subsequent isolated
[guide contact and control update repair](native-scalp-contact-repair.md)
has an actual four-step Blender control lifecycle proof for the fixed
athletic walk and retains the strict local gate. Real arbitrary poses,
actual triangle/finite-segment contact, self/body/cloth collision and dynamic
fixed-clock hair remain unaccepted. The numerical proxy is a local
nearest-vertex normal test, not an exact physical collision solver. This
candidate is therefore isolated and not a production replacement.

## Verification scope

Existing genuine shape tests, default/explicit controls and primary/cast
validation, pure native lifecycle test (orchestration mock), preview count and
length/root shape tests, and complete TypeScript type validation are included.
Native Blender actual curve creation/update and static portrait evidence were
established separately by the true-strand experiments; the stricter integrated
moving-frame gate above is a known blocker requiring correction and further
actual validation. Do not weaken the gate to claim successful movement.

No new dependency, official raw source/asset, workflow change or publication
is included. The optional semantic facial-mask exporter/loader extension is
an independent candidate, not a requirement for scalp-only controls.
