# 出典と利用条件

| 対象 | 出典と条件 | 使用範囲 |
|---|---|---|
| 歩行の時間と寸法 | [実測データの識別子](https://doi.org/10.5281/zenodo.13030)、[権利情報](https://api.datacite.org/dois/10.5281/zenodo.13030)、[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 商用利用可。試行020の外乱なし区間120周期の集計から、左右で1周期の頻度約1.075 Hz、周期当たりの移動約1.115 m、左右のかかとの間隔約0.176 mを基準にした |
| 数値の確認方法 | [原報](https://doi.org/10.7717/peerj.918)、[対応する集計図](https://github.com/csu-hmc/perturbed-data-paper/blob/132c024dca47897ebaaab44a91111b5965b28c73/figures/unperturbed-perturbed-boxplot-comparison.pdf) | 上記の公開データについて U の中央値を目盛りから概読。生の時系列を再処理した値ではない。図や本文、記録した人物の点列は収録していない |
| 地面、道、姿勢、歩行点、検査と表示 | 本フォルダのコードとその計算結果。[MIT](LICENSE) | 商用利用、変更、再配布可。複製や重要な部分には権利表示と許諾文を保持する。平地以外の動作と各補正量は計算による設定 |
| 身体の読み込み、変形と描画の基礎 | [Motion People v3](https://github.com/proofgauge/morphstage/tree/14677afe2ab5ae0ccdb29ef16806b0a1f77a1689/motion-people-v3)、[v5](https://github.com/proofgauge/morphstage/tree/8938843a145a4de63bac59687b7c3638ef97249d)、MIT | 既存のコードから読み込み、体格、関節、指、頂点、描画用の処理を移植。足底と影を変更。著作権表示と許諾文を LICENSE に保持 |
| 確認用の身体モデルと変換器 | [Google GNM Body 4.0](https://huggingface.co/google/gnm-v4)、[公式コードとライセンス](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781)、Apache 2.0。既存の [変換器](https://github.com/proofgauge/morphstage/tree/b33712c8facedd6fec6c865a086f899a95612d4a/tools) は MIT | 商用利用可。既存の実行環境でローカル変換した体を動作確認に使用。重み、網目、変換データ、公式配布コードは本フォルダに含めない。これらを別途再配布する場合は、公式 LICENSE、該当する第三者の表示、変更の表示を保持する |
| 姿勢の目視参照 | [The Met 248466](https://www.metmuseum.org/art/collection/search/248466)、[Open Access](https://www.metmuseum.org/policies/image-resources)、CC0 対象画像 | 重心と立ち姿の参照のみ。図像、写真、形状は取り込んでいない |

## 外部の道具

| 道具 | ライセンス | 用途 |
|---|---|---|
| [Python](https://docs.python.org/3/license.html) | PSF | 入出力と制御 |
| [NumPy](https://numpy.org/doc/stable/license.html)、[SciPy](https://scipy.org/about/) | BSD 系 | 幾何計算、曲線、最適化、距離検査 |
| [Pillow](https://pillow.readthedocs.io/en/stable/about.html#license) | HPND 系 | 高さ画像の読み書きとフレーム合成 |
| [GCC](https://gcc.gnu.org/onlinedocs/libstdc++/manual/license.html)、[GNU Make](https://www.gnu.org/software/make/) | GPL、GCC ランタイム例外あり | 共有ライブラリのローカルビルド |
| [FFmpeg](https://ffmpeg.org/legal.html)、[x264](https://www.videolan.org/developers/x264.html) | FFmpeg は構成により LGPL または GPL。使用した libx264 有効構成は GPL | 別プロセスで無音動画を符号化。外部の実行形式は同梱しない |

いずれも商用利用可。ツール本体を別に再配布する場合は各ライセンスの条件を確認する。映像の圧縮方式に関する地域別の権利は別に扱う。

## 手元での変換

変換済みの一式があればこの作業は不要。上表の固定版の公式コードを `GNM`、公式の重みを `gnm_body.npz`、変換器を含む本体を `exporter` に用意した場合の例。変換器の依存パッケージはその版の案内に従う。公式の完全な LICENSE を使用する。

```sh
echo '262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353  gnm_body.npz' | sha256sum -c - &&
PYTHONPATH="$PWD/GNM" python exporter/tools/export_gnm.py --weights gnm_body.npz --license-file GNM/LICENSE --out assets/gnm
```

検証に使った変換結果の SHA-256 は次のとおり。

```text
f17d2381248c8af9d62ee356dc7a9e476147c30fd9978987564a406a9c6ffc2b  body.json
fcb0ca4f963c60c22fad5a6948810415069645cbd9eb75e47c742150d2109ce8  body.bin
bb435cb223ef68f107b9bc09e11a51221a8f9b504c9097b70408f78a87c322e4  parts.bin
2c7c400d75f8000915270c0a6bbad0ec0ef1825f4f50aa2dad9ca56b284ac017  rig.json
```
