# Third-party notices

morphstage is MIT licensed. See `LICENSE` and `NOTICE`.

## Google GNM

- Project: Google GNM (`google/GNM`)
- License: Apache License 2.0
- Use: parametric head and body identity / expression basis for the morphstage character
- Runtime pack: `assets/gnm/` and `packages/studio/public/gnm/`
- License file: `assets/gnm/LICENSE.GNM.txt`. This file is a short attribution
  reminder in the checked-in development metadata; only an explicitly supplied,
  verified [full upstream LICENSE](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/LICENSE)
  includes the Apache-2.0 text and the third-party MIT notice for Salvador Medina's tongue meshes.
- Modifications: morphstage evaluates the Body model and exports geometry, locally
  authored morphs, anatomy and rig metadata. Keep these notices with derivatives.

Apache-2.0 requires preservation of copyright, patent, trademark, and attribution notices when redistributing the exported meshes.

## three.js / React Three Fiber

The Web studio depends on three.js, React Three Fiber, drei, and related MIT-licensed packages listed in `packages/studio/package.json`.

## Optional assets

Poly Haven HDRIs are CC0. Optional MakeHuman mesh data must be CC0. Optional Anny assets must be Apache-2.0.

## Exclusions

SMPL / SMPL-X and GPL MPFB2 / MakeHuman program code are not used.
