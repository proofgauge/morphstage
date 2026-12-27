# 亜麻布の動き

平織りの反物と小布。反物の裁断寸法は 4.4 × 1 m、面密度は 230 g/m²、質量は 1.012 kg。糸のふしや両耳の二重織りは光を計算する際に布の座標から描く。

[試写用 ZIP](preview/linen-v2.zip) に無音動画 8 本、同じ時刻・同じ視点で比べる 9 組の JPEG、光の検査に使った PNG 2 枚、測定表を収録。各動画は 768 × 432、24 fps、4 秒。接写は 1280 × 720。before が旧版、after がこの版。

初見での判定を行う場合は進行役が展開し、blind.html を開いた画面だけを見せる。別々の 2 人に説明なしで最後まで答えてもらう。動画の順番は毎回変わる。回答は送信されず、再読み込みで消える。2 人とも「薄い布」と自然に答えたかを各人の自由記述から確認する。未実施なので判定結果はない。

|動画のキー|見る所|比較画像の番号|
|---|---|---|
|roll|両手が当たり、巻きが小さくなりながら進む|01-bolt、05-hands-roll|
|touch|指の間を通る耳と糸のふし|動きは旧版と同じ|
|fold|指の下の端から返り、中央に細い折り目が残る|02-edge、05-hands-fold|
|arms|袖と手の上に重なる二重の布|02-arms|
|shoulder|肩の丸みと下がるひだ|02-shoulder|
|spread|両角から入る波と着地|05-hands-spread|
|breeze|風上の縁が持ち上がり、波が収まる|動きは旧版と同じ|
|dawn|薄明の斜光、別に置いた小布の端と内側|03-end、04-sun|

## 実行方法

Linux、Python 3.12、C++17、OpenMP、Embree 4 のヘッダーと libembree4.so.4、FFmpeg の libx264 と ffprobe を使用。Embree 3 は不可。以下はこの README のあるフォルダで実行する。検査は Python の assert を使う。最適化オプションを付けずに実行する。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1
sh compile.sh
python test.py
python gauge.py
```

test.py は全標本の三角形の検査と各札の呼び出しを再現する。gauge.py は寸法、指、巻き、支持部、重なり、記録済みの周波数表、GLB の内容を点検する。Khronos の形式検査には別途 Node.js と gltf-validator を使う。

```sh
npm install --no-save --no-package-lock gltf-validator@2.0.0-dev.3.10
node validate.cjs
```

形から再生成する手順。検査が通ったら次のコマンドへ進む。処理の重い巻きでは検査だけでも数分かかる。動画だけを作る場合は最後の一行でよい。キーを一つだけ指定しても動く。

```sh
python audit.py
python cards.py make
python models.py --write
python test.py
python gauge.py
python review.py roll touch fold arms shoulder spread breeze dawn
```

旧版との比較を再現する場合だけ、MIT の公開版を work 内に別途用意する。別フォルダ内に置いた独立したプログラムで、対応する版のデータを直接描画する。サイズ表は baseline.csv に記録した旧版の各配列の要約と照合する。

```sh
git clone --depth 1 --branch delivery-linen-v1 https://github.com/proofgauge/morphstage.git work/base
test "$(git -C work/base rev-parse HEAD)" = 7a372fe37ab6dd40aced69e3d84b30cb6b24b75e
mkdir -p work/before
cp -r work/base/linen-v1/src work/base/linen-v1/film.py work/base/linen-v1/audit.py work/base/linen-v1/compile.sh work/base/linen-v1/data work/before/
(cd work/before && sh compile.sh)
python -c "from gauge import baseline; baseline('work/before')"
python review.py compare
python gauge.py
python review.py pack
```

## 点データと受け渡し

```python
from audit import frame, decode, cloth_grid
s = frame("fold", time_s=1.5)
points, uv, material = s.sheet[0]
triangles = cloth_grid(s.key, *points.shape[:2])
print(points.shape, triangles.shape, s.reference["grips"])
first = next(decode("fold"))
```

右手系、単位 m、Z が上、台または地面は Z=0。時刻は 0〜4 秒。sheet の順は本体、別布。点は長さ方向、幅方向、XYZ の順。uv の最初の 2 成分は m。手と袖は hand に入る。腕と肩は +Y に毎秒 1.03 m 進む。札は動作の開始時に対応する。size_m は手を含む開始時の外接寸法。台と床は描画時の背景。人を置く台や腰掛けはない。視点は横 36 mm 相当の画面で、15 本の視線と、レンズ前に壁を挿入した対照を調べる。

- [data](data) の NPZ は 48 Hz で 0 から 190 までの 191 標本。偶数番の 96 枚が映像。base は初期点列、acceleration は初速ゼロからの整数二階差分。2 回累積して base を足し ticks_per_metre で割る。offsets は布、手の順。cloth_faces は布の先頭、contact_faces は手の先頭からの三角形番号。最大座標誤差は 0.0105 mm 未満。
- [models](models) の GLB は標本 190 の静止形。Y が上で元座標の (X, Z, −Y)。表裏を表示する。布の色、法線、織りの座標、手と袖が入る。細かな糸の光沢は専用の描画時だけに出る。
- [grips.csv](grips.csv) は 3 動作 × 両手 × 191 標本。side は Y 側の符号。x_m 等は指で挟む基準点、巻きでは手を上から当てる基準点。aim は指先の向き、up は挟む面の法線、pinch は開いた 0 から閉じた 1 まで。closed_s は保持の開始、opening_s は緩め始め、free_s は完全に離す時刻。pad_witness_mm は保持中の指先の標本から布面への垂線長。指全体の最短距離の上限値。時刻表と布の曲線は同一の操作時刻から作る。CSV は結果の受け渡し用。

[測定結果](検査.md) ・ [変更方法](直し方.md) ・ [出どころと条件](資料.md)

## 残る制約の大きい順

1. 初見 2 人による質感の判定は済んでいない。手と袖は接触付近の簡略形。腕や肩だけを支えにしているので、向きによって袖の切り口が見える。
2. 折りたたみと巻きは曲線で制御する。重さや素材を変えると挙動も変わる力学計算は含まない。保持中も指先のわずかな間隔が残る。検査は 48 Hz の標本上で、標本間の連続衝突は未検査。
3. 小布の巻き方と圧縮は造形上の仮定。近距離では巻き端の多角形や地面付近の影の段差が見える。
