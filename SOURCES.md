# 形と動きの出典

| 用途 | 出典と利用条件 | 使用範囲 |
|---|---|---|
| 手の表面 | [GNM Body 4.0](https://huggingface.co/google/gnm-v4) と [公式コード](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781) は [Apache 2.0](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/LICENSE)。商用利用可 | 利用者の環境で重みを検証し、右手から前腕の一部を抽出。手首の向きと輪郭を整え、関節・皮膚・爪を作る。元データを含めていない。モデルや加工データを再配布するときはライセンス本文、該当する通知の保持と変更の表示等を確認する |
| 変換・読み込み・交差検査 | [変換器](https://github.com/proofgauge/morphstage/tree/b33712c8facedd6fec6c865a086f899a95612d4a/tools)、[v5](https://github.com/proofgauge/morphstage/tree/8938843a145a4de63bac59687b7c3638ef97249d)、[表面検査](https://github.com/proofgauge/morphstage/tree/04c5d26de57578b9077f57c6d362dd9416c1d42d) は MIT | v5 の読み込み処理を移植。表面検査に別の面との交差と点から面までの距離を追加。著作権表示と許諾文は LICENSE に保持 |
| 解剖 | [Anatomy of the Human Body 第20版](https://en.wikisource.org/wiki/Anatomy_of_the_Human_Body)、1918年、上肢の体表解剖、pp.1325–1329。米国でパブリックドメイン | 中指の付け根の突出、手背の伸筋腱、母指球・小指球、手首と掌のしわの位置関係を参照。図版や本文の転用なし |
| 寸法 | [Scientific Reports, 2025, 表2、著者一覧・原典](https://doi.org/10.1038/s41598-025-15447-1)、[全文](https://pmc.ncbi.nlm.nih.gov/articles/PMC12457649/)、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。出典と変更を示して商用利用可 | エジプト群の男女各50人の右手の集計値を cm から mm に換算。下記の平均値から長さ、幅、指ごとの比率を算出した |
| 外観の照合 | [手の甲](https://commons.wikimedia.org/wiki/File:Right_hand_back_against_wall.jpg) と [手のひら](https://commons.wikimedia.org/wiki/File:Right_hand_palm_against_wall.jpg)、[CC0](https://creativecommons.org/publicdomain/zero/1.0/) | 盛り上がり、爪の縁、しわの見え方を目視比較。写真を収録せず、テクスチャにも使っていない |
| 描画 | [Embree 4](https://github.com/RenderKit/embree)、Apache 2.0。動画は別途インストールした [FFmpeg](https://ffmpeg.org/legal.html) の libx264 対応版を起動 | 交差判定と動画圧縮に使用。ライブラリ、エンコーダー本体の同梱なし |

## 寸法を反映する方法

| 群 | 手長 | 手幅 | 親指 | 人差し指 | 中指 | 薬指 | 小指 |
|---|---:|---:|---:|---:|---:|---:|---:|
| m | 184.4 | 87.5 | 62.8 | 71.9 | 80.5 | 74.7 | 59.1 |
| f | 173.3 | 78.0 | 58.8 | 70.1 | 79.8 | 69.9 | 54.8 |

手長は手首のしわから中指の先、指長は皮膚のしわから先までの距離。骨の長さの実測値とは異なる。`anatomy.py` は手長と手幅を全体の倍率に使い、指長は手長比で正規化して各指に反映する。さらに体格と乱数種で個人差を加える。表は一つの成人標本についての値で、年齢や地域全体を代表しない。

年齢による皮下の凹凸と色、仕事による硬さ・乾燥、指の角度、動作の時間、小物の寸法、照明は描画用の設定。外部の動作記録は使わず、指の曲げ方と接触をコードで計算する。
