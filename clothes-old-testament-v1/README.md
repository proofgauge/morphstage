# 古代西アジアとエジプトの衣装 21 着

[図版と見分けテスト](preview/clothes-old-testament-v1.zip) ・ [資料と想像の区別](資料.md) ・ [直し方](直し方.md) ・ [動作の集計](results.csv) ・ [全コマ](frames.csv) ・ [札と GLB の検査](card-tests.csv)

## まず見る

ZIP を展開して `index.html` を開く。エジプト、祭司、バビロンの計8着を順不同で見て、名前を伏せたまま選ぶ。「わからない」も選べる。最後に回答と正解を一覧で見る。採点は端末内のみ。右上から直接図版にも進める。全身は左から正面・横・背中。近景は8枚。最後の3枚は身長1.68 m で立位・歩行・着座を比べたもの。画像を押すと原寸で開く。

静止した人は `models/<記号>.glb` を glTF 2.0 対応ソフトに読み込む。各ファイルは不透明な衣装と人体を含み、外部テクスチャは不要。靴底が原点の高さ、上が +Y、正面が +Z、単位は m。身長は頭飾りを除き1.70 m。服の色は頂点色と画像の積なので頂点色を有効にする。

|記号|衣装の手がかり|
|---|---|
|caravan / pasture|山形模様の毛織りを肩から一枚掛け、または腰巻き|
|linen / pleats / regalia|作業用の亜麻、ひだと黒いかつら、縞頭巾と王の飾り|
|wool / repair|青い房をつけた羊毛、端切れで直した裾|
|priest / ephod|亜麻と細い帯、胸当て・青い衣・鈴・金札|
|crook / guard / diadem|肩掛けと袋、青銅の防具、額の輪と紫の長衣|
|assyria_king / assyria_official / assyria_soldier|斜めの帯と房。先細りの冠、鉢巻き、尖り兜|
|babylon_king / babylon_official / babylon_soldier|階段形の胸飾り。段付きの冠、丸帽、丸兜|
|persia_king / persia_official / persia_soldier|扇状のひだと広い袖。縦溝の冠、折れ帽、縦筋の兜|

## 再生成と検査

以下はこの README のあるディレクトリで実行。Debian 13、Python 3.12.14、G++、OpenMP、Embree 4、Node.js で検査。システムに C++17 コンパイラ、Embree 4 開発用ヘッダと共有ライブラリ、Node.js と npm を用意する。GNM データや GPU は使わない。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE
make
npm install --no-save --no-package-lock gltf-validator@2.0.0-dev.3.10
node validate.cjs
python src/cards.py
```

共有ライブラリ名が異なる環境では `make EMBREE=-lembree4`。全体の作り直しは下記の順。モデル、表、札、図版を置き換えるので作業用のコピーを使う。テストの assert を有効にして実行する。

```sh
python src/materials.py
python src/assemble.py
node validate.cjs
python src/cards.py --write
python src/motion.py --jobs 4
python src/studio.py
python src/details.py
python src/album.py
```

### 動きを取り出す

```sh
python src/run.py work/example --role ephod --action sit --height 168 --write-body
python src/verify_take.py work/example/ephod-sit-168.npz
```

役は表の記号、動作は `stand walk sit`、身長は `168 185`（cm）。省略した軸は全通りになる。新しい出力先を使う。服の NPZ、同名の検査 CSV、指定時のみ体の `-body.npz` ができる。2本を使う再検査では四角面を分割し直し、全コマの体と服の交差も再計算する。全件保存には数 GB を見込む。

1本80コマ、24 fps、0〜79、非ループ。立位と着座は呼吸を含むそれぞれの姿勢。歩行は前進する。椅子は別置きで座面を0.44 m に合わせる。保存は既存の7世紀用と共通の四角面形式。体は数式から組んだ。節点と面番号はこの人体専用。

|キー|読めるもの|
|---|---|
|`*_vertices` / `*_faces`|float32 [80,N,3] / int32 [F,4]。0起点、対角線は0–2。三角形は012と023|
|`*_uv` / `*_yarn`|[F,4,2] の正規化 UV と [F,4,3] の織り座標。末尾の摩耗量は0|
|`*_rgb` / `*_vertex_rgb`|リニア RGB の平均色 [3] と頂点色 [N,3]|
|`*_material`|1 毛、2 細布、3 革、4 金属・飾り。厳密な材質と色は GLB 参照|
|`role motion fps height_m units up front loop`|服の記号、動作、再生・座標情報。ほかに検査値|

部品名は `robe`、`sleeves`、`shoes` など。各 `_vertices` キーからその接頭辞を列挙できる。同じ材質が複数ある場合も部品は区別する。髪とひげを服のファイルに保存し、交差検査では人体側として扱う。

### 札で呼ぶ

`cards/*.part.json` に対応。例は `PYTHONPATH=src python` から実行する。

```python
from cards import ephod
pose, nodes = ephod(height=1.7, action="stand", frame=0)
print(nodes["Gem01"].keys(), pose.chair * pose.scale)
```

戻り値は姿勢と、部品名→材質→頂点・法線・UV・色・三角形の組のリスト。札は Z が上、正面は −Y、元座標 (x,y,z) を (x,−z,y) にする。立位と着座は択一。原点は両足の間の床、座る時は腰の真下の床。レンズは横36 mm 換算、三方向は448×792、近景は1280×920。光の値は正面用で、図版ではカメラに合わせて光を回す。

## 検査と限界

- 全21着 × 3動作 × 2身長 × 80コマ。体、髪、ひげ、手と衣装全層を三角形の組で調べる。接地誤差は立位・着座で両足の悪い方、歩行で接地側。床下0.1 mm を超える沈み、接地誤差10 mm 超、同じ頂点の移動100 mm 以上、前後コマの中点からの差16 mm 以上で失敗。
- 札から1.70 m の人を立たせ、座らせて靴底と床の差を実測。GLB の全座標・面、中心視線の最初の遮蔽、三方向の枠内への収まりを検査。背景は開放。71画角で視線は対象に到達。両足とも誤差0.001 mm 未満。GLB の最大は4,394,264バイト、形式検査でエラー・警告とも0。
- 1.68 m の大祭司服の着座を実際に保存し、49組、80コマを読み戻した。体10,984三角形と服106,676三角形の交差0。全身と近景は配布する GLB を読み戻して描画した。

全10,080コマ中、体が衣装と交差したコマは0。条件別の数は [集計表](results.csv) で参照できる。

|動作|コマ数|交差した組|接地誤差の最大 mm|移動の最大 mm|中点との差の最大 mm|
|---|---:|---:|---:|---:|---:|
|立位|3,360|0|0.0002|7.36129|3.36384|
|歩行|3,360|0|0.0002|98.07926|10.10375|
|着座|3,360|0|0.0002|1.70305|0.10878|

### 残る弱点を大きい順に

1. 初見の人による三分類の正答率は未測定。特にバビロンの配色と職別の帽子には想像が多い。服だけで時代や役職を決める根拠にはできない。
2. 標準体の姿勢専用で、別の人体や GNM への直接の着せ替えは未検証。GLB は静止用。立ち座りの途中、外部の椅子や物との交差は検査範囲外。
3. 肩に丸みが強く、手、顔、ひげが定型的。重ねた帯や房同士の接触、布の裏に隠れる小物は残る。布や鈴は姿勢に追従し、慣性を独立に解いていない。
4. 石の銘は省略。金札は現代書体の字面を微小な四角面で置き、拡大すると縁に段差が見える。
