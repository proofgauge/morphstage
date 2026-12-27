# 動物の歩行と被毛 第2版

[一覧と映像](preview/animals-v2.zip) ・ [寸法と資料](SOURCES.md) ・ [検査](検査.md) ・ [直し方](直し方.md) ・ [限界](弱点.md)

9種16体。全身の形は [glb](glb/) のファイルを単独で読み込む。歩き、体格、毛を変えて描くには、このフォルダのプログラムを使う。ZIPを展開して `judge.html` を開くと、種類を伏せた影絵と本物らしさのテストが始まる。各画像と動画の対応は [見方](見方.md) にある。

## 最初に動かす

Linux、Python 3.13、C++17、OpenMP、Embree 4、FFmpeg（libx264）を使う。Debian 13 では開発用パッケージ `build-essential libembree-dev python3-venv ffmpeg` を用意する。ソースを含む枝を取得し、この README のあるディレクトリに移る。以下は Bash で実行できる。必要なライブラリの導入後は通信不要。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1
make
python animal.py sheep --speed .9 --seconds 5 --light sunset out/example
```

`out/example` に静止画4枚、歩行の無音MP4、関節座標 `rig.json` が出る。静止画を先に試すなら `--only stills`、数字だけなら `--only rig`。動画は24 fps。横幅 `--width` は32の倍数で指定する。速い試写は `--width 640 --samples 2 --only movie`。光は `day`、`sunset`、`lamp`。映像とGLBに写真や画像素材の読み込みはない。

```sh
python animal.py sheep --age .4 --weight 19 --gait idle --only stills out/lamb
python animal.py sheep --ram --weight 73 --wool .77 out/ram
python animal.py donkey --load pack --light day out/pack
python animal.py lion --gait sit --seconds 4 out/seated
python animal.py camel --only movie out/camel
python animal.py dove --gait turn --only rig out/dove
```

|種類の引数|選べる動作・指定|
|---|---|
|全種|walk 常歩、idle 静止、turn 振り向き。速さは m/s。|
|sheep、donkey、lion|stop 停止、lie 伏せる、rise 立ち上がる。|
|sheep、donkey|graze 草を食べる。成羊の角は --ram。ロバの荷は --load pack、騎乗は --load rider。荷を載せる動作は walk、idle、stop。|
|lion|sit、headup、low、roar。雌は --female。|
|goat、camel、horse、cow|基準体重を変更できる。背にこぶが一つのラクダ。|
|chicken、dove|二足歩行。体重・羊毛指定は使わない。地上用。|

### 位置と受け渡し

内部は +X が前、+Y が左、+Z が上。地面は Z=0。関節の単位は m。四足の `toe` は接地の基準点で、`sole` は回転する足の原点。`roll` は列ベクトルに左から掛ける行列。GLBは Y 上の座標に変換済みで1単位が1m。各部品の原点は共有する。頂点色を読み、両面を表示する。GLBは静止形で、再生用のボーンやアニメーションは含まない。拡大時の細い陰影、毛の縁の透過に似せた光はレンダラー側の計算。形状と頂点色はGLBにも含む。

任意のコマを取り出す例。ファイル名一覧と寸法は [inventory.json](glb/inventory.json) にある。

```python
from pathlib import Path
from reel import individual
from export import save_glb

obj, speed = individual("ram")
v, f, pose = obj.evaluate(.7, "walk", speed)
save_glb(obj, v, f, Path("frame.glb"))
```

## 検査と一括生成

```sh
make baseline.so
python export.py
python verify.py geometry
python regression.py
python compare.py
python gallery.py
python reel.py
python measure.py
python package.py
```

`compare.py` と `baseline.so` だけは、一つ上にある前版のファイルを読み取る。クリーンな出力先で実行する。`regression.py` は完了した動画を再利用するので、形や光を変えたら既存の out を別名で保管してから再生成する。個別の再試験は `python gallery.py ram horse`、`python reel.py crossing`、`python measure.py clips`、`python track.py`。出力の静止画と動画は out、立体は glb、検査結果は JSON、配布用のZIPは preview に作る。再計測すると秒数は実行環境によって変わる。
