# 東ローマの兵と装具

7世紀前半を想定した立像3体と武具。手早く見るには Blender の「ファイル → インポート → glTF 2.0」で下のファイルを開く。質感を見る場合はマテリアルプレビューを使う。静止形状は自己完結し、外部の人体ファイルを必要としない。

|開くもの|内訳|札|
|---|---|---|
|[一般兵](assets/line.glb)|革、茜色の短い外套|[line](east-line.part.json)|
|[宮殿の番兵](assets/palace.glb)|鎖、白の長袖、青い外套|[palace](east-palace.part.json)|
|[指揮官](assets/command.glb)|小札、赤の長袖、紫の外套|[command](east-command.part.json)|
|[弓と直剣](assets/bow.glb)|独立した `bow`、`quiver`、`spatha` の3節点。人物側にはさやと柄を取り付けた|[bow](east-bow.part.json)|
|[長円盾](assets/oval.glb)|`shield` と `handle` をまとめて動かす。原点は握りの中央|[oval](east-oval.part.json)|

[資料・利用条件](SOURCES.md) ・ [検査結果と弱い所](検査.md) ・ [全コマの測定](measurements.csv) ・ [直し方](直し方.md)

## 動作を再生する

一枚の動作は4秒、24 fps。GLB は装着例の静止モデルで、骨や再生トラックは入っていない。動く形は Python が毎コマ計算する。上は +Z、正面は −Y、m、床は z=0。GLB では (x,z,−y)。各札の `lens` は幅36 mmでの焦点距離。動作の `size_m` は記載時刻での人物と装備の外接寸法で、背景の石敷き、壁と扉を除く。

|呼び出し|動きと画面|札|
|---|---|---|
|`scene('watch', t)`|槍を接地したまま胴と顔を別々に回す|[立ち番](east-watch.part.json)|
|`scene('escort', t)`|つかまずに左側を並んで歩く。槍を持ち上げる|[同行](east-escort.part.json)|
|`scene('wait', t)`|扉の前で視線を移し、重心を左右に移す|[待機](east-wait.part.json)|
|`scene('open', t)`|槍を置いた状態で右手を取っ手に合わせ、扉の軌道に沿って進む|[開門](east-open.part.json)|

## 環境の準備

Linux、Python 3.12、g++、make、Embree 4 の開発ファイルと共有ライブラリ、Git、curl を使う。動画には libx264 対応 FFmpeg が必要。この例ではモジュールとデータを作業用ディレクトリ内に取り出す。公式重みと展開後のデータ用に4 GB程度の空きを用意する。

```sh
git clone --depth 1 --branch delivery-byzantine-soldier-v1 https://github.com/proofgauge/morphstage.git equipment
cd equipment/byzantine-soldier-v1
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r export-requirements.txt
make
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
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
export GNM_DIR=assets/gnm
```

変換済みの `body.json`、`body.bin`、`parts.bin`、`rig.json` が揃っている場合は `requirements.txt` のインストールと `make` を行い、`GNM_DIR` にその場所を指定する。毎回この作業ディレクトリで仮想環境を有効化し、スレッド数と `GNM_DIR` を設定する。

## 検査と出力

```sh
python tests.py
python cards.py
python check.py work/take01.csv
python show.py glb work/models
python show.py still work/stills
python show.py movie work/clips
python show.py blind work/survey > work/answers.txt
```

保存先は未使用の名前にする。検査では最適化フラグを付けない。`check.py` の交差数が1以上なら終了時に失敗する。1コマだけなら次の例で動作時刻を秒指定できる。

```python
from yard import scene, camera
from view import pack, draw
which, t = 'open', 2.75
img, seconds = draw(pack(scene(which, t)), camera(which, t), 'day')
img.save('gate.png')
```

背景を含めない時は `guard.soldier('palace','escort',1.5)` で形を受け取る。節点名、材質、点、法線、三角形は各 `parts` 要素の `node, mat, p, n, f`。戻った点群を編集する場合はキャッシュを共有しないようにコピーを作る。
