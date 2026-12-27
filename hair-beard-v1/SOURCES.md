# 時代と根拠

記号は `styles.csv` の era 欄と一覧の右下に対応。年代は参考にした作例の範囲を表す。毛の長さ、色、人数比、分け目の寸法は制作上の仮定。どの時代も個々の髪を断定できない。

|記号と時代|観察した資料|取り入れた部分と限界|
|---|---|---|
|J　1世紀のユダヤ|古典文献『ユダヤ戦記』第2巻8章、同時代の書簡『コリントの信徒への手紙一』11章5〜15節。服装・覆いについての記述を参照|額が少し出る頭布、長短の差。書簡は別地域の規範であり、この地の一般的な髪型の記録にはできない。隣接地域の図像から類推した部分が多い|
|R　ローマ|[小型の銅像 248466](https://www.metmuseum.org/art/collection/search/248466) 紀元前1世紀末、[板絵の肖像 547951](https://www.metmuseum.org/art/collection/search/547951) 100〜150年、[帝政期の銅像 247117](https://www.metmuseum.org/art/collection/search/247117) 251〜253年|あごの短い巻き束、額で左右に分かれる子ども用の髪、短い刈り上げ。板絵はエジプト出土。B05は複数の造形から作った整えた巻きひげの型|
|S　7世紀|[東ローマの銀皿 464377](https://www.metmuseum.org/art/collection/search/464377) 629〜630年|浮彫で読める額の厚みと耳の周りの房。図像の人物を再現していない。布とひげは可変例|
|H　中世|[石灰岩の柱像 466311](https://www.metmuseum.org/art/collection/search/466311) 1150〜1160年頃|額の分け目、毛束の波とあご先のまとまり。長い修道士型の長さや二股の程度は仮定|
|N　現代|自作の刈り込み、横流し、立ち上げ、長さの組合せ。比較値は `styles.csv` と `checks.csv`|実在の個人や流行を示さない汎用形。古い時代と同じ中立頭部で試せる|

## 条件

- 館の上記5点は Public Domain 表示のある [Open Access 公開対象](https://www.metmuseum.org/about-the-met/policies-and-documents/open-access) の写真を比較した。画像の公開条件は CC0。古典は章節による事実参照のみ。資料の画像、文章、形状の写しは含まない。
- 毛、布、照明、色、風と動作の式は独自の手続き生成で [MIT](LICENSE)。額の生え際の隙間、毛の流れ、支点と柔らかさをコードから作った。`model.py` と変換手順は同リポジトリの [既存の読み込み処理](https://github.com/proofgauge/morphstage/tree/46b096fc80354992881574da401519d3e6d0cd60/byzantine-soldier-v1) を使用。
- 顔は別途必要な [GNM Body 4.0](https://huggingface.co/google/gnm-v4) の中立形。モデルと [公式の実装](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781) は Apache-2.0。重み、変換メッシュや身体の記録は同梱しない。`runtime.sha256` に変換物の照合値がある。
- 外部実行ソフトは別途導入する。Embree 4 は Apache-2.0、NumPy と SciPy は BSD 系、Pillow は HPND、FFmpeg は使用するビルドの条件に従う。
