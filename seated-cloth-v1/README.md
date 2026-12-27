# 腰を下ろすときの布

[全身と膝の寄り・動画・比較用の10組](preview/seated-cloth-v1.zip)　[検査表](motion/frames.csv)　[静止姿勢](static.csv)　[直し方](直し方.md)　[素材と条件](NOTICE.md)　[弱点](弱点.md)

ZIP 内の full と knee は同じ番号が同じ服と姿勢。video は無音の正方形、24 fps で各2秒。比較は展開後に compare.html を開く。左右の順を入れ替え、同じ体格、姿勢、光、カメラで撮影。対照は以前の裾曲線 cut.fall と袖の型を今回の骨格と丈に移植したもの。旧版の完成映像を使った試験ではない。第三者による選好は未測定。

## 点列をそのまま使う

Python と NumPy だけで [motion](motion/) を読める。1単位は1 m。+Y が上、+Z が正面、床は Y=0。頂点の順番は全コマ共通。ゼロから数える。次は上着とズボンの例。

```python
import numpy as np
with np.load("motion/03-hands.npz", allow_pickle=False) as data:
    print(data["settings"], data["fps"])
    for k in ("cloth", "trousers"):
        p = data[k+"_p"][24]  # 頂点×3、ワールド座標
        f = data[k+"_f"]     # 三角形×3、0始まり
        print(p.shape, f.shape, p[f[0]])
```

cloth は服本体、trousers はズボン、mantle は肩掛け。各部の _p は [48,N,3] float32、_f は三角形、_uv は面ごとに3組、_rgb は頂点ごとの線形色、_material は描画用の番号。time は0〜1の動作の進み具合。秒はフレーム番号を24で割る。人体、重み、椅子を点列に含めていない。

|番号|動作|服と姿勢|体格|
|---|---|---|---|
|01|座る|7世紀の長衣、椅子|男性・標準|
|02|立つ|1世紀の長衣と肩掛け、椅子|年長者・細身|
|03|膝に手を下ろす|上着とズボン、椅子|男性・太め|
|04|前へ傾く|スカート、低い台|女性・標準|
|05|前へ傾く|1世紀の長衣と肩掛け、片膝|男性・標準|
|06|前へ傾く|7世紀の長衣、両膝|年長者・細身|

## 共通の人体と組み合わせる

Linux、C++17、GNU Make、Python 3.13、動画の出力には FFmpeg（libx264）。リポジトリのルートで開始する。[取得先と条件](NOTICE.md) を確認し、公式 GNM Body 4.0 を使う。変換済みの assets/gnm があれば変換の3行は不要。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install numpy==2.5.5 scipy==1.18.1 Pillow==13.0.0
# 初回の変換
python -m pip install absl-py 'etils[enp,epath]' einops immutabledict jaxtyping opt-einsum
PYTHONPATH=/path/to/GNM python tools/export_gnm.py --weights /path/to/gnm_body.npz --license-file /path/to/GNM/LICENSE
python tools/check_gnm_pack.py
export GNM="$PWD/assets/gnm" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
cd seated-cloth-v1
make -j2
python cards.py
python verify.py
```

```python
from dress import outfit, contacts
from tracks import play
from view import draw
parts, state = outfit("first","chair","man","regular")
print(contacts(parts))
draw(parts, 30, (0,.72,-.12), 1.76, 960, 1200, .14).save("check.png")
frame = play(0, 17)    # 01 の18コマ目、体、髪、椅子と保存した布
```

部品には name、group、p、f、uv、c と mat がある。札の関数 cards.garment は服だけを返す。24組の size_m は既定姿勢で測った幅、奥行き、高さ。人が乗る場所や専用カメラを提供する部品ではないため、立ち位置、座面、視点の項目は持たない。配列の変換は [X,Y,Z] から右手系の Z 上なら [X,−Z,Y]。

- style は first / seventh / jacket / skirt。place は chair / low / floor / kneel / lunge / recline。
- profile は man / woman / elder、fit は lean / regular / broad。体格は共通骨格に対する横と奥行きの倍率。椅子の高さも体格に従う。
- 静止は rest。動作は上表の組を使う。outfit は時刻 t の原型を返す。動画は全時刻を合わせて解いた play の方を使う。並列実行にはプロセスを分ける。

## 再生成

下記は点列、札、検査表を更新する。作業用の tmp は生成した体の座標も含むため配布しない。

```sh
tmp=$(mktemp -d)
python series.py "$tmp"
python tracks.py "$tmp" motion
python cards.py --write
python render.py "$tmp/show" audit still video
python verify.py
python bundle.py "$tmp/show"
```

## 検査した範囲

静止216通りと6動作288コマ。布の部品ごとに432行。描画で使う三角面同士を全身と支持物に対して検査し、交差した面の対を集計した。いずれも0組。めり込み量の推定で小さい交差を除く処理はしない。点列を読み直し、同じ時刻の人体を別に計算して表の値と照合した。

1コマの前後で変位の内積が負になる点は、小さい側の長さを反転量とした。2 mm 超を飛び、1 mm 超の反転が連続した場合をふるえとして数え、両方0。反転は最大1.267 mm、隣り合うコマの移動は最大43.35 mm、2階差分は最大10.02 mm。全点で移動50 mm未満、2階差分12 mm未満も確認。両端の計算できない差分は表で0とした。布の動きに対する判定で、画素のちらつきの測定ではない。

膝裏と座面側は別の高さを通り、前の張ったところはひだを小さくし、膝の間には間隔、幅、傾きが違う3本と細い筋を置いた。座面から離れる時に裏側の点を前へ押していた条件を見直した。2倍に拡大して床座りの前股のすき間を確認し、腰の環と両脚を一続きにした。全身像の足先まで入るよう縦の画角を調整した。
