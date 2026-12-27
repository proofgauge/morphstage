# 7世紀コンスタンティノポリスの衣服 v2

[直し方](直し方.md) ・ [比較図と動画の ZIP](preview/robe-7c-v2.zip) ・ [使い方とNPZの仕様](seventh/README.ja.md) ・ [史料と制作上の選択](seventh/SOURCES.ja.md) ・ [動作別の検査表](seventh/results.csv) ・ [全コマの検査表](seventh/frames.csv) ・ [残る課題](seventh/LIMITS.ja.md)

修道士、司教、皇帝と高官、兵士の衣服を、GNM Body 4.0 の2身長、24 fps で生成します。下記 v5 の使い方は比較再生用に残しています。

# Morphstage v5 · 24 fps · metres · CPU cloth
Build [GNM Body 4.0](https://github.com/google/GNM) locally with the [exporter from main](https://github.com/proofgauge/morphstage/blob/b33712c8facedd6fec6c865a086f899a95612d4a/tools/export_gnm.py). Use Blender 4.5.9, Python with NumPy and FFmpeg.
Supply body.npz with floating body[T,37105,3] in GNM order, +Y up and +Z forward. Put model files in assets/gnm or add `--gnm DIR`. Use fresh output names.
`blender -b --factory-startup --disable-autoexec -t 10 --python-exit-code 1 -P wardrobe.py -- body.npz wardrobe.csv clothes.npz --look 31 --floor 0 --report frames.csv`
Choose a [look](wardrobe.csv). Rows 30, 31 and 32 use 3, 6 and 10 cm sashes, 11 adds the shoulder wrap and 12 adds a head covering. Use `--seat .44` for the chair, `--seat .309` for the bench or `--loop` for a cycle.
The NPZ contains robe, belt including ties and optional mantle or veil with _vertices[T,N,3], _faces[F,4] and _uv[F,4,2]. Failed checks stop export and identify the zero-based frame.
`python examples.py chair work --views --film` builds a local example. See [motions](examples.csv) and [instructions](METHOD.md) for materials, matching v4 plates and contacts.
[Results by motion](motion-results.csv) · [Every frame](checks.csv) · [Visible cloth](shells.csv) · [CPU time](timings.csv) · [Sashes](widths.csv) · [Material response](materials.csv) · [Extra measurements](fit-review.csv) · [Ten bodies](cast-results.csv)
[MIT](LICENSE) © 2026 proofgauge. [Google GNM Body 4.0](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/LICENSE) is Apache-2.0. Keep applicable notices. Model weights and body data are excluded.
