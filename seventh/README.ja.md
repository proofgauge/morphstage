# 7世紀コンスタンティノポリスの衣服 v2

[史料と制作上の選択](SOURCES.ja.md) ・ [動作別の検査表](results.csv) ・ [全コマの記録](frames.csv) ・ [膝の比較](lap.csv) ・ [画面の余白](framing.csv) ・ [肩幅と腕](fit.csv) ・ [肩かけ](clearance.csv) ・ [残る課題](LIMITS.ja.md)

[確認用 ZIP](../preview/robe-7c-v2.zip) は展開して index.html を開きます。動画15本、灰色の背面図、前後の新旧比較、椅子での三面図、検査表をオフラインで見られます。

`delivery-robe-7c-v1` を基に `delivery-v5` の GNM リグ、モーションの部品、四角面と UV の形式、保存処理を使います。衣装と動きの追加分は `seventh/` にあります。実行する場所はリポジトリのルートです。

|役|指定する `--role`|選べる `--action`|主な部品|
|---|---|---|---|
|老修道士|monk|stand 立位、walk 杖歩行、write 筆記、lookup 着座のまま顔を上げる|黒茶の長衣、革帯、短い肩かけ、頭巾|
|司教|bishop|sit 着座、rise 起立、walk ゆっくり歩く|白い下衣、中央をくり抜いた円形の上衣、細い肩帯と白ひげ|
|皇帝|emperor|stand 立位、walk 歩行、receive 巻紙を受け取る|長袖、暗い赤紫の外套、右肩の留具、縁の飾り布|
|高官|official|stand、walk、receive|皇帝と同じ裁ち方で白系の外套|
|兵士|soldier|walk、stand|膝丈の色衣、短い外套、右肩の留具、黒靴|

身長は立位基準で 1.68 m と 1.85 m。帽子、頭巾の高さは含めません。座面上面はどちらの身長も修道士で 0.440 m、司教で 0.460 m です。頭巾は立位と杖歩行ではかぶり、筆記と顔上げでは背に下ろしています。さらに頭巾を下ろした立位を両方の身長で出力できます。

## 準備

Linux x86-64、Python 3.13.5、NumPy 2.5.5、SciPy 1.18.1、Pillow 13.0.0、C++17 で検査しました。動画には FFmpeg 7.1.5 の libx264、比較図の文字には DejaVu Sans、別系統の検査と旧版の着衣には Blender 4.3.2 を使いました。

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install numpy==2.5.5 scipy==1.18.1 Pillow==13.0.0
export OPENBLAS_NUM_THREADS=1
make -C seventh
python3 -m unittest seventh.test_seventh
```

既に v5 の GNM Body 4.0 用 `assets/gnm` がある場合はそのまま使えます。以下の `GNM` をその絶対パスにしてください。元モデル、重み、体の座標はリポジトリに含めていません。

新しく準備する場合は [Google GNM](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781) と [公式 Body 4.0](https://huggingface.co/google/gnm-v4) のライセンス・表示条件を確認し、別の作業ディレクトリで [v5 指定のエクスポーター](https://github.com/proofgauge/morphstage/blob/b33712c8facedd6fec6c865a086f899a95612d4a/tools/export_gnm.py) を使います。下の例では重みを `../gnm_body.npz` に用意します。エクスポーターが公式の SHA-256 を照合します。

```sh
python3 -m pip install absl-py 'etils[enp,epath]' einops immutabledict jaxtyping opt-einsum
git clone https://github.com/google/GNM.git ../GNM
git -C ../GNM checkout --detach 69a73d4e70c0daacdb2af9e71cc8e52260868781
git fetch --depth 1 origin b33712c8facedd6fec6c865a086f899a95612d4a
mkdir -p ../gnm-export
git archive b33712c8facedd6fec6c865a086f899a95612d4a tools | tar -xf - -C ../gnm-export
PYTHONPATH=../GNM python3 ../gnm-export/tools/export_gnm.py \
  --weights ../gnm_body.npz --license-file ../GNM/LICENSE
GNM="$(realpath ../gnm-export/assets/gnm)"
```

## まず筆記を1本作る

```sh
python3 -m seventh.run ../example --gnm "$GNM" --role monk --action write --height 168
```

`../example/monk-write-168.npz` が服だけの出力です。同名の CSV に各コマの検査値が入ります。既存の出力を上書きしません。再実行時は新しい場所を指定してください。検査を通らない動作は `*.rejected.csv` で止まります。

## 全部を作る

```sh
OUT=../takes
python3 -m seventh.run "$OUT" --gnm "$GNM" --jobs 4 --write-body
python3 -m seventh.run "$OUT" --gnm "$GNM" --jobs 2 --write-body --lowered
python3 -m seventh.studio "$OUT" ../films --gnm "$GNM" --jobs 3
```

最初のコマンドで15動作を2身長、次で頭巾を下ろした立位を2身長、計32本を作ります。全体で作業用に 4 GB ほどの空きが必要です。`--write-body` は後述の Blender 再検査・v5 比較用に同じ姿勢の体を `*-body.npz` として手元にだけ残します。衣装だけなら外せます。動画は左が 1.68 m、右が 1.85 m の二画面で、映像のみです。両方の身長のデータを作れば `--role monk --action write` などで動画も絞れます。

## NPZ を読む

1本につき 80 コマ、24 fps、3.333 秒。先頭は 0、末尾は 79、非ループです。座標は世界座標の m、+Y が上、+Z が前、人物の右が −X。歩行は前に進み、カメラが追従します。

|キー|内容|
|---|---|
|`robe`、`belt`、`tail`|長袖を縫いつけた身頃、革帯、動く帯端|
|`mantle`、`hood`、`stole`|上着または肩かけ、頭巾、司教の肩帯|
|`beard`、`pin`、`shoes`|白ひげ、留具、左右の靴。役に応じて必要な部品だけを格納|
|`*_vertices`|float32 [80, N, 3]|
|`*_faces`|int32 [F, 4]。0始まり。三角形は (0,1,2) と (0,2,3) に分ける|
|`*_uv`|float32 [F, 4, 2]、0〜1、面の各角に対応|
|`*_rgb`、`*_vertex_rgb`|リニア RGB の地色 [3] と装飾・縁を含む頂点色 [N, 3]。四角い飾り布は外套上の頂点色で表現|
|`*_material`、`*_yarn`|1 粗い毛、2 細い布、3 革、4 金属。[F, 4, 3] の前2成分は糸を置く素材上の座標、末尾は摩耗量|
|`fps`、`units`、`up`、`front`、`height_m`、`role`、`motion`、`loop`|再生と座標の情報。ほかにコマ別の検査値を収録|

```python
import numpy as np
with np.load("../example/monk-write-168.npz", allow_pickle=False) as take:
    for k in take.files:
        if k.endswith("_vertices"):
            name = k.removesuffix("_vertices")
            print(name, take[k].shape, take[name + "_faces"].shape)
```

小道具は `props.py`、摩耗と配色は `art.py`、平織りと投影時の糸の省略は `light.cpp` で生成します。表示には両面描画を使ってください。素材の画像ファイルや外部テクスチャは不要です。

## 検査、比較、確認用ZIP

```sh
mkdir -p ../qa
python3 -m seventh.fit "$OUT" ../qa --gnm "$GNM"
blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 1 \
  -P seventh/replay.py -- ../qa/blender.csv "$OUT"/*-[0-9][0-9][0-9].npz "$OUT"/*-lowered.npz --gnm "$GNM"
python3 -m seventh.framing "$OUT" ../qa/framing.csv --gnm "$GNM"
python3 -m seventh.details "$OUT" ../qa/props.csv --gnm "$GNM"
python3 -m seventh.report "$OUT" ../qa --blender ../qa/blender.csv --details ../qa/props.csv
blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 1 \
  -P seventh/previous.py -- "$OUT/monk-write-168-body.npz" ../qa/v5.npz --gnm "$GNM"
python3 -m seventh.compare ../qa/v5.npz "$OUT/monk-write-168.npz" ../qa/lap.csv
python3 -m seventh.studio "$OUT" ../stills --stills --legacy ../qa/v5.npz --gnm "$GNM"
# 新旧比較用の v1 を別のフォルダに展開
BASE=5121c73882a3861394711bccdc240f2fdeffb703
git fetch --depth 1 origin "$BASE"
mkdir -p ../reference-v1
git archive "$BASE" | tar -xf - -C ../reference-v1
make -C ../reference-v1/seventh
PYTHONPATH=../reference-v1 python3 seventh/portraits.py ../baseline --gnm "$GNM"
PYTHONPATH=. python3 seventh/portraits.py ../baseline --gnm "$GNM" --source "$OUT" --output ../stills
python3 -m seventh.pack ../stills ../films ../qa ../robe-7c-v2.zip
```

`v5-7c.jpg` は同一人物・同一姿勢・同一画角で左が v5 の look 31、右が新版です。座面は 44 cm、筆記の 0 コマ目で机を外しています。新旧とも同じ描画器で比較し、旧版に新版の袖や頭巾は足していません。


新旧の図はどちらも身長1.68 m の立位0コマ目、司教だけは起立79コマ目で椅子を外しました。v1 は別ディレクトリから当時のコードを読み込みます。v2 は検査した NPZ の立体を読み込みます。カメラの位置、2灯の光、解像度と物理縮尺は共通です。灰色の背面図では、材質の起伏を保ち、全頂点に同じ反射色を指定しました。

肩と肩かけは胸部の座標に移して計算します。下衣に沿う支持面を求めてから、その外側に別の外套を載せます。立ち姿の上腕と肩幅は `fit.csv`、修道士の肩の間隔は `clearance.csv` に記録します。測定区間と単位は [検査範囲](LIMITS.ja.md) に記載しました。
