# morphstage — Design & Handoff Document

> **For the next engineer / agent (Astra).** This file records every design requirement discussed for morphstage and the honest state of the prototype, so work can continue without re-deriving intent. **morphstage is Work in Progress / Experimental and not for production use.**

Key Japanese terms from the original design discussion are kept in parentheses where they help.

---

## 0. Status at handoff (read this first)

- The **body, rig, morphs, motion, lighting, background compositing, pass export and scene schema** are implemented and covered by tests (Python suite + studio suite).
- The **procedural clothing** is the weak point and is **not shippable**: garments generated in code show jagged / torn edges, stiff board-like or spiky protrusions, blocky mitten-like hands on the overcoat, and the skin reads as glossy plastic. See [section 8](#8-known-prototype-defects-honest-handoff).
- The large **GNM binary mesh files are not in this repository**. `assets/gnm/` and `packages/studio/public/gnm/` only contain the JSON manifests (`body.json`, `rig.json`) and the Apache-2.0 notice. Regenerate `body.bin`, `parts.bin` and `gnm_body.glb` with `tools/export_gnm.py` from an official [google/GNM](https://github.com/google/GNM) (Apache-2.0) checkout. Without them the studio cannot load the mesh.
- Blender is needed for the headless renderer; FFmpeg for MP4 output.

### Quick map of the code

| Area | Web studio (`packages/studio/src`) | Blender renderer (`blender/lib`) |
| --- | --- | --- |
| Scene contract | `contract/scene.ts`, `schema/scene.schema.json` | validated from the same schema |
| Body / morphs | `gnm/`, `humanoid/mesh.ts`, `humanoid/morphs.ts`, `humanoid/Humanoid.tsx` | `gnm_io.py`, `gnm_scene.py`, `character.py`, `lbs.py`, `meshgen.py` |
| Motion / poses | `motion/engine.ts`, `motion/plant.ts`, `motion/life.ts`, `motion/orient.ts` | `motion.py`, `animation.py`, `plant.py`, `lipsync.py` |
| Wardrobe | `wardrobe/build.ts` | `wardrobe.py` |
| Collision / layering | `wardrobe/collide.ts` | `collide.py` |
| Wind / weather | `weather/fx.ts` | `wind.py`, `weather.py` |
| Lighting / plates | `lighting/rig.ts`, `lighting/plate.ts` | `lighting.py`, `plate.py`, `stage.py`, `presentation.py` |
| Art-history looks | `looks/stylize.ts` | `looks.py`, `grade.py`, `materials.py` |
| Passes / export | `export/glb.ts` | `passes.py`, `render.py`, `glb.py` |
| Composition guides | `scene/CompositionGuide.tsx`, `scene/StudioScene.tsx` | — |

`tools/export_gnm.py` builds the GNM runtime pack and the artistic morph targets; `tools/repair_anatomy.py` fixes anatomy issues in the exported mesh; `tools/bake_assets.py` bakes the GLB; `tools/fetch_assets.py` downloads CC0 Poly Haven HDRIs.

---

## 1. Vision

Build a **Louvre-grade (ルーヴル級) parametric 3D human and video studio** on top of **`google/GNM`** (Apache-2.0), able to span **photorealistic** output and **museum fine-art** styles (marble and bronze sculpture, écorché, oil painting, church art, dessin, etc.).

Quality bar:

- The result must look like a buyer-grade / museum-grade artwork, not a developer demo.
- Figures must read as sculpted by someone who understands artistic anatomy.
- Nothing may look "pasted on": clothing, shadows, light and background must belong to the same scene.
- Target use: classical / art-historical video production, stills, game assets (GLB/FBX), and compositing characters into existing footage.

Licensing constraints (keep them):

- Character mesh comes from Google GNM (Apache-2.0). Redistribute its license text.
- **No SMPL / SMPL-X / STAR** (non-commercial).
- **No copied GPL MakeHuman / MPFB2 code.** Optional CC0 mesh data only if the user supplies it.
- Project code is MIT, brand **proofgauge**. **Never add personal names** to the repo, docs, pages or builds.

---

## 2. Anatomy & Proportions (美術解剖学)

Goal: **Michelangelo-level artistic anatomy**.

Requirements:

- **Écorché mode (エコルシェ)** alongside the normal figure, marble and bronze looks, so muscle structure can be studied and shown.
- Correct **soft-tissue / flesh distribution (肉付き)**: fat and muscle volumes over the skeleton, not a uniform inflated surface. The GNM export already carries anatomy channels (`bone`, `muscle`, `fat`, `landmark`, `clavicle`, `sternum`, `ribcage`, `scapula`, `iliac`, `spine`, `zygomatic`, `brow`, ...) that can drive this.
- **Male and female figures**, both treated as classical sculptures.
- **Age** and **height** controls.
- **Posture**: lumbar / waist bend, thoracic stoop, pelvic tilt, left/right knee bend.
- **Facial sculpting depth (顔の彫りの深さ)**: how deep the face is carved — midface relief, brow ridge and eye sockets, nose projection, cheekbones, jawline.
- **Chest / bust / pectoral volume (胸部プロポーション)**: anatomically accurate and adjustable — chest volume and depth, bust form, pectoral definition and sternum groove, ribcage width, and waist-to-hip ratio. These apply to both male and female figures and are bipolar around the classical mean (`0.5`).

Implemented parameters (`character.morphs`, all `[0, 1]`):
`weight`, `muscle`, `height` (1.52–1.92 m), `age`, `gender`, `shoulder`, `hip`, `belly`, `chest_volume`, `bust_size`, `pectoral_definition`, `ribcage_width`, `waist_hip_ratio`, `limb_length`, `posture_slouch`, `face_depth`, `brow_depth`, `nose_projection`, `cheek_prominence`, `jaw_sharpness`.

Posture (`character.posture`): `lumbar_bend`, `thoracic_stoop`, `pelvic_tilt`, `knee_flex_l`, `knee_flex_r`.

Pose correctives in the GNM pack: elbow / knee flexion, arm raise, crouch compression, jaw open, smile, blink. The rig carries anatomical range-of-motion limits and scapulohumeral rhythm.

Next-level work: verify proportions against classical canons (e.g. 7.5–8 heads, Polykleitos / Lysippos canons, Venus de Milo proportions) and make the écorché read like a real anatomical écorché rather than a recoloured body.

---

## 3. Motion & Poses

Core requirement: **grounded, weighty, natural walking (体重が乗った自然な歩行)**.

Walk cycle must show:

- **Heel-strike → foot-roll → toe-off**
- **Pelvis bob** (vertical) and **lateral weight shift** onto the stance leg
- Counter-rotating arms and shoulders
- **Zero foot-sliding (足の滑りなし)** — stance foot planted on the ground for the whole stance phase (`motion/plant.ts`, `blender/lib/plant.py`)

Required motions (all present as clips in `animation.clip`):

| Motion | Clip(s) |
| --- | --- |
| Walk | `walk`, `walk_cycle` |
| Run | `run` |
| Crouch / kneel / sit | `crouch`, `kneel`, `sit` |
| Reclining / sleeping with breathing | `sleep_supine`, `sleep_side`, `sleep_curl` (aliases `sleep`, `lie_down`); breathing via `animation.life.breath` |
| Waking up: lying → sitting → standing | `wake_up` (alias `get_up`) |
| Cane / staff walking | `walk_cane` with `gait.cane_hand`; accessories `cane` / `staff` plant on the ground |
| Impaired / limping gait | `limp` with `gait.limp_side`, `limp_bias`, `hip_drop` (Trendelenburg), `stride_compensation` |
| Prayer: kneeling gassho (合掌) | `pray_gassho` (alias `gassho`) |
| Prayer: standing / sitting gassho | `pray`, `pray_gassho_sit` |
| Prayer: orans (オランス, arms raised) | `pray_orans` (alias `orans`) |
| Prayer: prostration (平伏) | `pray_prostrate` (alias `prostrate`) |
| Others | `idle`, `stand`, `turntable`, `talk`, `reach`, `turn` |

**Per-joint manual override**: `character.pose` and `animation.pose_keys[]` set `{ flex, yaw, roll }` per joint in degrees, clamped to the anatomical ROM. `animation.sequence[]` chains clips with blending; `animation.motion_source` accepts BVH.

Life signs (`animation.life`): `blink`, `saccade`, `breath`.

Next-level work: check weight and timing by eye on rendered frames (contact poses, passing poses, down/up), and make transitions (e.g. wake-up) physically believable with support from hands and correct centre of mass.

---

## 4. Wardrobe, Drapery & Modesty Modes

### Range of dress

- **Full unclad sculptural / anatomical figure mode**: `wardrobe: none` (also `outfit: "anatomical_figure"`). Clean unclad classical sculpture body for male and female figures, used for anatomy study and classical sculpture looks.
- **Greco-Roman deity / Venus-style half-draped attire (ヴィーナス風ドレープ)**:
  - Venus de Milo waist / hip drape (`venus_drape`)
  - One-shoulder drape (`deity_drape`)
  - Himation (`greek_himation`), chiton (`greek_chiton`)
  - Roman toga (`roman_toga`), tunica (`roman_tunica`)
  - Egyptian shendyt loincloth (`egyptian_shendyt`)
  - Classical cloak (`classical_cloak`), Renaissance drape (`renaissance_drape`)
- **Modern clothing**: tee & jeans, suit, hoodie, sport set, trench coat, overcoat, skirt & blouse, trousers, minimal base.

All outfit ids: `none`, `anatomical_figure`, `casual_tee_jeans`, `business_suit`, `hoodie_joggers`, `sport_set`, `trench_coat`, `minimal_base`, `overcoat`, `skirt_blouse`, `trousers`, `egyptian_shendyt`, `roman_tunica`, `roman_toga`, `greek_chiton`, `greek_himation`, `deity_drape`, `venus_drape`, `classical_cloak`, `renaissance_drape`.

### Customisation

- **Colours and materials across all parts**: garment `primary`, `secondary`, `trim`; fabrics `linen`, `wool`, `silk`, `cotton`, `denim`, `leather`, `metal`, `marble`; metals `gold`, `bronze`, `silver`, `iron`; accessory, gem and leather colours; skin tone (preset or `skin_hex`), hair, beard, eye colour.
- `hem_length`, `sleeve_length`, `drape`, `fold_depth` control cut and fold depth.

### Modesty mode (セーフ版)

`wardrobe.modesty_mode` (alias `wardrobe.safe_mode`) = **`classical`** or **`youtube_safe`**.

- `classical`: keeps museum drapery as in the original sculptures, including a bare torso on Venus, shendyt and one-shoulder deity wraps.
- `youtube_safe`: keeps the same ancient silhouette but automatically adds natural classical coverage — a linen or silk chest wrap, chiton fold, sash or cloak over the torso — so classical reclining / draped compositions can be published with **YouTube monetization safety** in mind.

Design intent: the safe version must still look like a classical artwork, never like a modern censor bar.

---

## 5. Physics & Clipping Prevention (めり込み防止)

Requirement, as stated by the owner: in games, a coat walking often sinks into the body, or the shirt underneath pokes out through the coat. **That must not happen, even lightly.**

- **Zero cloth-to-body clipping (服の体へのめり込みゼロ)**: garments are pushed outward from the body surface and collisions are resolved.
- **Strict layered garment separation (レイヤー順の分離)**: `skin < inner shirt / tunic < outer coat / cloak`. Each layer keeps an outward offset from the layer below it, so inner clothing never pokes through outer clothing.
- Must hold during **walking, running, crouching, kneeling, and wind**.
- **Adjustable wind strength**: `wind.direction_deg`, `wind.strength`, `wind.gust`, `wind.turbulence`. Free hems and outer shells react to wind; outer and inner shells are coupled so wind does not push an outer layer through to reveal or intersect inner layers.
- **Rain and progressive wetting**: `weather.rain_intensity`, `weather.wetness`, `weather.wetness_rate`, optional `weather.wetness_keys[]`. Wet cloth darkens and clings progressively.

Implementation: `blender/lib/collide.py` and `packages/studio/src/wardrobe/collide.ts` ("Keep garments outside the body, and outer layers outside inner garments"), with clearance constants per layer and automatic checks in `tests/test_cloth_collision.py`.

Known gap: the collision logic can pass tests while the visible garment mesh still looks torn or spiky (see section 8). Visual inspection of rendered frames is required, not just passing tests.

---

## 6. Lighting, Styles & Seamless Background Integration

### Art-history styles

Styles must be **grounded in real artworks** — their pigments, tonal structure, brushwork and support. Implemented looks: photoreal, écorché, marble, bronze, Byzantine icon and mosaic, church fresco, Gothic stained glass, sanguine, sfumato, Baroque tenebrism, ukiyo-e, impressionism, **pointillism**, **watercolor**, graphite and charcoal **dessin** (デッサン), modern illustration. See `docs/looks.md` and `schema/looks.json`. Required coverage includes oil painting, watercolor, charcoal / sanguine dessin, ecclesiastical / church art, pointillism and religious painting.

### Lighting

- **Directional sun / key-light angle**: `lighting.sun.azimuth_deg` (0 = front, increasing toward +X), `elevation_deg`, `intensity`, `temperature_k`.
- Presets: `three_point`, `dramatic_rim`, `soft_daylight`, `studio_highkey`, `clean_studio`, `cathedral_glass`, `caravaggio_candle`, `golden_hour`, `rainy_dusk`, `moonlit_night`.
- **Natural moonlit night (月明かりの夜)**: clear bright/dark contrast, with `exposure`, `shadow_lift` (raises the filmic toe so faces and anatomy are not crushed) and `contrast_ratio` (key-to-fill). **No muddy blue wash** over the whole image.
- Stage presets: `clean_studio`, `cathedral`, `candlelit`, `golden_hour`, `rainy_cobblestone`, `moonlit`.

### Seamless integration onto any background (背景への自然ななじませ)

Place the character on **any background photo or video** (`stage.background`) so it looks filmed / painted there:

- **Ground-plane shadow catcher**
- **Crisp foot contact shadows** (接地影) so feet do not float
- **Automatic ambient / sky / bounce colour matching** (`stage.match_background`): sample sky and ground colour, colour temperature and exposure from the plate
- **Subtle edge light-wrap** (`stage.light_wrap`)
- **Shadow-only staging**: `stage.presentation` = `normal` | `shadow_only` | `silhouette`. `shadow_only` hides the figure but keeps its cast shadow on ground and wall following the key light; `silhouette` is a backlit contour.

### Life, composition, passes, frame rates

- **Audio lip-sync** (`animation.audio`, `animation.lip_sync`) and **natural blinking**.
- **Multi-character** scenes (`characters[]` with `placement { x, z, yaw_deg }`) and **classical composition guides**: `composition.guide` = `thirds`, `golden`, `fibonacci`, `triangle`, `diagonal`.
- **3D-to-2D pass export**: RGBA, depth, normal, person mask, shadow-only (`render.export_passes` / `--export-passes`), for compositing pipelines.
- **Animatic `4 / 8 / 12 fps` → final `24 / 30 / 60 fps`** (`--fps 8 --final-fps 24`).
- Camera: `focal_mm` 12–200, `fstop`, `dof`, `focus`, keyed `move[]` (orbit, elevation, distance).
- Output: MP4, PNG sequence, GLB, FBX.

---

## 7. Quality bar for release

- Every output must be inspected **visually**, frame by frame for motion, from several angles. Passing tests and schema validation are necessary but not sufficient.
- Compare against reference artworks (classical sculpture, anatomical plates, paintings of the chosen style). If the render loses the comparison, do not publish it.
- No jagged edges, no floating feet, no clipping, no plastic skin, no mitten hands.

---

## 8. Known Prototype Defects (Honest Handoff)

Observed in rendered output of the current prototype:

1. **Jagged / torn garment edges** — procedural garment meshes (toga, overcoat, Egyptian dress) have ragged, broken-looking hems and borders.
2. **Stiff, spiky cloth protrusions** — during running (and under wind) cloth sticks out like rigid boards or spikes instead of flowing.
3. **Blocky, mitten-like hands** on the overcoat render — fingers are not readable.
4. **Overly glossy / plastic skin** — skin shading lacks subsurface scattering and roughness variation.
5. **GNM binary meshes excluded** — `body.bin`, `parts.bin`, `gnm_body.glb` are not committed; fetch / regenerate from `google/GNM` (Apache-2.0) with `tools/export_gnm.py`.

Root cause assessment: generating garment meshes and cloth behaviour procedurally in code reached its limit here. Another model reportedly produced acceptable code-only results, so a code-only solution may still be possible, but it needs clean topology and real cloth behaviour.

### Recommended next steps

1. **Replace procedural garment meshes** with proper clean cloth topology:
   - authored garment meshes (e.g. glTF / VRM garment assets with compatible licensing), or
   - **Blender cloth simulation** (with collision against the body and between layers), baked per animation.
   Keep the existing layer-order collision rules (`skin < inner < outer`) as the acceptance test.
2. **Upgrade PBR skin shading**: subsurface scattering, roughness / specular maps, micro-detail normals; remove the plastic look.
3. Fix hands (finger separation and topology) in the GNM export / repair step.
4. Re-render the full preset set (`presets/*.json`) and judge visually against the quality bar in section 7 before any release.

Alternative directions discussed if clothing cannot be fixed: focus on the unclad sculptural figure (anatomy, poses, camera, lighting, shadow-pass output), or move to proper 3D assets / Blender integration (glTF / VRM garments, Blender cloth sim).

---

## 9. Build & test

```bash
# Regenerate the GNM runtime pack from an official google/GNM checkout
python3 tools/export_gnm.py

# Studio
npm --prefix packages/studio install
npm --prefix packages/studio run dev
npm --prefix packages/studio test
npm --prefix packages/studio run build

# Python tests
pip install -r requirements-dev.txt
python3 -m pytest tests -q

# Blender render
blender -b -P blender/morphstage_render.py -- presets/venus_drape.json --out out/venus
blender -b -P blender/morphstage_render.py -- presets/moonlit_night.json --out out/moonlit --export-passes
```
