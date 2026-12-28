# 由来と利用条件

| 内容 | 由来と利用条件 | 用途 |
|---|---|---|
| 顔、立体の小さな部品、画面への投影、影、動画検査の一部 | [既存の生成コード](https://github.com/proofgauge/morphstage/tree/0102158df2a5698896d722df7228a3e1fc8b3928/listening-crowd-v1) の src/actor.hpp、geo.hpp、render.cpp、proof.py。MIT、[許諾文](LICENSE) | 生成式を取り出し、身長、歩行中の首の向き、肩掛け、遠方の軽い顔、路面、視線検査に合わせて変更 |
| 歩行、衣、街並み、道具、動画と点の表 | ここにある生成コード。MIT | モーションキャプチャー、写真の貼り込み、外部モデル、音声なし |
| 市の奥行きと手前の人物、二人の向きと荷の持ち方 | [版画 416877](https://www.metmuseum.org/art/collection/search/416877) と [版画 391271](https://www.metmuseum.org/art/collection/search/391271)。公開資料で isPublicDomain が真。[Open Access](https://www.metmuseum.org/about-the-met/policies-and-documents/open-access) の画像は CC0 | 作業中に絵を横に並べて見比べた。人物の間隔と荷の見え方だけを参考にし、画像・衣装・建物を取り込んでいない |
| 動作の計算、静止画 | [Python](https://docs.python.org/3/license.html) は PSF、[NumPy](https://numpy.org/doc/stable/license.html) は BSD 3条、[Pillow](https://pillow.readthedocs.io/en/stable/about.html#license) は HPND | 実行環境に必要。個々のライブラリは同梱しない |
| コンパイル、並列処理 | [GCC](https://gcc.gnu.org/onlinedocs/gcc/Copying.html) は GPL v3 以降、[libgomp などの実行時ライブラリ](https://www.gnu.org/licenses/gcc-exception-3.1.html) は対象に応じて例外あり | g++、OpenMP。バイナリは同梱しない |
| 無音動画の書き出し、確認 | [FFmpeg・ffprobe](https://ffmpeg.org/legal.html) は構成により LGPL または GPL。使用した libx264 対応版は GPL、[x264](https://www.videolan.org/developers/x264.html) は GPL v2 以降 | 手元のコマンドを呼ぶ。エンコーダーの配布なし |

入力の人と場所は数式で作った仮のもの。人の番号は合成した配列の添字に由来する。生成から検査まで通信、認証、課金を必要としない。
