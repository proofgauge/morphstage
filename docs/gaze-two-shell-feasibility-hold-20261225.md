# Two nested eye surfaces: fixed worst-site feasibility (HOLD)

25 December 2026 (JST). This is research only for the exact earlier actor and gaze peak; it does **not** change main, runtime, the eye material, the gaze, the pulse timing, or the previous lid-follow deformation. It is not a clinically segmented eyeball or eyelid. No new dependency or asset redistribution, paid service, PR, or rendered-image acceptance. The actual single-pose diagnostic took 44.72 seconds; source study and verification took approximately 11 minutes.

## Source identity and why two shells are not two tissues

* GNM Body 4.0 official revision [69a73d4](https://github.com/google/gnm/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781). Read on 2026-12-25. Its [model test](https://github.com/google/gnm/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/gnm_numpy_test.py#L717) establishes inner vertices contained by the outer mesh, not closed manifoldness of both. Its [separate eye lighting](https://github.com/google/gnm/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/prediction/fitter/visualization/gnm_studio.py#L820) excludes exterior shells from primary shading and adds corneal specular highlights; it does not identify interior/exterior vertices as distinct anatomical layers. The Morphstage shader assigns the entire outer proxy a clear transmission dielectric and the inner surface sclera/iris/pupil groups. These are rendering surfaces, not a measured corneal tissue thickness field. The source does not provide independent anterior lid skin, posterior apposed epithelium, tarsus, or tear film topology needed to identify real physical tissue contact.
* Primary eye capture: Bérard et al. 2014, [paper](https://la.disneyresearch.com/wp-content/uploads/High-Quality-Capture-of-Eyes-Pub-Paper.pdf#page=1), [author's observed real-eye and reconstruction figure](https://la.disneyresearch.com/wp-content/uploads/High-Quality-Capture-of-Eyes-Image-1024x160.png), read/viewed 2026-12-25. Transparent cornea and opaque sclera meet via a continuous opacity transition; colored iris is viewed behind the refracting interface. Real eye shapes vary. No captured geometry/texture copied.
* Primary OCT: Feng & Simpson 2005 [central and limbal thickness](https://pubmed.ncbi.nlm.nih.gov/15894917/) read 2026-12-25. Average central corneal thickness about 508/507 um and nasal/temporal limbus about 704–706 um in their sample. Do not identify that physical tissue thickness with a radial gap between GNM shading surfaces.
* Primary histology: Knop et al. 2011 [lid wiper and mucocutaneous junction](https://onlinelibrary.wiley.com/doi/10.1111/j.1469-7580.2011.01355.x), read 2026-12-25. Distinct outer rounded margin and inner globe-apposed epithelium, approximately 0.3–1.5 mm lid wiper length in studied material. The two epithelial contacts cannot be identified from this rig. This interval does not set a slide amplitude.
* Primary human eye motion capture: Neog et al. 2016 [120fps acquisition and skin sliding](https://www.cs.ubc.ca/research/eyemoveweb3d16/Interactive%20Gaze%20Driven%20Animation%20of%20the%20Eye%20Region.pdf#page=5) and Cook et al. 2003 [horizontal gaze canthal variation](https://pubmed.ncbi.nlm.nih.gov/12878878/), read 2026-12-25. Supply motivation for testing a small tangential slide, not exact slide measurements for this fixed 8-degree gaze. Fixed 0.5 mm limit, 0.05 mm grid, 2 mm local extent and 1 mm support boundary feather are **ours**.

Actual exact actor pack body SHA256 5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7; official weights SHA256 262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353. Same pinned fixture, runtime, source subsets and predicates as [earlier world gaze](https://github.com/proofgauge/morphstage/tree/1620f1207dda78076a6044bbce1b59531157de71) and [passive radial lid-follow](https://github.com/proofgauge/morphstage/tree/7ca8202acbd91e37090a5070a19a72dc28e62ef5). See their exact-source/official asset preparation instructions.

## Actual shell topology; failed assumption explicitly retained

| per eye | outer | inner |
| --- | ---: | ---: |
| vertices | 386 | 385 |
| faces | 768 | 744 |
| edges | 1152 | 1128 |
| Euler characteristic | 2 | 1 |
| edges not having 2 incident faces | 0 | 24 |
| oriented edge imbalance | 0 | 24 |

The first observation run wrongly required both shells to be closed and stopped at this test. The corrected observation follows the official exterior-only containment contract. No prior contact predicate was weakened: every vertex of each 385-vertex inner surface lies within its consistently oriented outer shell (absolute solid-angle winding 1 to 2e-16 roundoff), and strict/sensitive finite shell-shell triangle crossings are 0/0 each. The actual 24-vertex inner boundary is sclera only, in world-Z posterior to its center (-7.70 to -4.20 mm and -7.88 to -3.99 mm at this almost-neutral head pose). It is an open optical shading surface, not a second closed physical globe. Both eyes combined: 772 exterior / 770 interior vertices, 480 sclera vertices entirely interior, 290 iris interior, 98 pupils. Runtime masks equal official masks exactly.

Actual directional inner-to-outer first-hit separations (at inner vertices): 0.095317–3.389747 mm left and 0.095328–3.389675 mm right. A radial first-hit distance to the open inner surface does not define its signed solid volume or an anatomical lamellar thickness.

## One exact pose, actual worst witnesses

t=.1471 of the previously defined 8-degree acquisition, right eye. Keep the actor, gaze, both shells, both old contact references, lighting contract and all prior source bytes. Choose 3 of the actual 9 residual new inner-shell skin-exterior faces by worst decrease among 7 deterministic barycentric sample points (ties by face ID): 58381, 58382, 26633. All their corners already have full passive support. They share a vertex for which reference-pose outer signed radial distance is -0.4412403 mm and passive follow value is -0.4412523 mm. Reference inner radial clearance +1.2969026 mm becomes -0.1603618 mm. The directional gap between shading surfaces changes from 1.7381429 to 0.2808905 mm. The same outer position in signed radial coordinates is therefore not enough to conserve inner clearance.

Actual strict finite segment/triangle intersection witnesses for the three faces (2, 4, 2) lie about 0.095–0.463 mm radially inside the outer shell and on the inner surface; their corresponding old material points were about 1.287–1.469 mm outside the inner first hit. No boundary feather or canthal anchor caused these sites. These are skin-to-optical-surface intersection witnesses, not measured anatomical lamella contacts.

## One bounded local feasibility candidate

The point grid only samples tangent coordinates, not candidate meshes. Use a local tangent basis from the existing head frame, a geodesic radius 2 mm inside the already full-weight right-eye lid region, and zero at the old support boundary. The five seed vertices have unit local weight; only 17 skin vertices in total are modified. For each angular point evaluate the exact rotated outer ray hit plus unchanged corresponding prior signed outer stand-off; require the first inner ray hit to have at least min(original inner radial clearance, 0). This is deliberately a radial point **surrogate**, not a closed inner-volume test. No uniform outward gain or amplification; no change in old signed outer distance. Of 317 finite grid samples, 59 are jointly zero-deficit at all five seed vertices. Select minimum violation, then minimum total violation and displacement, deterministic ties. The one selected coordinate (+0.25, -0.10) mm in local tangent basis has norm 0.26926 mm. Minimum point clearance rises from -0.16035 to +0.00661 mm.

Apply only that one actual mesh, with feathered tangent displacement and radius from the actual outer shell plus fixed original signed stand-off. The exact previous strict-sensitive finite contact checks, both old reference poses, local shape checks and optical aperture checks still determine the result; no retry or threshold relaxation. Results after one mesh:

* Selected strict crossing faces 3 -> 0, and six other new inner-shell faces remain for the right eye (union over both old contact references; identity relocation not established). The existing **maximum** new exterior count across both eyes/references is 9 -> 9, not a total count and not a success. New non-socket, iris, pupil, deepest radial counts remain zero; worst radial delta -0.085892 mm unchanged.
* Realized tangent max 0.2692265 mm, total Euclidean max 0.2831473 mm, outer signed radial error <=0.000020991 mm. Both optical meshes, all vertices outside the local patch and previous nonocular exclusion remain byte-exact.
* No new strict/sensitive skin self-intersection pairs, no flipped local triangle. Local 86 edges and 51 faces: edge ratios 0.869306–1.131437, area ratios 0.855154–1.153235, no old broad or small-motion violations within this new patch.
* Whole prior lid support 4454 edges/2933 faces (against original, not just passive): edge 0.845850–1.299825, area 0.753708–1.362800, 0 broad shape violations, **1 existing tighter small-motion violation remains**.
* All three existing aperture views yaw 0/-15/+15: iris minimum 0.755814, pupil minimum 0.976191, sclera minimum 242 pixels. A visible pupil is necessary but is not a physical tissue-contact pass.

There is no all-129 motion retest, general profile/gaze claim, anatomical lamella identification, visual-quality score, or renderer change. A sample-feasible point grid is evidence for a limited site, not proof of continuum feasibility.

## Worst remaining faults, decision, next requirement

1. Six other right-eye new finite inner-shell faces remain and global maximum new exterior count stays nine. The original strict all-time/contact gate still fails. Solving three selected faces is not sufficient.
2. Optical proxy boundary is not a segmented anterior/posterior lid/contact model; retaining both shell inequalities at sample vertices does not establish actual epithelial apposition or corneal-globe anatomy. Do not relabel meshes or enlarge the eye.
3. The tight deformation violation of the existing whole lid region remains, and continuity over all prior 129 samples plus other profiles and real visual review are unproven.

**HOLD.** Retain the earlier passive follow and this one-site tangential experiment as research only. A next anatomical model would need separately identified anterior and posterior margin/tissue/globe support, real time-dependent local skin displacement, and a physically meaningful opacity transition. This source alone does not establish those quantities. Do not retune the 0.5 mm bound or height simply to erase crossing counts.

## Reproduce privately

Check out the exact previous two research source revisions above and recover their tools (not their local data). Supply this branch's new two tools and the same colocated prior lid files. Use their existing private authorized asset pack, official weights, prior gaze fixture/helper, ray-source and exact lighting/scene-source overrides if the local runtime archive is older. No network performed by these scripts. The same argument paths apply:
```sh
python tools/observe_gaze_two_shell.py --runtime R --weights W --asset-dir A --ray-source CORNEA --fixture OLD_FIXTURE --helper OLD_HELPER --lid-context LID_CONTEXT --lid-support LID_SUPPORT
python tools/check_gaze_two_shell_feasibility.py --runtime R --weights W --asset-dir A --ray-source CORNEA --fixture OLD_FIXTURE --helper OLD_HELPER --lid-context LID_CONTEXT --lid-support LID_SUPPORT
```
