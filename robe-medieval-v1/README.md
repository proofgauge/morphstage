# 中世西欧の衣装 38着

[三面図と動画のZIP](preview/robe-medieval-v1.zip) ｜ [GLB](models/) ｜ [形と動きの検査](検査.md) ｜ [資料と条件](資料.md) ｜ [直し方](直し方.md)

ZIPを展開し、ブラウザで `index.html` を開く。最初は衣装名を伏せた判別用の画面。すぐ絵を見るときは「全衣装」を選ぶ。「形の確認」は灰色の13組、「動き」は音声なしの3秒の動画8本。写真や外部の通信を使わず、すべて端末内で動く。

## 着用例の選び方

`models/` の各GLBは色と法線画像を内蔵する立ち姿。単位はメートル、上は +Y、正面は +Z。頂点色を有効にして開く。人形、長衣、左右の袖、帯などは部位ごとのノード。動画の姿勢は別途コードから生成する。衣装は一体の人形に合わせた研究用で、外部骨格に対する自動着付けやスキンウェイトは含まない。

|ファイルの選択|収録内容|
|---|---|
|black、white、grey、preacher|順に黒衣、白衣、つぎと縄帯・サンダルの灰茶、白い長衣と黒い外衣。各4着。末尾の monk は修道士、nun は修道女、up は頭巾をかぶり、down は背に下ろす|
|clerk_0750、clerk_1380、alb_1300|聖職者の平服2着と、帯でまとめた礼拝用の白麻|
|bishop_0750、bishop_1150、bishop_1425|祭服とつえ。冠なし、低い冠、高い冠。肩帯の環と前後の帯は上着の曲面を共有|
|worker、spinner、merchant、child、elder、beggar|働く男性、前掛けの女性、商人、子、老人、貧しい人。各1150年・1350年の2着。丈、袖口、頭まわり、帯の位置を見る|
|king_1220、queen_1330、knight_1240|片肩を留めた外套2着、鎖地に青い外衣を重ねた騎士|
|pilgrim_1350|幅広のつば、雨よけ、斜め掛けの袋、つえ|

## 再生成

Python 3.12、NumPy、SciPy、Pillowを使用。GLBを書き出すだけなら次の手順で足りる。このフォルダで実行する。

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1
python src/materials.py
python src/assemble.py grey_monk_down
```

描画と検査には Linux、C++17、OpenMP、Embree 4 の開発用ヘッダ・共有ライブラリ、FFmpeg と ffprobe、Node.js が必要。libx264 対応の FFmpeg を使う。環境によっては `make CPPFLAGS=-I/opt/embree/include EMBREE="-L/opt/embree/lib -lembree4"` のように場所を指定する。

```sh
make
npm install --no-save --package-lock=false gltf-validator@2.0.0-dev.3.10
python src/assemble.py
node validate.cjs
python src/studio.py
python src/review.py
python src/movie.py
python src/album.py
```

`studio.py` と `assemble.py` は引数に拡張子のない衣装名を並べると個別に処理する。`movie.py 3` は挙手だけを描く。`movie.py --check` で全動作の幾何検査だけを行える。画像と動画の作業場所は `out/`。納品用のZIPは `preview/` にできる。標準の動作一覧は [clips.py](src/clips.py) を参照。

## 残る課題

1. 第三者の年代と役の正答率は未測定。特に頭巾を上げた男女、平服の区別、一部の年代差は小さい。
2. 布を身体の断面と関節から作るため、肩がやや張り、ひざで余る布が整いすぎる。隠れた布同士の貫通、装具と家具の全接触、任意の体・動きへの適合は保証しない。
3. 鎖は凹凸地図による表現。織り目、刺繍、顔や指には寄ったときに反復や木彫り状の簡略化が見える。代表年と染め色は推定を含む。
