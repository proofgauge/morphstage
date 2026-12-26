# Origins and use

- [morphstage](https://github.com/proofgauge/morphstage/tree/b33712c8facedd6fec6c865a086f899a95612d4a) and these source files use the included MIT license. Preserve the copyright and license notice with substantial copies.
- [Google GNM Body 4.0](https://github.com/google/GNM/blob/main/gnm/shape/README_BODY.md) uses the head topology shared with GNM Head. These scripts read its local morphstage export, select the face, cranium and neck, change shapes, add expressions, meshes, loop UVs and new procedural maps. No GNM weights, vertex arrays or portraits are in this source branch. [Apache-2.0](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/LICENSE) applies to GNM. For redistribution of derived model data, include the license, retain relevant copyright, attribution and NOTICE text if supplied, and mark changed files. No endorsement or trademark rights.
- NumPy (BSD-3-Clause) provides array math. Blender 4.5.9 with Cycles (Blender GPL, Cycles Apache-2.0) runs separately for CPU proofs. Blender scripts portrait.py, gallery.py, stage.py, strandfit.py, fit_hair.py, look.py, temple.py, uncovered.py, inspect_teeth.py and clothed.py may also be used under GPL-3.0-or-later. No third-party binaries are bundled. FFmpeg assembled local proofs only.

## Reading used for the base system

The following are published references, not redistributable components. Their respective owners retain rights. Only concepts are used. No photographs, scans of real people, paper figures, source code from the articles, brush packs, trained image generators or texture datasets were used.

- Henrik Wann Jensen, Stephen Marschner, Marc Levoy and Pat Hanrahan, [A Practical Model for Subsurface Light Transport](https://graphics.stanford.edu/papers/bssrdf/). Separate surface roughness from the broader red component of scattered light. The preview uses the Cycles subsurface approximation, not a reproduction of this solver.
- Pascal Bérard et al., [High-Quality Capture of Eyes](https://la.disneyresearch.com/publication/high-quality-capture-of-eyes/). Differentiate the iris, pupil, limbus, sclera and the bulge at the front of the globe. Here the wet surface is integrated into an opaque shell. No refraction scan is implied.
- Stephen Marschner et al., [Light Scattering from Human Hair Fibers](https://www.graphics.stanford.edu/papers/hair/). Tangential sheen and warm variation in backlit locks. The preview uses anisotropic ribbons, not the full fibre BSDF.
- C. Ziering and M. Krenitsky, [The Ziering whorl classification of scalp hair](https://pubmed.ncbi.nlm.nih.gov/12859380/). Direction changes near an offset crown.
- Proko, [How to Draw Hair](https://www.proko.com/course-lesson/how-to-draw-hair/), and Marco Bucci, [Painting the Head from Imagination](https://www.proko.com/lesson/painting-the-head-from-imagination-lighting-without-reference-with-marco-bucci/). Group silhouette, lock and detail. Separate the planes around the orbit, cheek and nose.

## Portrait studies for v2

The Metropolitan Museum of Art identifies the following works as Public Domain. These are observational references only. No museum image, sampled pixel, traced contour or texture appears in the assets. The actors combine independent choices of silhouette, skin tone, light and grooming. The dates include second-century works, so the paintings are visual analogues for this first-century setting.

- [Thin-faced man with a beard](https://www.metmuseum.org/art/collection/search/547856) and [Man with a mole](https://www.metmuseum.org/art/collection/search/547857). Compare how the plane at the inner eye changes into the bridge and how shadow under the cheek separates from a soft beard edge.
- [Young woman in red](https://www.metmuseum.org/art/collection/search/547860) and [Elderly woman](https://www.metmuseum.org/art/collection/search/547859). Compare brow, temple, jaw-to-neck transition and restrained warm forehead tones.

The cast is fictional. Place names are narrative settings, not reconstructions or claims of demographic accuracy. No member of the cast is a named historical person.

## Additions in Head v3

The crown geometry, blend curves, procedural hairstyle paths, modular casting table, strand contact solver and three resolutions are authored for this project. No extra scanned faces, photographs, sound, pretrained models or private comparison material are required. The test garments are generated separately by [Morphstage delivery-v5](https://github.com/proofgauge/morphstage/tree/8938843a145a4de63bac59687b7c3638ef97249d) with its own GNM export. The source license is MIT. Generated head meshes are modified GNM data. Keep the Apache license and notices with those meshes.
