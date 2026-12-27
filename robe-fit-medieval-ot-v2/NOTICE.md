# 出どころと利用条件

|対象|出どころ|条件と扱い|
|---|---|---|
|中世38着と試着体の原型、素材生成、描画と判定の基盤|[robe-medieval-v1 固定版](https://github.com/proofgauge/morphstage/tree/cfe771168f23a842172ab655c7a426032875f37b/robe-medieval-v1)|MIT。コードの写しを改造。LICENSE を保持|
|古代21着、刺繍、装身具、冠|[clothes-old-testament-v1 固定版](https://github.com/proofgauge/morphstage/tree/afe73e6fc28b5cb8419dfdfe67d6fa113107ff84/clothes-old-testament-v1)|MIT。コードによる衣装とその生成規則を継承|
|額板の文字|上記古代版の生成結果。元の版の字形の由来は [Noto Sans Hebrew](https://github.com/google/fonts/tree/main/ofl/notosanshebrew)（SIL OFL 1.1）|既存の立体の四角形の座標だけを src/plate.csv に記録。フォントファイル、マスク、字形生成器は含めない|
|型紙の改訂、試着、画像、動画|このディレクトリのコード|MIT。GLB と画面の素材は全て手続き生成。試着用の寸法、人物の比率、年代差、染色の強さは作画上の設定|
|織り、縁取り、革、輪、ひも|src/materials.py、乱数種417、6組の色と接線空間法線|同上。頂点色は線形。画像テクスチャは各256角|
|参考図の権利|[Cleveland Museum of Art 公開方針](https://www.clevelandart.org/open-access) と [API](https://openaccess-api.clevelandart.org/)|下の各番号は API で cc0=1 および share_license_status が CC0 であることを確認してから目視した。画像は配布物に含めず、トレースにも使っていない|

|参考番号|見比べた部分|条件|
|---|---|---|
|[1971.103](https://www.clevelandart.org/art/1971.103)|肩から腕へ続く外套、司教冠|CC0|
|[2006.8](https://www.clevelandart.org/art/2006.8)、[1953.145.6](https://www.clevelandart.org/art/1953.145.6)|冠、肩口、裾、旅の衣服の重なり|CC0|
|[1972.46](https://www.clevelandart.org/art/1972.46)、[1928.653](https://www.clevelandart.org/art/1928.653)|平らにした長衣と袖の接続、縁の織り幅。時代の異なる布を含む|CC0|
|[1960.56](https://www.clevelandart.org/art/1960.56)|縞の頭巾、腰布と膝、肩を下ろした姿勢|CC0|
|[1943.246](https://www.clevelandart.org/art/1943.246)、[1943.279](https://www.clevelandart.org/art/1943.279)|裾と足のひも、頭飾りの横からの高さ|CC0|

比較図左側の旧版も上記の生成済みメッシュを同じ描画コードで描き直した。撮影画像、生成画像サービスの出力、外部の人物モデル、音声はいずれも含めていない。寸法と動きは制作上の推定で、特定の遺品の寸法や個人を復元したものではない。
