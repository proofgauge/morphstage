# 出どころと条件

|種類|出典と範囲|許諾|
|---|---|---|
|三角形の生成、顔の関数、椅子、影と投影|[speaking-body-v1 の src](https://github.com/proofgauge/morphstage/tree/8d6cffeb9ffb809e0a759cc5e94bc15c9e61a27e/speaking-body-v1/src) を元にした形状、顔、投影のコード。geo.hpp、actor.hpp、projection.hpp に収録。髪、頭布、座席の向き、明暗を変更|MIT、[LICENSE](LICENSE)|
|上記の基礎|[listening-crowd-v1 の src](https://github.com/proofgauge/morphstage/tree/0102158df2a5698896d722df7228a3e1fc8b3928/listening-crowd-v1/src)|同じ MIT|
|食卓、手と物、体の各姿勢、動き、点、検査と出力画像|このフォルダの数式とコード。録画や外部の動きの取り込みなし|MIT|
|姿勢の目視比較|The Metropolitan Museum of Art [242038](https://www.metmuseum.org/art/collection/search/242038) 1世紀中頃の浮き彫り。ひじの支点と脚の方向を比較|[Open Access](https://www.metmuseum.org/about-the-met/policies-and-documents/open-access)、CC0。写真は含めない|
|席の重なりと手元|同館 [459131](https://www.metmuseum.org/art/collection/search/459131) 1325年頃、[466370](https://www.metmuseum.org/art/collection/search/466370) 1250〜70年頃。食卓の高さと身ぶりの読みやすさを比較|公開対象と確認した CC0。絵の構図や人物は転用しない|
|水受け、かがみ方|同館 [342717](https://www.metmuseum.org/art/collection/search/342717) 1500〜34年頃、[207627](https://www.metmuseum.org/art/collection/search/207627) 16〜17世紀。足を受ける位置を比較|同上、CC0|
|数値処理、画像の保存|[Python](https://docs.python.org/3/license.html)、[NumPy](https://numpy.org/doc/stable/license.html)、[Pillow](https://pillow.readthedocs.io/en/stable/about.html#license)|PSF、BSD、MIT-CMU|
|ビルド|[GCC と標準ライブラリ](https://gcc.gnu.org/onlinedocs/libstdc++/manual/license.html)、[libgomp](https://gcc.gnu.org/onlinedocs/libgomp/Copying.html)|GPL 3以降、実行時ライブラリの例外あり|
|動画|[FFmpeg と ffprobe](https://ffmpeg.org/legal.html)、[libx264](https://www.videolan.org/developers/x264.html)|GPL 構成。外部の実行ファイル等の同梱なし|

年代、生活様式を限定する実測資料として後代の絵を用いていない。資料を参照しなくても生成、検査、比較はオフラインで動く。
