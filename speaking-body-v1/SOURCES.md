# 出どころと許諾

|対象|元と条件|範囲|
|---|---|---|
|人体の基礎、布の断面、三角形、投影と影|[listening-crowd-v1](https://github.com/proofgauge/morphstage/tree/0102158df2a5698896d722df7228a3e1fc8b3928/listening-crowd-v1/src)、MIT|geo.hpp、actor.hpp と render.cpp の数式による生成コードを使用。顔、上体、腕、手、椅子、背景を変更。許諾文は [LICENSE](LICENSE)|
|発声の時刻の取得|[captions-v1](https://github.com/proofgauge/propmesh/tree/a1edfe999238649ad7d66311cc1cf92e50e300d2/captions-v1)、MIT|example.py の合成コールバック部分。例文、話者の設定と配置はこのサンプル専用|
|声と時計|[eSpeak 1.48.15](https://espeak.sourceforge.net/)、GPL 3以降。ローカルの en-us を使用|短い独自の練習文を数式で発声。録音や外部の声は使用しない。voices.py で見本を再生成するときだけ必要。エンジンや辞書本体を含まない|
|比較資料|公開コレクション [371024](https://www.metmuseum.org/art/collection/search/371024) と [436617](https://www.metmuseum.org/art/collection/search/436617)、[Open Access CC0](https://www.metmuseum.org/about-the-met/policies-and-documents/open-access)|手の高さ、胸の前での見え方、指の開き、衣の重なりを目視比較した。画像は組み込まない|
|身ぶり、点の配置、小物、音声と動きの関係、検査、動画と絵|このフォルダの生成式と設定、MIT|撮影・採取した動き、既製の骨格や画像は使っていない|
|実行環境|[Python](https://docs.python.org/3/license.html) は PSF、[NumPy](https://numpy.org/doc/stable/license.html) は BSD 系、[Pillow](https://pillow.readthedocs.io/en/stable/about.html#license) は HPND 系|それぞれ外部の処理系・ライブラリとして使用|
|C++ のコンパイル|[GCC](https://gcc.gnu.org/onlinedocs/libstdc++/manual/license.html) は GPL 3以降。標準ライブラリと libgomp はランタイム例外あり|動作を再生成する際に手元でコンパイル|
|動画|[FFmpeg](https://ffmpeg.org/legal.html)、[libx264](https://www.videolan.org/developers/x264.html) を有効にした GPL ビルド|外部コマンドとして H.264 と AAC を入出力。実行ファイル、コーデック、共有ライブラリの配布なし|

コード、設定、見本の許諾文は LICENSE。外部ツールの入手や利用は各ツールの条件に従う。実行時の通信は不要。
