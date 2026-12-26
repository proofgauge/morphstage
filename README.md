# Morphstage motion wardrobe · CPU · 24 fps · metres
Build [GNM Body 4.0](https://github.com/google/GNM) locally with the [pinned exporter](https://github.com/proofgauge/morphstage/tree/b33712c8facedd6fec6c865a086f899a95612d4a#readme). Use Blender 4.5.9, Python with NumPy and FFmpeg on PATH.
Pass body.npz with float body[T,37105,3] in GNM order, +Y up, +Z forward. Put the export in assets/gnm or add `--gnm DIR`. Use new output paths.
`blender -b --factory-startup --disable-autoexec -t 10 --python-exit-code 1 -P wardrobe.py -- body.npz wardrobe.csv clothes.npz --look 13 --floor 0 --report frames.csv`
Choose rows 1–10 for tunics, 11 for a 2.6 × 1.6 m mantle, 12 for a 2 × 1.1 m veil, or 13 for a tighter sash. [14–29](wardrobe.csv) include [sleeve and knot variants](men-ten.png) and [four veils](four.png). Add `--seat .309` for the fixed bench, `--loop` for cycles or `--lead .9` for arm preparation.
Outputs include robe, belt with ties and optional mantle or veil. Each has _vertices[T,N,3], _faces[F,4] and _uv[F,4,2]. Errors report the first bad frame, starting at zero.
`python examples.py prayer work --views --film --chart` recreates the prayer and [ten looks](ten.png). Use `all` with a fresh directory for all [16 samples](examples.csv).
See [motion results](motion-results.csv), [every frame](checks.csv), [film checks](films.csv) and [reproduction notes and limits](NEXT.md). Wall time includes checks and excludes rendering.
[MIT](LICENSE) © 2026 proofgauge. [Google GNM Body 4.0 license](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/LICENSE) Apache-2.0. Retain applicable notices. Model weights and body arrays are excluded.
