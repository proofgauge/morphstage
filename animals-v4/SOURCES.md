# 形と数値の出典

|対象|参照先と条件|適用した範囲|
|---|---|---|
|変更したコード|同じリポジトリの [第3版](https://github.com/proofgauge/morphstage/tree/e844429cdb3eead43005732b2e92c9c61b12bf05/animals-v3)、[第3版の条件](https://github.com/proofgauge/morphstage/blob/e844429cdb3eead43005732b2e92c9c61b12bf05/animals-v3/LICENSE.md)|既存の数式、体格、歩行と描画器を作業用に複製。脚、被毛の固定と照明、荷、歩幅、群れ、計測と比較の処理を改訂。配布範囲は [LICENSE](LICENSE) を参照|
|比較用の形状|同じリポジトリの [第2版](https://github.com/proofgauge/morphstage/tree/997ad7bfeb22d8fc19a9e3d10fc0c673013a89d3/animals-v2) および上記第3版|旧版の環境を分けて同じ向きと距離から再描画。旧版の写真・動画・書き出し済み立体の読み込みはない|
|羊の基準値|[体格](https://doi.org/10.1155/tswj/9028576) CC BY 4.0、[歩行](https://doi.org/10.1186/1746-6148-8-87) CC BY 2.0、[運動学](https://doi.org/10.3389/fbioe.2024.1370101) CC BY 4.0|先行版で採った体高0.65 m、前脚と後脚の支持比0.589と0.619を引き継いだ。関節の横幅と毛束の比率は造形上の調整|
|ロバの基準値|[体尺 表4](https://doi.org/10.3390/ani16020207)、[胸腰椎 表2](https://doi.org/10.3389/fvets.2024.1322921)、各 CC BY 4.0|先行版の体高1.152 m、基準体重185 kg、胸18・腰5を維持。荷による12 mmの沈み、上下の位相差と歩幅倍率は設計値|
|共通の歩幅|[Nature 261 (1976)](https://doi.org/10.1038/261129a0) に由来する既存の経験式|同じ脚の接地から次回接地までの長さの推定。後脚と前脚の接地順と足先軌道の式を維持した|
|形を確かめるための目視|クリーブランド美術館の [1954.402](https://www.clevelandart.org/art/1954.402)、[1956.294](https://www.clevelandart.org/art/1956.294)、[1925.572](https://www.clevelandart.org/art/1925.572)、[1943.622](https://www.clevelandart.org/art/1943.622)。公開目録の表示は [CC0](https://creativecommons.org/publicdomain/zero/1.0/)|羊の腹からの毛の下がり方、群れの姿勢、ロバの後脚と荷の位置を並べて観察。画像の画素・輪郭・測定値は使わない|

外部の画像、形状、動作記録は組み込んでいない。形は数式・疑似乱数・同じリポジトリの規則から作る。被毛は立ち姿の三角形に重心座標を持ち、関節の角度から向きを計算する。実行環境のライセンスは [LICENSE](LICENSE) に記載。
