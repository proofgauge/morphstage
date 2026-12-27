# Motion Base v1

GNM Body 4.0 の全頂点を、動きの指定から 24 fps で生成する。人物ごとに動作を指定し、検査を通った頂点列を NPZ 形式で保存できる。動きの見本は手元で生成できる。

## 最初の一回

Linux、Python 3.12、C++17 の g++、make、git、curl が必要。動画を書き出す場合は libx264 付き FFmpeg も用意する。初回だけ公式の重みを取得してローカルで変換する。[出典と利用条件](SOURCES.md) を参照。作業場所に 2 GB 以上の空きがあるとよい。

```sh
git clone --depth 1 --branch delivery-motion-base-v1 https://github.com/proofgauge/morphstage.git motion
cd motion
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r export-requirements.txt
make
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p work
git init -q work/GNM
git -C work/GNM fetch --depth 1 https://github.com/google/GNM.git 69a73d4e70c0daacdb2af9e71cc8e52260868781
git -C work/GNM checkout --detach FETCH_HEAD
git init -q work/exporter
git -C work/exporter fetch --depth 1 https://github.com/proofgauge/morphstage.git b33712c8facedd6fec6c865a086f899a95612d4a
git -C work/exporter checkout --detach FETCH_HEAD
curl -fL --retry 3 https://huggingface.co/google/gnm-v4/resolve/main/v4_0/gnm_body.npz -o work/gnm_body.npz
echo '262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353  work/gnm_body.npz' | sha256sum -c - &&
PYTHONPATH="$PWD/work/GNM" python work/exporter/tools/export_gnm.py --weights work/gnm_body.npz --license-file work/GNM/LICENSE --out assets/gnm
```

すでに同じ変換済みの `body.json`、`body.bin`、`parts.bin`、`rig.json` がある場合は、`requirements.txt` の依存だけを入れ、`make` 後に `export GNM_DIR=assets/gnm` の右辺に変換済みファイルのあるディレクトリを指定する。単発では `--gnm` が優先。別のシェルでは仮想環境を有効化し、上のスレッド数も再設定する。

## 書き出す

```sh
python motion.py write --seconds 7.3 --height 1.68 --age 70 --seed 4 body.npz --report work/write.csv
python motion.py joined --age 75 work/arrival.npz
python motion.py 'walk:5.5,stop:3,sit:3.5,write:8' --age 25 work/other.npz
python motion.py 'sit:4,rise:4' --seat ground work/floor.npz
python motion.py give --prop jar --seconds 2.5 --weight 73 work/give.npz
python motion.py listen --target 0 1.54 1.6 work/listen.npz
```

ファイル名は毎回新しいものを使う。親ディレクトリは先に作る。検査に落ちた場合は NPZ を確定せず、指定があればコマ別 CSV に失敗箇所を残す。容量は 1 秒あたり約 10.7 MB、20 秒で生成中は約 430 MB 必要。

| 動き | 名前と使い分け |
|---|---|
| 待機・起立 | `wait` `stand`。呼吸、目線、頭、体幹の位相をずらす。座位から `stand` で起立 |
| 移動 | `walk` `cane` `load` `hurry` `turn`。どれも両脚支持で終了。`--turn` は度で既定 70、負方向も指定可。`stop` で間を取る |
| 着座 | `sit` `rise`。`--seat chair` は 44 cm、`stone` は 30.9 cm、`ground` は床 |
| 膝立ち | `kneel:4,pray:3,bow:3,getup:4`。`bow` 単独は立位のお辞儀 |
| 机 | `write` `page` `unroll`。単独では着座から始まる |
| 手 | `hold` `give` `receive` と `--prop cane/scroll/book/lamp/jar/cloth/bread` のうち一つを併用。順に杖、巻物、本、灯、つぼ、布、パン |
| 対話 | `talk` `listen`。`--target X Y Z` は相手の目の位置。単位 m。二人を向かい合わせる例は `reel.py` の `duet` |
| 注視 | `lookback` `distance` `lookup` |
| 連続 | `joined` は歩行、停止と方向転換、着座、筆記の 20 秒。動きと秒数の列も指定可 |

身長は `--height` で 1.45〜2.05 m、年齢は `--age` で 18〜100 歳、体重は `--weight` で 36〜130 kg、`--seed` は非負の整数。既定は 1.70 m、25 歳、68 kg、4。身長は基準体の倍率、体重は胴と歩幅、個人番号は呼吸や仕草の位相に効く。杖歩行は年齢指定にかかわらず高齢側の型を用いる。

単独の秒数は `--seconds` で既定 4 秒。連続指定は各区間ごとに秒数 × 24 を最も近い整数に丸める。各区間は 12 コマ以上、支持を変える動きは 32 コマ以上。歩行から直接いすを横切らないよう `stop` を 2.2 秒以上挟むと、その場で 90 度向きを変える。机仕事の前に座り、再び歩く前に立つ。極端に短い歩行や旋回には余裕を持たせる。確認済みの組合せは [cases.py](cases.py)。

## 出力

`numpy.load(path, allow_pickle=False)` で読める。`body` は float32 の [コマ数, 37105, 3]、m、Y 上、開始時の前が +Z、床が y=0。`fps` は 24。`delivery-v5` の `wardrobe.read(path)` にそのまま渡せる。7.3 秒の例は 175 コマ。`scale` は身長 / 1.708。ほかに `action`、`prop`、`joints`（64 関節の位置、指の変形前）、`contacts`（−X、+X 側の接地）、`object_position`、`object_axes`（持ち物の中心と回転、基底は列）を格納する。目と指の最終的な変形は `body` を使う。机や椅子の描画例は `studio.py` にある。

## 再検査と見本の生成

```sh
mkdir -p work
python -m unittest -v
python verify.py work/checks.csv --jobs 4 --detail work/frames
python verify_grips.py work/grips.csv
python reel.py work/show
```

`verify.py` は `--only joined walk` のように絞れる。`reel.py work/show 0 9` なら手の拡大と 20 秒版だけを作る。出力先の同名の見本は上書きする。付属の集計は [checks.csv](checks.csv) と [grips.csv](grips.csv) にある。

## 手元で作る見本の番号

無音、768 × 576、24 fps。頭部には方向を読むための小さな起伏だけを残し、顔の細部を隠した。01〜08 は短い動作ごとにカットが切り替わる。09 は 480 コマの連続動作。手は同じ時刻の左右からの拡大を並べた。

| 番号 | 時間・内容 | 年齢（登場順） |
|---|---|---|
| 01 | 10 秒の待機、立位 | 25、75 |
| 02 | 通常歩行、杖、荷物、急ぎ足、方向転換。各 4 秒 | 25、75、25、25、25 |
| 03 | いす、石、床に座って立つ | 25、75、25 |
| 04 | 膝立ち、祈り、お辞儀、起立 | 75 |
| 05 | 筆記、ページめくり、巻物を開く | 25 |
| 06 | 杖を持つ、巻物を渡す、本を受け取る、灯を持つ、つぼを渡す、布を受け取る、パンを渡す | 75、25、75、25、25、75、25 |
| 07 | 4 秒で話し手と聞き手が交代 | 左 25、右 75 |
| 08 | 振り返る、遠くを見る、見上げる | 25、75、25 |
| 09 | 0 秒から歩く。5.5 秒に止まって向きを変え、8.5 秒から座り、12 秒から書く | 75 |

## 全コマの検査

身長 1.55、1.70、1.90 m と 25、75 歳を掛け合わせた 6 条件。体重は 68 kg、個人番号は 4。各 43 本、4,579 コマ。合計 258 本、27,474 コマ。個々の値は checks.csv に収録。映像はこのうち 1.70 m を使用。

| 項目 | 方法 | 結果 |
|---|---|---|
| 足の滑り | 足部の各頂点が床から 1.5 mm 以下にある間、最初の接地点から水平距離を測定。上限は 5 mm 未満 | 最大 1.138 mm。09 は全 6 条件で 0.000 mm（表の精度） |
| 床 | 出力全頂点の最低 Y | 最小 +0.045 mm、床下 0 コマ |
| 座面 | 向きと寸法を合わせ、天板の下も埋めた直方体で頂点と外皮の三角形を照合 | 検出 0 |
| 自己交差 | 外皮の三角形を階層化し、各コマで辺が他の面を横切るか倍精度で検査 | 検出 0 |
| 1 コマの飛び | v5 の時間検査。前後の移動距離の和から直通距離を引いた値の半分、および前後点の中点からの距離。閾値はそれぞれ 30、65 mm に身長倍率を掛ける | 超過 0。最大値はともに 1.90 m、25 歳の急ぎ足で 31.93、54.67 mm |
| 全身停止 | 全頂点の移動が 0.01 mm 未満の連続回数。48 を超えると失敗 | 最長 0 |
| 指 | 7 種 × 3 動作 × 6 条件、各 60 コマで握る側の 5 指を個別に測定。計算面への符号付き距離を各指の頂点間で最小化 | 198 手軌道。0.688〜0.843 mm。grips.csv の指番号は親指から小指。side は待機時の X の符号 |

## 適用範囲と弱点

- 検査は 24 fps の標本点に対するもの。外皮の共有辺、同一平面上の重なり、歯や眼球などの内部、コマ間を連続的に動く面の交差は保証の範囲外。衣装を重ねるときは衣装側でも再検査する。
- 手渡しは一人ずつの差し出し・引き取り。二人の同時接触、指の摩擦、荷重の移行は解いていない。指の表は棒、箱、円筒、楕円体の把持面を対象にする。装飾、紙、机、別の人物との衝突判定は含まない。杖は接地に合わせて軸長が変わる。09 の机は着座に合わせて手前に移動する。
- 前傾や歩幅、膝、腕の振りが年齢の手掛かり。手だけの寄りでは年代を読み取りにくい。顔のない見本では視線は頭の向きから読む。第三者の初見による正答率は未測定。
