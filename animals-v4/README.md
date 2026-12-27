# 羊とロバの歩行 第4版

羊の関節と割れた蹄、腹の毛、ロバのもも、荷の揺れと歩幅、10頭の群れを調整した。高さは +Z、前進方向は +X、単位は m。立ち姿と動きは計算で組み立てる。外部の素材や人体の重みファイルは不要。

[検査結果・弱点](検査.md) ・ [直し方](直し方.md) ・ [資料](SOURCES.md) ・ [利用条件](LICENSE)

## 動かす

Linux、Python 3.12、C++17、OpenMP、Embree 4 のヘッダーと共有ライブラリ、動画用の FFmpeg（libx264 対応）で動く。Debian 13 では `build-essential libembree-dev python3-venv ffmpeg` が必要。書き出し先は未使用の名前を指定する。

```sh
git clone --depth 1 --branch delivery-animals-v4 https://github.com/proofgauge/morphstage.git herd
cd herd/animals-v4
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 OMP_WAIT_POLICY=PASSIVE
make
python test_field.py
python movies.py out
```

`out/clay.mp4` は色を灰色に統一した形状確認用。`out/dressed.mp4` は同じ時刻・カメラの被毛、布、革紐付き。どちらも毎秒24コマ、27秒、無音。順に羊の全身、前後の脚、昼・夕・灯火の毛、空荷・荷付きのロバ、袋、群れ。CPUで数分かかる。同一プロセス内で複数の描画を同時に行わない。

## 組み込む

`field.py` の戻り値は頂点配列と三角形インデックス。頂点は先頭から XYZ、単位法線、線形 RGB、材質区分、模様用の基準座標。時間 `t` は0以上4未満の秒。札の寸法と画角は記載した時刻に対応し、`lens` はセンサー幅36 mmでの焦点距離。通行できる床面は z=0。動物用の座席や人物を置く場所は指定しない。

|呼び出し|内容|札|
|---|---|---|
|`walking('sheep', t)`|55 kg、0.90 m/s|[羊](gait-sheep.part.json)|
|`walking('donkey', t)`|185 kg、1.04 m/s|[空荷](gait-donkey.part.json)|
|`walking('pack', t)`|同じ速度で歩幅は空荷の0.8倍|[荷あり](gait-pack.part.json)|
|`pasture(t)`|歩行8頭、草を食べる1頭、振り向く1頭|[群れ](gait-pasture.part.json)|

1枚を描く例。`light` の0は昼、1は夕方、2は灯火。灯火は遠方からの暖色光で近似した。

```python
from movies import draw
from render import Engine
view = draw(Engine(), 'sheep', 0.6, 'feet', light=1, width=1280, samples=5)
view.save('hoof.png')
```

## 再検査

```sh
python cards.py
python measure.py run01
python pack_test.py run01/load.csv
python limbs.py run01/limbs.csv
```

`measure.py` は全コマの全頂点と接地・影を計測する。検査に最適化オプションを使わない。比較用の画像が要る場合は固定した旧版も別の場所に取得する。事前に [利用条件](LICENSE) を確認する。

```sh
git init -q old2
git -C old2 fetch --depth 1 https://github.com/proofgauge/morphstage.git 997ad7bfeb22d8fc19a9e3d10fc0c673013a89d3
git -C old2 checkout --detach FETCH_HEAD
git init -q old3
git -C old3 fetch --depth 1 https://github.com/proofgauge/morphstage.git e844429cdb3eead43005732b2e92c9c61b12bf05
git -C old3 checkout --detach FETCH_HEAD
make -C old2/animals-v2
make -C old3/animals-v3
python compare.py old2/animals-v2 old3/animals-v3 survey
```

評価者には `survey/blind` だけを見せる。左右のどちらが自然か、判断できなければ同点、気になった部位を一人ずつ記録する。組を左右反転して再掲している。回答後に `answers.csv` を開き、左右を戻して同じ版を選んだか確認する。画像の暗点数は `comparison.csv` に出る。
