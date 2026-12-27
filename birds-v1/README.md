# 鳥の飛行

6種の姿勢と羽ばたき、鳩の旋回降下・空中停止・着地・離陸、わしの上昇旋回、2種類の50羽の群れ、遠景用の群れを時刻から計算する。

- [見本 ZIP](preview/birds-v1.zip) を展開し、まず judge.html を開く。動画は無音、48 fps、4秒。close-1〜6 は近景。測定には表示用の動画を保存する前の RGB を使用した。
- [glb/](glb/) に6種の静止した開翼と、鳩の1周期のアニメーション。メートル、glTF の Y 上向き。読み込んだら頂点カラーを有効にする。部位ごとに breast、tail、feet、right、left に分けた。
- [根拠と仮定](SOURCES.md) ・ [数値と限界](結果.md) ・ [調整方法](直し方.md)

## 1羽を動かす

このフォルダに移る。Python 3.13、NumPy、SciPy、Pillow による形状計算だけなら下の3行から始める。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install numpy scipy Pillow
```

```python
from birds import bird
from scenes import flock
from export import glb

v, f, groups, state = bird("dove", 0.42, "hover")
glb("frame.glb", "dove", 0.42, "hover")
group_v, group_f, tracks, bones = flock("swallow", 1.25)
```

Python の空間は右手系、+X は鳥の前、+Y は左、+Z は上。長さ m、時刻 s。v の列は XYZ、法線、線形 RGB、仕上げ、素材座標の順。f は0始まりの三角形。groups の各値は頂点開始、頂点数、三角形開始、三角形数。state の bones は左右の肩、肘、手首、手の先。群れの tracks は XYZ、初期位相、速さ係数、傾き。群れの種、数、seed は同じカット内で変えない。

|入力|使い方|
|--|--|
|dove|hover は向かい風の中で約2.07 mの高さを保つ。spiral は半径3.35 mで降下。land と launch は0〜4秒、止まり木の上面は原点。perch は静止|
|eagle|thermal は高さ38 mから。中心軸の周りに半径24 m、上昇0.46 m/s|
|swallow、sparrow、crow、stork|cruise は原点の近くで羽ばたく。前進させるなら XYZ に経路を加算する|
|全種|spread は静止。低負荷用に low=True を指定できる|
|flock|swallow または sparrow。遠景は distant=True。中心はおよそ (8t, 0, 5)。初期値は50羽、seed=863|

GLB は Z 上向きの座標 (x,y,z) を (x,z,−y) に直している。dove-beat.glb は32姿勢を1周期（約0.149秒）に収め、先頭に戻る。再生はループ設定で行う。モーフを多数持つので対応しないプレーヤーでは静止版や Python を使う。群れと長い経路は Python 側の関数で再生する。

## 見本を作る

CPU 描画は Linux、C++17、OpenMP、Embree 4、FFmpeg（libx264）を使用。Debian 13 のパッケージ例は build-essential、libembree-dev、ffmpeg。描画を行う時は上の環境で次を実行する。

```sh
export OPENBLAS_NUM_THREADS=1
make
python -c 'from scenes import frame; frame("below",.04).save("shot.png")'
python reels.py
python gallery.py
```

単独の動画なら `python reels.py side`。ラベルは below（下）、side（横）、circle（旋回）、perch（止まって再び飛ぶ）、swallow、sparrow。群れ以外の背景や人物は見本だけに付けたコード製の形。使用先に持ち込む鳥のデータに人は付かない。レンズのぼかしや動きのぼかしを使っていない。CPU 描画関数は同じプロセスから同時に呼ばず、順番に実行する。

## 作り直しと検査

```sh
python export.py
python cards.py --write
python cards.py
python checks.py
python rest.py
python benchmark.py
```

12枚の .part.json は動きの札。size_m は call を実行した時点の XYZ 外接寸法。人の立ち位置、座面、地形、固定カメラを持たないため、これらの欄が誤って付いていないことも検査する。表示用の人の高さは1.70 m。GLB の読み戻し検査には bpy 5.3.1 を追加し `python smoke_blender.py` を使う。上記と動画の再作成後に `python package.py` で見本をまとめる。失敗した時は原因を調べ、画像と表の両方を作り直す。

## Blenderで長いカットを使う

Python 3.13 と bpy 5.3.1 で確認。通常の Python の新しいプロセスで実行する。出力先は新しいディレクトリを選ぶ。

```sh
python -m pip install bpy==5.3.1
python bake.py out/move --kind dove --action hover --frames 192 --fps 48
python bake.py out/group --kind swallow --action flock --frames 192 --fps 48
```

.blend はオブジェクトのライブラリ、.mdd は各コマの頂点位置。2ファイルを同じ場所に置いたまま、Blender の「ファイル → アペンド」で .blend 内の Object から鳥を追加する。開始は1コマ目。出力と同じ毎秒コマ数を設定し、頂点順を変えるモディファイアはキャッシュ適用後に置く。ライブラリを直接開くと空の画面に関する警告が出る版がある。読み戻し時の4コマの座標差が表示される。入力から再計算するので長いキャッシュは同梱しない。羽根の細線と透過光は見本専用のシェーダーで、Blender 版では頂点色と滑らかな法線を使う。

フルHDの時間を測り直すには `python benchmark.py`。群れの初めと途中と終わりを8枚測る。再生に必要なモジュールとは別に、見本の梱包に ffprobe が必要。結果の数字は計測した環境での例。
