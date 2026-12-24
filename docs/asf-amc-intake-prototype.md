# Bounded ASF/AMC intake prototype (synthetic checks only)

Independent candidate from accepted main `297284c99670184f82c954fe0f65f0e49b57b79e`.
It does not alter the scene, gait, route planner, UI, or any real-model
rendering. It is only an offline numeric table intake and lower-body
mapping-schema diagnostic. [Earlier source and retarget design / official
download HOLD](https://github.com/proofgauge/morphstage/blob/41645f06091a69a299880a1b8e08aea73797a2b3/docs/real-gait-retarget-source-design.md)
remains in its own separate branch; previous failed real GNM gait evaluations
remain unchanged.

## Source and supported subset

Official [CMU database](https://mocap.cs.cmu.edu/) terms allow research and
product uses, not direct resale of converted/source motion; retain CMU and
NSF EIA-0196217 acknowledgment. [Trial35-6](https://mocap.cs.cmu.edu/search.php?subjectnumber=35&trinum=6)
is catalogued as walk at 120 Hz. Its exact official
[35.asf](https://mocap.cs.cmu.edu/subjects/35/35.asf) and
[35_06.amc](https://mocap.cs.cmu.edu/subjects/35/35_06.amc)
links were confirmed, but the previous bounded HTTPS HEAD attempts returned
HTTP 503. Actual bytes, source sizes, source hashes, source bone axes and
source joint values are not known. **No motion source downloaded or imported.**
Do not use a mirror, infer an official source fixture, or execute source
files. The caller must establish rights, exact provenance and size before
passing original local bytes.

This independently written, standard-library Python parser implements a
deliberately narrow subset based on [CMU format/scale notes](https://mocap.cs.cmu.edu/info.php),
[official FAQ](https://mocap.cs.cmu.edu/faqs.php), [Acclaim line details](https://graphics.cs.cmu.edu/nsp/course/cs229/info/ACCLAIMdef.html)
and [Acclaim skeleton specification](https://graphics.cs.cmu.edu/nsp/course/cs229/info/Acclaim_Skeleton_Format.html):

- Explicit ASF 1.10 sections, positive mass unit, exactly .45 stored length
  scale, degrees, six unique root channels (including arbitrary declared
  order), XYZ-axis permutation declaration for each root/static bone basis.
  Direction, numeric native length, static axis offsets and limited
  rotational DOF order are preserved. Native length and AMC root-position
  value conversion use the documented CMU scale .0254/.45 metres.
  Static root offset remains separate from AMC root translation.
- Strict finite rotation limits and finite bounded numeric values; angular
  limits are descriptive and never clamp measured values. Rigid dummy bones
  may omit DOFs. Unique named joints/IDs; all non-root bones have one parent,
  connected acyclic hierarchy. No hidden treatment of vendor fields,
  translations/length DOFs, infinite limits, alternate ASF versions or
  non-degree units. The broader Acclaim specification admits variants
  that this prototype intentionally rejects. If the real CMU source uses
  an unsupported variant, diagnose that exact source rather than silently
  substituting a guessed value or loosening the parser.
- AMC explicitly fully specified and degree channels, consecutive positive
  frame IDs, complete unique animated-joint rows, exact per-joint channel
  count (order from ASF, not substituted by XYZ), caller-declared catalogue
  120 Hz, time measured from first frame ID. Joint-line order within a frame
  may vary, but canonical channel-table order is derived from ASF. Unknown
  header, unknown node, incomplete or duplicate frame, gaps, sparse AMC,
  malformed/nonfinite value and malformed limits are rejected.
- Raw bytes must be ASCII printable text plus LF/CRLF/tab. Original SHA-256
  and exact byte count are returned separately from normalized parsing.
  Each input at most 2,000,000 bytes, 100,000 lines, 4096 characters per
  line; 256 bones, 20,000 frames, 400,000 numerical AMC values. Absolute
  numeric magnitude bounded at 1e9. These are conservative intake safety
  limits, not physiological checks. Comments and documentation are data,
  never executable. No path lookup, imports from source, network,
  filesystem write, archives, or third-party dependency.
- All coordinates remain explicitly **ASF-native/unverified**. Axis order
  metadata is not a verified source-to-stage basis. We do not apply a
  rotation matrix convention, perform FK, or infer +Y merely because a
  different source format uses it. Caller-declared catalogue metadata is
  not authenticity verification by the parser.

## Use and scope

Given the exact authorized local files (after checking their independent
source provenance) a caller may open each as binary and read no more than
`MAX_BYTES + 1` bytes, passing them to:

```python
from lib.asf_amc_intake import CaptureMetadata, parse_cmu_pair, diagnose_lower_mapping
capture = parse_cmu_pair(asf_bytes, amc_bytes,
                         CaptureMetadata("official-cmu", "35-6", 120))
result = diagnose_lower_mapping(capture.skeleton, verified_local_gnm_rig_metadata)
```

This is an illustration of the isolated API, not a receipt of actual
35-6 bytes. No production entry point is wired. The mapping diagnostic
checks proposed source root, l/r femur, tibia, foot, toes against actual
GNM hips, left/right leg, knee, foot, toe_base names and immediate target
parents. Source ancestry must agree; rigid intervening links are recognized,
animated intervening links are reported as requiring explicit composition,
not silently discarded. Extra unmapped animated source joints are reported.
A positive schema result means matching names, ancestry and channel
availability only. It does **not** verify source joint-center semantics,
coordinate orientation, segment rotation axes, fitted bind, target ROM,
stance, heel/toe roll, contact, stride, FK/LBS/correctives or any complete
upper-body motion. Never use a mere mapping result to enable a real clip.

## Evidence

- Source blob `e332f93e447e407c7c632092f98297377334d7e6`, regression
  test blob `d9abd8d22fe66694abfb3c6a155a56d37747f2ae` independently read
  back byte-identical, candidate before this note `930387e551ab9d2fd90d500b7dd1ffc589912fea`.
- Read-only Cloud, Python (`-B`, no cache), exact retrieved source and
  tests compiled in-memory, directly called all **52 synthetic test
  cases/parameter instances: 52 passed, 0 failed**, including
  budget guards, cycle/duplicate hierarchy, DOF order, source units,
  finite/channels/frame/completeness validation and explicit unsupported
  input. This is a direct harness using existing pytest assertions,
  **not** formal pytest collection of files and not standard CI.
- The verified local GNM target's existing `rig.json` (64 joints) was
  read only; the entirely invented left/right source skeleton had all
  nine planned root/lower-body anchor names/ancestry structurally compatible,
  zero mapping issues. No GNM geometry, measured data or derived motion
  imported, created or exported. A genuinely captured motion may use
  incompatible source conventions/metadata and the schema result may
  change. Formal file-based pytest and real-source parser/kinematic
  verification remain required.
- No external executable, package addition or remote source execution;
  no full-suite/CI run, no actual source, no world-footfall/body animation,
  no quality/performance or motion naturalness claim. **Retarget HOLD.**

Once official source files are available within scope, validate original
bytes/hash/hierarchy/order before testing decoder axis conventions against
analytic source FK. Only after such a measured source replay may actual
GNM contact/ROM/continuity and full-clothed visual gates be attempted.
