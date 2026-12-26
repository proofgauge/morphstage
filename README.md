# Wool tunic · Blender 4.5.9 LTS, CPU · 24 fps · metres
Generate assets/gnm locally with the [pinned Morphstage exporter](https://github.com/proofgauge/morphstage/tree/b33712c8facedd6fec6c865a086f899a95612d4a#readme) using official [Google GNM](https://github.com/google/GNM) Body 4.0 weights and license. Copy that directory here or pass --gnm DIR. No model files included.
Input is body.npz with floating array body[frames,37105,3] in GNM order, +Y up, +Z forward. For an example run `python actors.py worker body.npz` (also elder or turn).
`blender -b --factory-startup --disable-autoexec -t 10 --python-exit-code 1 -P robe.py -- body.npz out.npz --width .904 --drop .764 --waist 1.100 --loop`
Width is one flat panel. Drop is below the sash. Waist is inner circumference. Optional --opening .718 --scale 1 --weight .32. Omit --loop except for complete in-place cycles without a duplicate last frame.
Elder uses --width .852 --drop .740 --waist 1.033 --scale .966 --loop. Turn uses --width .865 --drop .872 --waist 1.090 --scale .946.
Each cloth, belt and tails prefix has _vertices[T,N,3], _faces[F,4] and _uv[F,4,2] per quad corner. skin_hits[T,3] records contacts crossing the body. An intersection or abrupt reversal stops export with a zero-based frame number.
`blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P studio.py -- body.npz out.npz view.mp4 --repeat 2` uses FFmpeg with libx264. Use --angle 32 for elder, --angle 94 --repeat 1 for turn. Use fresh output names.
Measured CPU wall seconds per output frame including dressing and checks, excluding rendering, with concurrent jobs on Windows were worker 1.571 (28), elder 2.743 (36), turn 0.924 (40). Walking clips repeat twice.
Code [MIT](LICENSE) © 2026 proofgauge. GNM Body 4.0 [Apache-2.0](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/LICENSE). Retain the applicable notices when redistributing.
