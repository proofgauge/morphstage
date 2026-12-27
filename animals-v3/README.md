# 羊とロバの歩行 第3版

[試写用 ZIP](preview/animals-v3.zip) ・ [立体の一覧](glb/inventory.json) ・ [見方](見方.md) ・ [検査結果](検査.md) ・ [弱点](弱点.md) ・ [直し方](直し方.md) ・ [出典](SOURCES.md) ・ [利用条件](LICENSE.md)

羊とロバは、胴・肩・もも・脚を一枚のつながった面で作った。毛は立ち姿の三角形に固定する。歩くと前脚の着地に合わせて首が下がり、荷は背に少し遅れて揺れる。ライオンは顔と指を変更した。GLBは体格の異なる羊6体、荷の有無が違うロバ2体、ライオンの雄と雌、従来の6種を収録した。

## すぐに見る

- ZIP を展開して `crossing.mp4` で11頭の歩行を見る。`pairs/` の左は第2版、右は第3版。`rig-sheep.mp4` と `rig-pack.mp4` は骨のみ。初見の評価には展開先の `judge.html` を使う。
- [羊](glb/sheep.glb)、[ロバ](glb/donkey.glb)、[荷付きロバ](glb/pack.glb)、[ライオン](glb/lion.glb) のファイルは単独で開ける。メートル単位、Y上向き、頂点色と両面表示を使用。GLBは静止した形。アニメーションと細かな毛の光の計算は下記のプログラムで行う。

## 動かす

Linux、Python 3.12、C++17、OpenMP、Embree 4、FFmpeg の libx264 対応版と ffprobe で確認した。Debian 13 の開発用パッケージ名は `build-essential libembree-dev python3-venv ffmpeg`。この README と同じディレクトリで実行する。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 OMP_WAIT_POLICY=PASSIVE
make
python animal.py sheep out/sample --speed 0.9
python animal.py donkey out/loaded --load pack --light sunset --only movie
python review.py rig
```

最初の例は静止画4枚、歩行動画、関節の座標 rig.json を作る。軽く試す場合は `--width 640 --samples 2 --only movie`。画像だけは `--only stills`、関節だけは `--only rig`。幅は32の倍数、速度は m/s、時間は `--seconds` で秒を指定する。照明は `day sunset lamp`。体格は `--weight` で kg、`--age` で年齢。羊毛と汚れはそれぞれ `--wool` と `--dirty` の0〜1。指定できる値は `python animal.py -h` で表示する。CPU 用の描画器はスレッドを内部で使う。同じプロセスでの描画の同時実行は避ける。

|種類|動きと追加の指定|
|---|---|
|全種|walk 常歩、idle 待機、turn 振り向き。|
|sheep、donkey|stop 停止、lie 伏せる、rise 起きる、graze 草を食べる。羊には --ram。ロバの --load pack と --load rider は walk、stop、idle。|
|lion|stop、lie、rise、sit、low、roar、headup。雌は --female。|
|goat、camel、horse、cow、chicken、dove|全種共通の3動作。鳥は地上のみ。|

## 別のプログラムへ渡す

内部座標は +X が進行方向、+Y が左、+Z が上で、地面は Z=0。rig.json はメートル単位。toe が接地支点で、sole はかかとを上げると回転する足の原点。roll は列ベクトルに掛ける行列。足を上げる高さは toe で測る。動作中の1コマを静止した立体として保存する例は次の通り。

```python
from pathlib import Path
from reel import individual
from export import save_glb

animal, speed = individual("pack")
v, f, state = animal.evaluate(0.7, "walk", speed)
save_glb(animal, v, f, Path("out/pack-step.glb"))
```

## 比較と検査を再現する

依存ライブラリの導入後、両版の比較だけは元のコードを用意する。以下の操作は空の work/v2 を使う。このフォルダを収録したリポジトリを origin に設定済みの環境が前提。取得する内容を固定し、以前の枝へ書き込む操作はない。

```sh
set -e
git fetch --depth 1 origin delivery-animals-v2
test "$(git rev-parse FETCH_HEAD)" = "997ad7bfeb22d8fc19a9e3d10fc0c673013a89d3"
mkdir -p work/v2
git archive FETCH_HEAD:animals-v2 | tar -x -C work/v2
python review.py pairs
python cost.py
```

前回の out があれば別の場所に保管してから実行する。初回の検査では `out/review` を消さずに次のコマンドへ続ける。GLB の検査は Node.js と gltf-validator を使う。

```sh
python export.py
npm install --prefix work/check --no-save gltf-validator@2.0.0-dev.3.10
NODE_PATH="$PWD/work/check/node_modules" node validate.cjs
python weight.py
python verify.py geometry
python measure.py measures extras
python regression.py
python reel.py
python measure.py clips
python track.py
python review.py rig crossing sheep pack lion
python inspect_media.py
python check_reports.py
```

`review.py` の引数で選んだ画像や動画は out/review にできる。inspect_media.py は JPEG と圧縮済み動画を読み戻して検査し、同じ素材を preview/animals-v3.zip に入れる。従来の試験用の動画は out/reels などに別に出力される。全試験には多数のコマを描くため、単体の試写より時間がかかる。
