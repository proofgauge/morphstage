# 亜麻の一枚布

幅 1 m、長さ 4.4 m、平織り、230 g/m²。裁断時の質量 1.012 kg。両耳を二重に織り、糸のふしを長さ方向のむらとして描く。織りは布の座標に固定し、局所的な糸の明暗は画素が粗くなるにつれて平均値に近づける。折り端の急な湾曲と、腕から下がる 1 m 以上のひだを別々に表現する。

[試写用 ZIP](preview/linen.zip) を展開する。各 MP4 は無音、4 秒、24 fps、768 × 432。接写は 1280 × 720 の JPEG 8 枚。名前を伏せて見るときは先に blind.html を開く。回答は保存しない。

|キー|動作|観察する場所|
|---|---|---|
|roll|台で巻きをほどく|端面のらせんと、送りに合わせて細くなる芯|
|touch|指先で耳をすべらせる|つまみ上げた所から落ちる斜めのしわ|
|fold|二つ折り|端が返って中央へ進み、重なる順に沈む|
|arms|両腕で運ぶ|腕の間のたるみと左右で異なる裾の動き|
|shoulder|肩にかけて運ぶ|肩の丸みから集まる縦ひだ|
|spread|地面に広げる|両角から入る山と着地|
|breeze|風が収まる|風上側の耳に寄る波|
|dawn|低い光の中に残る|本体の短辺から離れた別布 0.619 × 0.432 m と、静まる面|

## 実行

Linux、Python 3.12、C++17、OpenMP、Embree 4 のヘッダーと libembree4.so.4、FFmpeg（libx264）と ffprobe を用意する。Debian 系で Embree 4 を提供する版の開発パッケージ名は libembree-dev。3 系は非対応。下のコマンドはこのフォルダ内で実行する。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1
sh compile.sh
python test.py
python review.py
```

test.py は同梱した全数値を読み直して検査する。座標を作り直す場合は compile.sh の後に次の手順を挟む。検査がすべて通ってから次へ進む。Python の -O は付けない。

```sh
python audit.py
python cards.py make
```

個別には `python review.py fold` で動画、`python review.py details` で接写、全素材を作った後の `python review.py pack` で検査と ZIP。映像の書き出し先は work/show。動きのデータは枝の data 内にある。ZIP には比較用 reference.mp4 も含む。

## 接続

```python
from audit import frame, decode, grid
s = frame("touch", time_s=1.5)
points, uv, fabric = s.sheet[0]
triangles = grid(*points.shape[:2])
first = next(decode("touch"))
print(points.shape, triangles.shape, first.shape)
```

右手系、単位 m、Z が上。台の上面または地面が Z=0。時間は 0〜4 秒。各 sheet の点列は長さ方向、幅方向、XYZ の順。uv の最初の2成分は m。fabric は本体が 1、別布が 2。hand は各接触部の点列と線形 RGB。arms と shoulder では +Y に毎秒 1.03 m 進む。roll、fold、spread の操作用の手は表示を選べる。通常の試写では表示を切り、`film.layout(key, show_guides=True)` で表示する。いずれも検査と点データに含める。touch、arms、shoulder では手か袖を表示する。

data の NPZ は 48 Hz、0〜190 の191標本。偶数番が映像。base は最初の点列、acceleration は初速ゼロからの二階差分。整数で2回累積して base を足し、ticks_per_metre で割る。decode で1時刻ずつ得られる。offsets の区切りは布、手の順。cloth_faces は布の先頭、contact_faces は手の先頭からの三角形番号。保存誤差は各座標 0.0105 mm 未満。

札の size_m は開始時の点群の外接寸法で、操作手を含む。カメラは横 36 mm の画面を想定。dawn は低い太陽で day に含めた。動く布の上に立つ点や椅子は設けていない。cards.py は札の呼出しを実行し、視線 15 本の最初の交点を調べる。同じ視野に壁を差し込んだ対照でも検出を確認する。

## 測定

[全時刻](intersections.csv)・[動作計算と検査の時間](cost.csv)・[動画化の時間](render.csv)・[再生検査](decoded.csv)・[画角の検査](cards.csv)。時間は CPU 4 枠での実測。ほかの書き出しと一部重なる。solve は点の生成と平坦化で、圧縮や描画を含まない。

- 全 1,528 時刻。共有頂点のない三角形同士を、空間の階層分割と分離軸で照合した。別布を含む布同士、布と手・腕・袖の交差は各 0 組。面の中心から片厚 0.325 mm を引いて支持面より下の点は 0。最小余裕 0.455 mm。表面どうしの厚みを足しても 0.65 mm。腕同士や手と台の接触はこの集計の対象外。
- 飛びは連続移動 107 mm 超、両隣の中点から 65 mm 超、または折り返し量（2区間の道のりと直線距離の差の半分）30 mm 超。最大は順に 57.75 mm 未満、16.14 mm 未満、3.01 mm 未満。ふるえは前後とも 0.4 mm 超の移動で向きが直角を超えて反転し、さらに直後も反転する点。どちらも 0。
- tight_samples は隣接する長手3点の外接円半径が 10〜30 mm の中央点数。二つ折りで最大 452 点。腕での高低差は 1.019 m 以上、肩では 1.152 m 以上。

## 制約の大きい順

1. 第三者の好みは未判定。比較の2本は同じ台上の題材でも裁断寸法、画角、扱い方が違う。映像全体への印象を尋ねる試験で、力学だけを比べることはできない。
2. 曲線を時間で駆動する。面密度は質量の属性で、荷重を変えて力学を解き直す機能はない。変形後に長手の平均弧長が最大約 4.57 m、幅が約 1.04 m まで増える。測定は保存した時刻ごとで、その間の連続衝突判定は行わない。
3. 手と袖は接触領域用の簡略形。単体での腕の切れ端、関節のつなぎ目、指と布の小さな浮きがわかる角度がある。歩行は支持部と裾のみ。巻きには空気層を含め、折り目の形と布端の周期は手で調整した。

[直し方](直し方.md) ・ [参照先と使用条件](資料.md)
