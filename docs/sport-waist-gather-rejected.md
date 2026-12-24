# Rejected: coupled waist gathering

**Experimental, not enabled.** The broad elastic-looking band above the new continuous hem is not solved here.

We tried to redistribute material rather than shrink the upper shirt through the shorts. Upper and lower material use the same translation on every shared source. The original fold directions are retained. First the trial solves a neutral inward/outward redistribution while matching the existing cloth rim's full 3D arclength, then optionally relaxes original edge lengths with a matrix-free Gauss–Newton solve. Only a height-limited region is affected. Diagonal weighting is a test assumption, not inferred textile data. It alters the *strength of existing folds*, not their phase. This is a feasibility diagnostic, not a per-frame production algorithm.

## Evidence

- Naively boosting the authored fold (gain 1) held the athletic cut arclength to a few millionths of a millimetre and shared clearance to 14 mm. It still enlarged both rim spans (+0.459/+1.350 mm), and individual local top edges stretched by up to 4.029%. Gain 2 raised max edge strain to 8.077%. Rejected; a correct circumference does not prove preserved material.
- A weaker area-weighted redistribution with edge relaxation (gain 1.5, alpha .001, diagonal weighting 1) held the athletic rest cut perimeter to -0.138 mm and shared gap to 13.99997 mm (max drift .00001 mm). Local upper/lower edge deviations max .338/.347%; on four tested shapes the largest local deviation was .461%. At +30/+45/+65 mm above the authored cut, athletic width changed -.472/-.380/-.192 mm; depth -.387/-.661/-.912 mm. These are small changes, not demonstrated artistic improvement. Athletic full upper axial span changed -.817 mm, not zero. No posed/total-length invariance is asserted.
- On the real athletic .36 s strong-wind walk, the changed rest upper/lower had no new sampled 8-mm body deficits, strict self/body intersections, pair crossings or reversed faces. At pose the upper still had no new sampled 8-mm deficits, but the **lower failed at seven newly deficient material samples**. A count-only check would have missed them: the total decreased 244→243. Four edge midpoints and three triangle centers failed; no vertex was a new failure. Example: one face center changed **8.02025→7.83227 mm**. The inherited 8-mm gate uses 0.01 mm numerical tolerance; it was not changed. A vertex-only collision clamp would not provide a certificate.
- The investigation stopped at the first failing physical gate. There is **no** posed 6-mm full lower/upper certification, exact all-triangle contact certification, complete sequence pass, accepted photo comparison, or art score for this failed fit. It was not rendered as a proposed improvement. The previously qualified continuous-cut implementation remains unchanged.
- Next independent research needs paired contact constraints on the *interiors* of the lower material triangles under wind (and the corresponding upper material) before changing the loose two-layer waistband. Do not whitelist the seven samples or solve the problem by moving the body, erasing the known folds, clipping the shorts, or loosening checks. If loads cannot be supported at existing lengths, design a real separate fitted waistband/pattern instead of shrinking both shells.

```sh
python tools/probe_sport_waist_gather.py --mode raw
python tools/probe_sport_waist_gather.py --mode relax
python tools/probe_sport_waist_gather.py --mode diagonal
python tools/probe_sport_waist_gather.py --mode weak
python tools/probe_sport_waist_gather.py --mode preflight  # exits REJECTED on strong wind
```

No added dependency, workflow, body mesh, rendered asset or production file. All dimensions above are measurements of the loaded model, not measurements of real cloth.
