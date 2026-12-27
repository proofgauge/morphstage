# 生成に使ったもの

絵と立体は手続き生成。外部の画像、動画、人体メッシュ、学習済みの重みは配布物にも入力にも含まない。下の部品から数値と必要な計算を選び、群衆用に軽い輪郭を組み立てた。上流のレンダラーとは頂点の番号も密度も異なる。

| 元の公開版 | 取り込みと変更 | 条件 |
|---|---|---|
| [delivery-motion-base-v1](https://github.com/proofgauge/morphstage/tree/04c5d26de57578b9077f57c6d362dd9416c1d42d) | rig.py のベクトル計算、score.py の Step と Walk、pose.py の solve を src/bases.py に抜粋。歩行時計と立ち止まりを各人でずらす。関節出力は joints.py | MIT、[許諾文](LICENSE) |
| [delivery-v5](https://github.com/proofgauge/morphstage/tree/8938843a145a4de63bac59687b7c3638ef97249d) | wardrobe.csv の仕立て寸法、袖、帯、色。着丈の換算と上布の配色は src/actor.hpp と src/cast.py | MIT、同上 |
| [delivery-robe-7c-v2](https://github.com/proofgauge/morphstage/tree/7636aaf1ff18739da8ac6cb5ecc2749da1a54927) | actors.py の soft、seventh/cut.py の folds と seventh/vestments.py の gathering を抽出。縦17段×周64点の変位を作り、衣の厚みと方向に合わせて調整 | MIT、同上 |
| [delivery-head-v8](https://github.com/proofgauge/morphstage/tree/f6c1e80836297923b591e5c9febbf2eb4755e185) | people.py の sample と anatomy.py の表情・まぶた計算。肌の色は独自の色指定。顔面の起伏、ひげ、髪は寸法から別途生成 | MIT、同上 |
| [80席の接続位置](https://github.com/clarityframework/bible-props/blob/3c2035ed574aad1b4cf810d1ce3cada27e64e806/constantinople/hall/seats.json) | 指定部品の位置と向きの数値、取付高さ、接続IDだけを床基準に換算。椅子、床、柱、窓を座標に合わせて独自に構築 | 接続用の数値。上流の美術やコードには再配布許諾を仮定せず、同梱しない |
| [資料 437214](https://www.metmuseum.org/art/collection/search/437214)・[資料 264640](https://www.metmuseum.org/art/collection/search/264640) | 上体の重なり、手の置き方、聞き手の向きの比較のみ。画像の使用なし | 公開 API の isPublicDomain が真、[Open Access](https://www.metmuseum.org/about-the-met/policies-and-documents/open-access) の CC0 画像 |

C++17 のメッシュ、照明、投影、接触検査、床模様、衣の縁飾りは数式から作成。広間と道は動きを見るための簡易背景で、建物の復元資料には使えない。
