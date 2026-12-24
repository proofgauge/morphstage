# Continuous source ocular material boundary — research HOLD

25 December 2026 JST. Source: [official GNM Body 4.0 pinned repository](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781); locally verified SHA-256 from the existing pack preparation. No third-party photograph, texture, geometry, or source-derived numeric array is committed.

The original rendered pupil has obvious triangle-shaped corners because the one-face/one-material mapping uses majority vertex labels. The original source has exactly 49 pupil, 96 iris ring and 240 sclera vertices per eye. Fitting a corneal center and using the original pupil group direction gave two disjoint angular gaps. In the tested template, a shared pupil boundary 13.737° and iris boundary 22.331° preserve **every** original eye vertex label; no triangles or vertices are edited. A narrowly smoothed shader boundary combines the same three authored BSDFs in local rest optical coordinates. It is an idealized circular optical boundary, not a simulation of pupil dilation, individual iris texture, physical refraction, or medical anatomy.

Actual matched CPU Blender portrait at 1024², 24 samples, same actor, camera, light, seed, fixed eye pose yaw +5°/flex +3°. Previous eye-bind candidate pack used in both. At frame zero, the triangle-shaped pupil silhouette disappeared, while the eye mesh coordinates/indices remained byte-identical. Remaining worst faults: (1) solid flat iris lacks measured radial material variation, (2) skin/mouth/eyelid still look synthetic, (3) new shader is a Blender diagnostic only; Studio parity and full motion/expressions remain untested. No artistic pass or main adoption.

The separate pore-only experiment at illustrative 700 sites/m and prior 20µm bump scale was compared against the same primary reference's real photograph (Weyrich et al. [2006, page 4 Fig. 5](https://cgl.ethz.ch/Downloads/Publications/Papers/2006/Wey06/Wey06.pdf), and [Flament et al. 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4337418/) cheek pore variation in women, not extrapolated to this actor). Root observed slight dots on the cheek, but they do not overcome wax-like skin. A matched 1024² cheek window had mean absolute encoded channel difference 0.19/255, p99 2/255. Held as visually insufficient; not a measured-person material.

Reproduce locally using the verified official runtime including the pupil and ocular bind extensions:
```sh
python -m pytest tests/test_eye_optical_coordinates.py -q
python tools/render_eye_optical_boundary.py --pack /private/verified-pack --out /private/new-output
```
The output is private diagnostic only. Do not add generated assets to Git. Measured CPU render time: optical candidate 3m18s; separate pore pair 6m17s under concurrent CPU work. Source and setup time not separately timed. No new packages.

## One bounded radial pigment study — HOLD

Direct comparison photos, inspected 25 December 2026 JST: [Larsson et al., Molecular Vision 2004 Fig. 5](https://www.molvis.org/molvis/v10/a98/larsson-fig5.html) and the annotated [Eye 2021 Fig. 1 photograph](https://www.nature.com/articles/s41433-021-01809-2). They show fine irregular radial streaks, nonuniform outer rims and varying inner/outer regions rather than a flat uniform disk. No photographs, images or individual patterns were copied.

The optional diagnostic `--radial-study` uses only bounded, invented albedo modulation around the existing authored iris color, with angularly elongated noise and an irregular collarette/outer fade. It does not claim measured reflectance, specific ancestry, modeled crypt anatomy or light-induced pupil response. No change to the source masks, mesh or pupil boundary. Actual same actor/camera/seed, CPU 1024², 24 samples (render elapsed 5m55s at two render threads under concurrent work). Compared with the continuous boundary control, encoded-channel mean absolute differences in left and right eye windows were 0.2602 and 0.4476/255, p99 3 and 4/255; a cheek control region was exactly unchanged. Direct visual review: faint variation is visible, but the iris remains too dark and disk-like to resemble the reference photos. Do not call this a material or artistic pass; retain the separate continuous-boundary improvement and reject this as sufficient realism.

Reproduce with the previous diagnostic command adding `--radial-study`. No dependency added, no raw data, no runtime changes. The recorded image used the same angular thresholds as the centered fit now in the reusable helper; numerical calibration and script syntax are checked, but the exact shared-script entry has not been separately re-rendered.
