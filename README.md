# Morphstage v4 · CPU cloth · metres · 24 fps
Build [GNM Body 4.0](https://github.com/google/GNM) locally with the [exporter from main](https://github.com/proofgauge/morphstage/blob/b33712c8facedd6fec6c865a086f899a95612d4a/tools/export_gnm.py). Use Blender 4.5.9, Python with NumPy and FFmpeg.
Supply body.npz with floating body[T,37105,3] in GNM order, +Y up and +Z forward. Put model files in assets/gnm or add `--gnm DIR`. Use fresh output names.
`blender -b --factory-startup --disable-autoexec -t 10 --python-exit-code 1 -P wardrobe.py -- body.npz wardrobe.csv clothes.npz --look 13 --floor 0 --report frames.csv`
Use [rows 1–10](wardrobe.csv) for tunics, 11 for a 2.6 × 1.6 m mantle, 12 for a 2 × 1.1 m veil, 13 for stronger tension and 14–29 for fit studies. Add `--seat .309` for the fixed bench or `--loop` for cyclic input.
The NPZ contains robe, belt including ties and optional mantle or veil with _vertices[T,N,3], _faces[F,4] and _uv[F,4,2]. Failed checks stop export and identify the zero-based frame.
`python examples.py prayer work --views --film` builds a local sample. See [all clips](examples.csv) and [reproduction steps](METHOD.md) for three-version plates and independent checks.
See [results](motion-results.csv), [every frame](checks.csv) and [ten generated bodies](cast-results.csv). CPU times include the fit and checks, excluding rendering.
[MIT](LICENSE) © 2026 proofgauge. [Google GNM Body 4.0](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/LICENSE) is Apache-2.0. Keep applicable notices. Model weights and body data are excluded.
