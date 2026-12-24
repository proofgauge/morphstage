# Sport waist stand-off: distinguish anatomy, layered fit and wind

Read-only evidence on the fitted GNM Body 4.0 pack, based on the continuous hem candidate `f53ea2a90346f150739e0dd6266447b7e2e573c8`. Nothing in the renderer or physics was changed. The former cut-edge teeth and the broad raised waist are distinct faults.

## Measurement

Each source row is traced through the actual athletic outfit: normal shell offset; measured original drape fold; additional shirt-over-shorts ease; change in relative stand-off under the rig; actual wind; and collision. No wind or contact stage is disabled for attribution. The eight bands use neutral material height relative to the authored shirt cut. Front, side and back are labeled by original local normal, not current world direction. The scalar distance is normal-projected source material stand-off, **not** nearest-triangle clearance. For an independent view, six closed 3D material contours compare body, original shell, folded shirt, eased shirt and posed surfaces at identical edge fractions. Do not treat their X/Z spans as biometric measurements or as a scan of a real shirt.

- In the athletic walk at .36 s, the existing sport drape = .15: the original shell is 20.4 mm outside the source skin. In the 0–15 and 15–30 mm material bands, existing folds have roughly -2.3 to +2.3 mm (p05–p95); the 14-mm layer fit applies around the entire overlap. Its average is 13.787 mm at 30–45 mm, then 7.819, .766, and zero at 90–120 mm. This profile follows the existing shared waistband and its geodesic fade, not a setting in the new display cut.
- In preset wind (strength 0 **but** nonzero gust/turbulence), mean collision displacement is ~.01/.034 mm in the 0–15/15–30 bands; the final average stand-off is 33.727/33.732 mm. In exactly still air it is 34.410/34.339 mm. The broad strip is present without wind.
- The bare body is not straight. At +30/+65/+120 mm in the preset pose its widths are 421.919/430.296/380.435 mm; dressed widths are 489.463/482.792/423.827 mm. Part of the silhouette is underlying anatomy. Do not erase it with radial shrinking.
- In the .8 gust test, the same 0–15 mm material has wind p05/p95 -55.248/+55.815 mm, mean +6.294 mm, plus mean collision +9.648 mm; final mean stand-off 50.342 mm. This large bidirectional forcing and the collision response are separate from the static overlap. Realistic wind strength and flutter remain unverified. At that band, raised arms, short-heavy, and broad-muscular in strong wind have mean final stand-off 49.004, 51.178 and 52.136 mm.
- The existing fourteen-millimetre shirt-over-shorts reference gap is a collision-design constraint, not garment thickness. Preserving measured shirt perimeter alone is insufficient if local grain stretches, crosses the shorts or clips the body. Any changes require separate checks and matched large renders. Do not present these measurements alone as a visual improvement.

## Real references, reviewed 2026-12-25 JST

[The Met, cotton athletic shirt ca. 1984, 1985.375.21](https://www.metmuseum.org/art/collection/search/91743): viewed the museum's front/back object photos. The unworn shirt has a narrow undulating lower finish and broad, shallow, localized wrinkles; it does not supply worn ease or a numerical sport fit. Observations only, no image copied.
[Max Planck CAPE dataset description](https://cape.is.tue.mpg.de/dataset.html) describes synchronized 60-fps clothes-on motion and registered underlying shape, including short-top/shorts outfits. Its paired methodology is relevant to *how to compare*: do not infer bare body from one clothed image. No research-only scans, registrations, code or learned model were downloaded or reused, and no comparison to measured dynamic values is claimed.

```sh
python tools/diagnose_sport_waist_volume.py
```

This prints aggregate per-band and sectional data. It requires the local, hash-verified pack and only already-used dependencies. Main, garment assets and the cost model remain untouched.
