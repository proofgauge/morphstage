# 出典と利用条件

| 使用箇所 | 入手先と条件 | 取り扱い |
|---|---|---|
| 変更元 | [Motion People v2 固定版](https://github.com/proofgauge/morphstage/tree/2de30f35e824dd7483b30ab6baaffd7d3fdc6c04/motion-people-v2)、MIT、商用利用可 | 自作コードを継承して変更。比較の旧版にも使用。表示と許諾は LICENSE に保持 |
| 身体 | [GNM Body 4.0](https://huggingface.co/google/gnm-v4) と [公式コード](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781) は [Apache 2.0](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/LICENSE)。商用利用可。再配布時にはライセンスと該当する表示の保持、変更の表示等が必要 | [手順](README.md) で取得し SHA-256 を確認。体形、関節、指、足底を実行時に変形。重み、変換済みモデル、元のコードの配布は含まない |
| 変換・読み込み | [変換器](https://github.com/proofgauge/morphstage/tree/b33712c8facedd6fec6c865a086f899a95612d4a/tools) と [v5](https://github.com/proofgauge/morphstage/tree/8938843a145a4de63bac59687b7c3638ef97249d) は MIT | 読み込み部を v5 の actors.py から移植。著作権表示と許諾文は LICENSE に保持 |
| v1 互換の連結動作と新旧比較 | [PLOS ONE, doi:10.1371/journal.pone.0136043, 表 2](https://doi.org/10.1371/journal.pone.0136043)。[CC BY](https://creativecommons.org/licenses/by/4.0/)、商用利用可、要出典・改変表示 | 通常歩行の 30〜40 歳群と 61〜77 歳群の集計値。屋内歩幅は 70.6 / 66.8 cm に共通の 0.704 倍、身長倍率と体格補正。利き腕振幅は 53.4 / 35.7 度、速歩は 64.6 / 53.9 度、体軸回旋は 6.71 / 4.44 度。全振幅の半分を振動の係数にした |
| v1 互換の膝 | [BMC Musculoskeletal Disorders, doi:10.1186/s12891-023-06301-4, 表 5](https://doi.org/10.1186/s12891-023-06301-4)。[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)、商用利用可、要出典・改変表示 | 女性群の膝可動域 67.63 / 57.84 度の比を足の持ち上げ量に適用し、膝は逆運動学で解く。同研究で男性群は 62.74 / 62.72 度。見本で選んだ傾向を全年齢・性別の標準とはしない |
| 着座の比較 | [The Met, 248141](https://www.metmuseum.org/art/collection/search/248141)、Open Access、[CC0](https://creativecommons.org/publicdomain/zero/1.0/) | 座像の重心と上体を目視で比較。画像は収録していない |
| 基盤 | [Motion Base v1 固定版](https://github.com/proofgauge/morphstage/tree/04c5d26de57578b9077f57c6d362dd9416c1d42d)、MIT、商用利用可 | GNM 読み込み、関節・皮膚変形、接触検査、描画、単体テストを継承して変更。著作権表示と許諾文を LICENSE に保持 |
| 新しい動作と形 | 本パッケージの `route.py`、`pose.py`、 `human.py`、`stride.py`、`cues.py`、`partners.py`、`touch.py`、`studio.py`。自作コード、MIT | 年齢別の比率、足の軌道、姿勢、相互作用、衣服、道具は数式とメッシュ生成。外部の映像、録音、人体計測の個票、モーションキャプチャーは使っていない |

新しい歩行は足裏の回転半径から接地点を決め、三次補間と二関節の逆運動学で計算する。歩幅、足首の角度、頭身は表現上の調整値。新たな配布物は自作の処理と文書、検査表のみ。公式モデルは利用時の別途依存であり、CC0 ではない。既存の集計値とその加工は v1 互換の `score.Walk` および比較対象の説明。論文の著者表示はリンク先にある。`score.Walk` は連結動作用で、`motion.py` の単独動作は `stride.Travel` を使う。

Python 依存は [NumPy](https://numpy.org/doc/stable/license.html) と [SciPy](https://scipy.org/about/) が BSD、[Pillow](https://pillow.readthedocs.io/en/stable/about.html) が HPND。動画は手元の [FFmpeg](https://ffmpeg.org/legal.html) を外部コマンドとして使う。libx264 を有効にしたビルドの配布は GPL の条件に従う。依存パッケージ、エンコーダー、GNM 本体は同梱しない。生成した全頂点列を配布する場合も、元のモデルと各素材の条件を別途確認する。
