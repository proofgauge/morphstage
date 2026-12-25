# morphstage.scene.v1 parameters

`schema/scene.schema.json` is the shared contract for the Web studio and the Blender renderer. Most morph sliders are normalized to `[0, 1]`; camera, timeline and rendering settings use the units and bounds below. See [Studio import fidelity](studio-import-fidelity.md) for the targeted import checks and preservation of authored keys.

## character.morphs

| Key | 0.0 | 1.0 | Default |
| --- | --- | --- | --- |
| `weight` | slim | heavy | 0.45 |
| `muscle` | low definition | high muscle volume | 0.35 |
| `height` | 1.52 m | 1.92 m | 0.50 |
| `age` | young adult | older adult | 0.28 |
| `gender` | masculine proportions | feminine proportions | 0.50 |
| `shoulder` | narrow | wide | 0.50 |
| `hip` | narrow | wide | 0.50 |
| `belly` | flat | full abdomen | 0.32 |
| `chest_volume` | shallow, narrow ribcage | full chest depth and volume | 0.50 |
| `bust_size` | flat anterior chest | fuller bust form | 0.50 |
| `pectoral_definition` | soft chest plane | carved pectorals and sternum groove | 0.50 |
| `ribcage_width` | narrow ribcage | wide ribcage | 0.50 |
| `waist_hip_ratio` | narrower waist, lower ratio | waist closer to hip breadth | 0.50 |
| `limb_length` | shorter limbs | longer limbs | 0.50 |
| `posture_slouch` | upright | slouched | 0.08 |
| `face_depth` | flat, soft relief | deeply sculpted midface | 0.50 |
| `brow_depth` | shallow brow and socket | heavy brow ridge and deep orbit | 0.50 |
| `nose_projection` | low nasal bridge | high projecting bridge | 0.50 |
| `cheek_prominence` | soft cheek | prominent cheekbone | 0.50 |
| `jaw_sharpness` | soft jaw | sharp jawline | 0.50 |

Facial relief sliders are bipolar around the GNM mean: `0.5` is the exported identity, `0` flattens, `1` deepens. They drive `google/GNM` head identity modes, not a second mesh.

Chest and torso sliders are bipolar around the classical mean and apply to both male and female figures. `0.5` keeps the exported rest torso. `chest_volume` changes ribcage depth and volume, `bust_size` changes the anterior bust form, `pectoral_definition` carves the pectoral plane and sternum, `ribcage_width` changes thoracic breadth without moving the arms, and `waist_hip_ratio` changes waist breadth relative to the hips.

The Web studio and Blender engine apply these as GNM Body morph targets. Clothing is rebuilt on the morphed bind mesh and skinned with the same rig.

## character.posture

Fine-grained joint posture layered on top of any clip:

| Key | Meaning |
| --- | --- |
| `lumbar_bend` | lumbar / waist flexion |
| `thoracic_stoop` | thoracic rounding, with a compensatory neck lift |
| `pelvic_tilt` | 0.5 is neutral; lower is posterior tilt, higher is anterior tilt |
| `knee_flex_l` | left knee flexion |
| `knee_flex_r` | right knee flexion |

## character.gait

| Key | Meaning |
| --- | --- |
| `limp_side` | `none`, `left`, or `right` |
| `limp_bias` | how strongly the affected leg shortens its swing |
| `hip_drop` | Trendelenburg pelvic drop on the weak stance |
| `stride_compensation` | longer stride on the sound side |
| `cane_hand` | `left` or `right` |

## character.outfit

`none`, `anatomical_figure`, `casual_tee_jeans`, `business_suit`, `hoodie_joggers`, `sport_set`, `trench_coat`, `minimal_base`, `overcoat`, `skirt_blouse`, `trousers`, `egyptian_shendyt`, `roman_tunica`, `roman_toga`, `greek_chiton`, `greek_himation`, `deity_drape`, `venus_drape`, `classical_cloak`, `renaissance_drape`.

`none` and `anatomical_figure` build a clean unclad sculptural body with no garments, for both masculine and feminine figures.

Classical drapes cover the Venus hip wrap, Greek chiton, one-shoulder deity drape, himation, Roman toga, Egyptian shendyt, and a flowing Renaissance silk cloak. `hem_length` sets garment length. `drape` and `fold_depth` set fold depth. Wind moves the free hems. Colors and fabrics include linen, silk, wool, marble, and gold trim. The
experimental `greek_chiton` is still a body-derived shell, not a joined
hanging skirt. Its separate, unattached rigid hem ring is omitted in both
Studio and Blender; belt, sandals and the optional safety fold are retained.
Other classical preset trims are unchanged.

`wardrobe.modesty_mode` and the alias `wardrobe.safe_mode` accept `classical` or `youtube_safe`. `classical` keeps museum drapery, including a bare torso on Venus, shendyt, and one-shoulder deity wraps. `youtube_safe` keeps the same ancient silhouette and adds a linen or silk chest wrap, chiton fold, or sash over the torso.

`outfit_color` is a hex color applied to the main garment. Optional `wardrobe` sets hem, sleeve, fold depth, fabric, modesty mode, and accessory colors.

For the experimental `business_suit` top only, sleeve length is normalized
along the neutral upper-arm and forearm bind axes. Source triangles are
chosen on the neutral GNM topology, independently of current pose correctives;
their garment positions and skinning still use the morphed, corrected shape.
Faces with a hand-dominant source vertex are excluded, including mixed faces
whose other vertices lie on the forearm. This skin-weight rule is a pattern
approximation, not anatomical segmentation. It does not establish sewn
sleeve construction, constant sleeve arc length/width after LBS and collision,
or a correctly simulated shoulder/cloth seam. Other outfit generators and the
existing collision clearance rules are unchanged.

For `sport_set`, the tee and shorts are selected on the neutral source mesh,
not by the current morphed or pose-corrected Y coordinate. The tee collar
excludes head/neck-dominant and head-mask sources, while retaining shoulder
coverage. Sleeve length follows the bind shoulder–elbow–wrist chain; hand
and finger sources are excluded even if positioned at shirt or shorts
height. The shorts remain the preset's short style, cut at 80% of the bind
thigh length, above the knee. A shared bind hips–spine waist band gives an
overlap between shirt hem and shorts waist across shape changes. These
source-weight and geometric style rules do not represent sewn clothing,
a clinical segmentation, or a cloth simulation. Other presets are unchanged.

Accessories include `staff` (classical wood staff) and `cane` (modern cane). Both plant on the ground and follow the chosen hand.

## character.skin

`light`, `medium`, `deep`, or a custom hex color. Optional `skin_hex` overrides the preset. Hair, beard, and iris colors are hex values.

## look

See [looks.md](looks.md). Church-art presets include `byzantine_icon`, `byzantine_mosaic`, `fresco`, and `stained_glass`.

## camera

- `focal_mm`: 12–200, mapped with a 24 mm vertical sensor
- `fstop`, `dof`, `focus`
- `move[]`: `{ t, orbit_deg, elevation_deg, distance }`

## lighting

`preset`: `three_point`, `dramatic_rim`, `soft_daylight`, `studio_highkey`, `clean_studio`, `cathedral_glass`, `caravaggio_candle`, `golden_hour`, `rainy_dusk`, `moonlit_night`.

Optional `hdri` path and `hdri_strength`. Look presets may override key and fill to match the historical lighting of that medium.

`sun` places the key:
- `azimuth_deg` 0–360, where 0 lights the character from the front and the angle increases toward +X
- `elevation_deg` 0–90, horizon to zenith
- `intensity`
- `temperature_k` 1000–12000

Natural night and low-key scenes use:
- `exposure` in stops
- `shadow_lift` 0–1, which raises the filmic toe so faces and anatomy stay readable
- `contrast_ratio` key-to-fill, 1–16

`moonlit_night` seeds a cool blue-silver moon key and rim, a gentle nocturnal sky fill, higher shadow lift, and a 6:1 ratio so the night stays dramatic without crushing to black.

## animation

- `clip`: `idle`, `stand`, `turntable`, `walk_cycle`, `walk`, `run`, `crouch`, `kneel`, `sit`, `talk`, `reach`, `turn`, `walk_cane`, `limp`, `sleep_supine`, `sleep_side`, `sleep_curl`, `wake_up`, `pray`, `pray_gassho`, `pray_gassho_sit`, `pray_orans`, `pray_prostrate`, `none`
- aliases: `sleep` / `lie_down`, `get_up`, `gassho`, `orans`, `prostrate`
- optional `character.pose`: per-joint `{ flex, yaw, roll }` in degrees, clamped to the anatomical ROM
- `fps`, `duration`. Animatic preview uses 4, 8, or 12 fps; full playback is 24, 30, or 60. CLI: `--fps 8 --final-fps 24`
  Studio playback advances from elapsed wall-clock time and samples the selected FPS;
  changing the display refresh rate or preview FPS does not change playback speed.
  The preview loops at `duration` (the endpoint is excluded during playback),
  keeps fractional frame time across ticks, excludes paused time, and resets its
  clock on a seek, preset load, JSON import, or Reset.
- walk and run plant the stance foot: heel strike, foot roll, toe-off, pelvis bob, lateral weight shift, and counter-rotating arms
  - Blender and Studio select the stance-side vertices from the undeformed GNM bind positions (+X left), then compute the lowest sole contact and horizontal anchor from the posed positions. A missing stance candidate gives no planting correction. The sampled anchor resets when that character leaves locomotion, changes support, seeks backward or enters a new half-cycle (even if a forward seek returns to the same side). An arbitrary seek starts a new anchor rather than reconstructing unsampled motion. This is a vertex-based planting heuristic, not measured biomechanical validation; the independent synthetic point tests do not require or replace the real GNM body asset.
- optional `morph_keys[]`, `sequence[]`, `pose_keys[]`, `motion_source` (BVH)
- optional `audio` WAV/MP3 path and `lip_sync`
- optional `life`: `blink`, `saccade`, `breath`
  - Explicit `character.pose.left_eye` / `right_eye` yaw or flex overrides
    take priority over automatic saccades for that eye and that axis
    (including a value of zero). Removing an axis returns it to automatic
    control when saccades are enabled. Roll, breathing, blinking, pose-key
    interpolation and the saccades-off / sleeping behavior are unchanged.
    Blender's pose-key sampling without a static override retains its
    existing life-pass behavior; Studio does not yet preview pose keys.
    For example, `{"left_eye":{"yaw":5},"right_eye":{"flex":3}}` sets these
    two axes and leaves the other two automated.

## stage, cast, composition

- `stage.preset`: `clean_studio`, `cathedral`, `candlelit`, `golden_hour`, `rainy_cobblestone`, `moonlit`
- `stage.presentation`: `normal`, `shadow_only`, `silhouette`
- `stage.background`: photo or video plate. The renderer samples sky and ground colour, colour temperature, and exposure, then composites the character with a shadow-catcher floor, contact shadow, and edge light wrap
- `stage.match_background`, `stage.light_wrap`
  - `shadow_only` hides the character from the camera while the key-light azimuth and elevation still cast a soft directional shadow on the ground and wall
  - `silhouette` lights the figure from behind with a crushed fill so the contour reads against a bright backdrop; the sun azimuth aims that backlight
- optional `characters[]` with `placement` `{ x, z, yaw_deg }`
- `composition.guide`: `none`, `thirds`, `golden`, `fibonacci`, `triangle`, `diagonal`

## wind and weather

- `wind`: `direction_deg`, `strength`, `gust`, `turbulence`
- `weather`: `rain_intensity`, `wetness`, `wetness_rate`, optional `wetness_keys[]`

## render

- `engine`: `cycles` (default, CPU) or `eevee`
- `device`: `CPU` or `GPU`
- `samples`, `width`, `height`
- `format`: `mp4`, `png_seq`, `glb`, `fbx`
- optional `export_passes`: write depth, normal, person-mask, RGBA, and shadow-only frames beside the beauty render

## Binocular pose authoring (experimental)

See [Binocular fixation](binocular-fixation.md) for the CPU authoring helpers,
the coordinate convention and how to retain an actor's clip during a gaze shift.
