# 四足動物の歩行と姿勢

[静止画と動画をまとめて見る](preview/animals-v1.zip) ・ [寸法と出典](SOURCES.md) ・ [検査結果](CHECKS.md) ・ [直し方](直し方.md)

羊、ろば、ライオンを Python で立体にし、CPU で描く。下表の5体は同じ座標系を使う。絵や動きのデータを別途ダウンロードする必要はない。

ZIPを展開して [silhouettes.html](silhouettes.html) を開くと、名前を隠した5本の影絵を順不同で再生できる。ブラウザの中だけで動き、結果の保存や送信は行わない。

## 動かす

動作確認は Debian 13、Python 3.12、Embree 4、FFmpeg。Debian のパッケージは `build-essential libembree-dev ffmpeg python3-venv` を使う。C++17、OpenMP と libx264 が必要。作業ディレクトリをこのファイルと同じ所にする。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make
python animal.py sheep --age 3 --weight 55 --wool .7 --dirty .4 --gait walk --speed 1.1 --seed 5 --seconds 6 out/example
```

ヘッダーとライブラリが標準の場所以外にあるときは `make CPPFLAGS=-I/opt/embree/include EMBREE="-L/opt/embree/lib -lembree4"` のように指定する。骨の座標だけなら `make` は省ける。

|個体|呼び出し例|要点|
|---|---|---|
|長毛の羊|`python animal.py sheep --wool .89 out/sheep`|二つのひづめ、横に細い瞳、巻き毛|
|子羊|`python animal.py sheep --age .4 --seed 11 --dirty .17 out/lamb`|短い鼻先、薄い毛、体高約45cm|
|ろば|`python animal.py donkey --load pack out/pack`|背の十字、横に開く耳、左右の荷袋|
|雄ライオン|`python animal.py lion --gait roar out/roar`|たてがみ、あご、犬歯、無音のほえる動き|
|雌ライオン|`python animal.py lion --female --gait low out/hunt`|肩の動きが見える首と低い歩行姿勢|

- 位置の単位は m、重さは kg、速度は m/s、年齢は年。`--weight` で体高を変える。年齢による形の分岐は羊の1歳未満にある。他種は成体のみ。羊の `--wool` と各種の `--dirty` は0〜1。`--seed` は毛と色を決める非負の整数。
- 共通の `--gait` は `walk`、`stop`、`idle`、`lie`、`rise`、`turn`。羊とろばは `graze`、ライオンは `low`、`roar`、`sit` も使える。`lie` は伏せるところまで。`stop` では時間の約36％から減速し、約82％で四肢を下ろす。4秒程度の動きと並足の速度を想定。
- `--only stills` は横・前・斜め・顔の4枚を1280×800で出す。`--only movie` は24fpsのMP4、`--only rig` は骨のJSON、無指定は全部。動画は既定で4秒、960×540。`--width` は160以上の32の倍数。`--silhouette` で真横の黒い影を出す。同名ファイルは上書きするので個別の出力先を使う。
- `--samples` は動画の1画素あたりの光線数で既定4。`--lod` はメッシュ密度で0.1〜2。指定がなければ静止画は1、動画は羊0.57、ろばとライオン0.78、群れ0.16。精細にするとメモリと時間が増える。
- `python animal.py sheep --herd --speed .91 out/flock` は歩く人と成羊16頭・子羊4頭を追う動画。群れは専用の動画だけを出力する。体格に応じて周期を変え、進む速度をそろえる。
- `python animal.py donkey --load rider out/mounted` は鞍と騎乗用の簡易人形を載せる。荷と騎乗は `idle`、`walk`、`stop` に対応。騎乗用の腰の基点は体の原点から `(0.027, 0, 1.046) × 体高`。185kg設定の静止基準で前方31mm、高さ1.205m。実際には体の回転と上下動を加えた `seat` を各コマから読む。これは描画用の位置で、実際の積載や騎乗の安全基準には使わない。

## 別の描画処理に渡す

`rig.json` の `frames` は時刻順。Xは前、Yは左、Zは上、床はZ=0。`feet` の LF、RF、LH、RH は左前、右前、左後、右後。`sole` は足裏の基準点、`contact` は接地、`head` は列ベクトルに左から掛ける3×3の回転行列。`spine` は頭から尾の順に頸椎、胸椎、腰椎、仙椎、尾椎の位置を並べたもの。長い骨の長さを固定する物理計算は含まない。

```python
from model import Animal
from rig import bones

a = Animal('donkey', weight=185, load='pack', lod=.78)
t = 12 / 24
vertices, faces, pose = a.evaluate(t, 'walk', speed=1.22, seconds=4)
joints = bones(a, pose, t)
print(vertices.shape, faces.shape, joints['seat'])
```

頂点配列は各行が位置3、法線3、線形RGB3、鏡面反射の強さ1。面配列は0始まりの三角形。頂点は既にワールド座標にある。連続描画では同じ個体を使い回す。

## 再現と検査

```sh
sh gallery.sh
python verify.py geometry
python verify.py preview
```

`gallery.sh` は `out/` に全見本を作る。`geometry` は各動作と群れの各個体を生成し直す。`preview` は動画を最後まで読み、寸法、画面の端、連続性を検査して `preview/animals-v1.zip` にまとめる。時間がかかるので、形の試作では `--only stills --lod .5` が便利。
