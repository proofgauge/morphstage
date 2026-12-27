# 日常の服と靴　v1

[20着の静止モデル](models/) ・ [見本と布当て](preview/clothes-modern-v1.zip) ・ [交差数](結果.csv) ・ [1コマずつの検査](contacts.csv) ・ [直し方](直し方.md) ・ [弱い所](弱い所.md) ・ [出どころ](NOTICE.md)

## まず見る

ZIP を展開し、index.html を開く。採点は端末内で行う。views は左から正面、横、背中、着座。poses は歩行と膝立ち。light は車窓からの斜光、台所の暖色光、病院の白い天井光。室内のモデルは含まない。details は4種類の布を同じ範囲で見た画像と、雨具のポケット、シャツ、白いタブ、マフラーの4枚。

models/*.glb はそのまま Blender の glTF インポートで開ける。1単位が1 m、+Y が上、+Z が前。足裏を地面に合わせた立ち姿。Body、Upper、Trousers、Patch pocket、Shank、Sleeve hem、Shoe upper などに分かれている。素材の織り、凹凸、粗さの PNG は埋め込み。衣服の形、縫い目、留め具、各部の色は同じ頂点データから出力する。プレビューは別の CPU 描画器で、GLB 読み込み先の照明や布の反射は一致しない。

|使い分け|キー|
|---|---|
|家|sleep 寝間着と靴下、tee / tee-small / tee-loose 色・ゆとり・袖丈違いの半袖とジーンズ、gown ガウン|
|外|shirt シャツ、work 作業着、coat コート、rain 雨用上着、pullover セーター|
|礼拝|jacket ジャケット、dress ワンピース、cardigan カーディガン、pastor 白タブの平服|
|病院|nursing 看護用、patient 患者用、visitor 見舞い用|
|葬儀|mourning 黒ジャケット、black-dress 黒いドレス|
|防寒|winter つば付き帽子、ミトン、マフラー、コート|

## 体を動かす

GLB の利用だけなら追加のモデルデータは不要。再生成には Linux、Python 3.13、GNU Make、C++17、公式 Google GNM Body 4.0 の変換済みランタイムが必要。新しく変換する場合は、このリポジトリの [公式データ準備手順](../docs/gnm-recovery.md) と [ライセンス](NOTICE.md) を確認する。手元に公式の gnm_body.npz と Google GNM のソースがある場合、別の作業用コピーのルートで次を実行する。GNM のソースは 69a73d4e70c0daacdb2af9e71cc8e52260868781 に合わせる。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install numpy==2.5.5 scipy==1.18.1 Pillow==13.0.0
# すでに変換済みなら、次の3コマンドは不要
python -m pip install absl-py 'etils[enp,epath]' einops immutabledict jaxtyping opt-einsum
PYTHONPATH=/path/to/GNM python tools/export_gnm.py --weights /path/to/gnm_body.npz --license-file /path/to/GNM/LICENSE
python tools/check_gnm_pack.py
export GNM="$PWD/assets/gnm" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
cd clothes-modern-v1
make -j2
python export.py tee walk.npz --pose walk --frames 36
python export.py shirt office.glb --pose sit --size elder --color aabbc9
python export.py cardigan child.npz --size child --pose kneel
python export.py all out
```

GNM は body.json、body.bin、parts.bin、rig.json のあるディレクトリ。読み込みで重みの出所、点数、リグを検査する。既存の静止ファイルや NPZ は上書きしない。アクションは stand、walk、sit、kneel。--start は0起点。歩行1周期は man と woman が36、child が32、elder が42コマ。身長の設定は順に 1.790、1.640、1.272、1.680 m。体形は調整例で、子どもは頭身・幅・高さを変えた近似。サイズは採寸値ではない。

NPZ は 24 fps。body[T,37105,3] は GNM 順の位置、body_faces は可視部の三角面。衣服の各部品名の末尾に素材番号を付け、_vertices[T,N,3]、_faces[Q,4]、_uv[Q,4,2]、_rgb[N,3]、_material を保存する。すべて0始まりで、UV は布の m、RGB は線形。四角面を 012 と 023 に分けると静止版と同じ対角線になる。UV は先頭コマに固定。fps、look、profile、action も同梱。読み出し例は次のとおり。

```python
import numpy as np
with np.load('walk.npz', allow_pickle=False) as z:
    for name in z.files:
        if name.endswith('_vertices'):
            part = name.removesuffix('_vertices')
            print(part, z[name].shape, z[part+'_faces'].shape, z[part+'_uv'].shape)
```

自分の body 配列に着せる場合は、例えば `python export.py tee chosen.npz --body walk.npz --pose walk --size man`。入力の長さを使う。同じサイズと動きに近い頂点列を用意する。18点の近傍から局所の剛体変換を求めて補正する。大きな回転や異なるポーズへの自動変換には向かない。体との交差があればコマと部品を表示して止まる。

## 再検査

```sh
python audit.py
python verify.py
python plates.py out/images
python booklet.py out/images
```

audit は全20着で4体形それぞれの立位・歩行の8番・着座・膝立ちを検査。標準の体形ではさらに歩行1周期の全コマを検査する。キーと体形とコマの重複は除外。全身を隠さず、体表、目、歯の全三角面と上物の全三角面の交差を数える。結果.csv は各姿勢の検査件数と交差した三角形ペア数を並べる。姿勢間の補間や服同士の検査の範囲は [弱い所](弱い所.md) を参照。

### 実行結果

|検査|結果|
|---|---|
|体と着衣の交差|立位80、歩行798、着座80、膝立ち80、計1,038件で交差0。verify.py で20個の GLB から実際の面を読み戻して再確認し、交差0|
|形式|20着すべてを Blender 4.3.2 に読み込み。glTF Validator エラー0、警告0。2のべき乗以外の画像寸法の情報表示あり。最大7,545,968バイト|
|動作データ|winter の歩行36コマで27部品の接続は固定。0、17、35コマ目について元の座標と面に一致。平行移動した GNM 頂点への着せ直しを tee で確認|
|部品の再生成|別フォルダに20着を再出力してデータが一致。Python 367件、Studio 188件、型検査、ビルド、GNM の書き出しとパック確認、ベイク成功|
|目視|腰を2倍で確認し、シャツからのズボンの飛び出しと寝間着の背中の折り返しを修正。帽子に合わせて髪の量を減らし、手袋の形と編み目を変更。布当ては採点機能のみ確認|
