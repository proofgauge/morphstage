# 1世紀の歩兵と番人

[13体の静止モデル](models) ・ [見本 ZIP](preview/soldier-1c-v1.zip) ・ [資料と寸法](sources.md) ・ [直し方](直し方.md) ・ [限界と検査結果](notes.md)

## すぐ開く

Blender で「ファイル → インポート → glTF 2.0」を選び、models から1点読み込む。メートル単位。glTF 上は +Y が上、+Z が正面、負の X が人物の右。Blender では読み込み時に Z 上に変換される。頂点色・法線・埋め込みの色画像と凹凸を表示できるマテリアルプレビューで見る。

|ファイル|体と装備|
|---|---|
|recruit.glb|若い兵。青銅色の丸鉢、槍、楕円盾|
|veteran.glb|年上の兵。眉状の補強があるかぶと、投げ槍、楕円盾|
|centurion.glb|百人隊長。横飾り、補強帯、ぶどう材のつえ|
|watchman.glb|番人。頭布、木の棒、油灯|
|rank05.glb から rank13.glb|隊列用の兵9人。年齢、顔、体格、肌、布、盾などを変えてある|

腕や指は装備を持つ形で出力した。剣身はさやの中。Gladius blade、Gladius grip、Gladius grip ribs、Gladius crossguard、Gladius pommel、Gladius finial を一緒に動かす。Pugio も同様。各部の頂点が同じ座標系にあるので、体全体を移動するときは全ノードをまとめる。

GLB は各人の基本姿勢。アニメーションと骨格は収録していない。動作は関節を毎フレーム解いてから布と武具を合わせる。下記のコードで好きな時刻を静止モデルとして出せる。表示用モデルには GNM の形状パラメータや学習済みの重みを同梱していない。モデルの再配布時は [変更の告知](NOTICE.md)、[Apache-2.0](Apache-2.0.txt) とリポジトリの LICENSE を添える。

## 動きと比較図を見る

ZIP を解凍し、index.html をブラウザーで開く。最初の画面で人物名を伏せて比較できる。三面図は正面、人物の左側、背面の順。動画6本は各3秒、24 fps、960 × 540、無音。昼の丘と夜の列は 1920 × 1080。近接画像と検査表も入っている。ページを開かずに各画像・動画を直接見てもよい。

## 作り直す

以下は Linux での例。すべてこの README があるディレクトリで実行する。親ディレクトリの v5 コードを読み込む。新しい作業用フォルダを選ぶ。既存の画像やモデルに同名で出力すると上書きする。

```bash
python3 -m venv output/env
. output/env/bin/activate
python -m pip install numpy==2.5.5 scipy==1.18.1 Pillow==13.0.0
export PYTHONPATH="$PWD:$PWD/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
make -j2
```

Python 3.13.5、C++17、GNU Make、FFmpeg 7.1.5（libx264）と ffprobe で検査した。Blender 4.3.2 で13体のインポートを確認した。生成には Blender を使わない。

### v5 の体を指定する

既に v5 用の GNM Body 4.0 があるときは body.json、body.bin、parts.bin、rig.json のあるディレクトリを指定する。

```bash
export GNM="/absolute/path/to/assets/gnm"
```

新しく用意する場合は [公式 Body 4.0](https://huggingface.co/google/gnm-v4) の条件を確認し、gnm_body.npz を output/gnm_body.npz に用意する。以下は v5 指定のエクスポーターを作業用の写しで動かす例。エクスポーターと v5 のローダーが配布元の照合値を検査する。

```bash
python -m pip install absl-py 'etils[enp,epath]' einops immutabledict jaxtyping opt-einsum
git clone https://github.com/google/GNM.git output/GNM
git -C output/GNM checkout --detach 69a73d4e70c0daacdb2af9e71cc8e52260868781
git clone --filter=blob:none --no-checkout https://github.com/proofgauge/morphstage.git output/exporter
git -C output/exporter checkout b33712c8facedd6fec6c865a086f899a95612d4a -- tools
(
  cd output/exporter
  PYTHONPATH=../GNM python tools/export_gnm.py --weights ../gnm_body.npz --license-file ../GNM/LICENSE
)
export GNM="$PWD/output/exporter/assets/gnm"
```

### 1人を出力する

```bash
python binary.py output/models 0
python - <<'PY'
from pathlib import Path
from binary import export
export(Path('output/models'), 3, 'torch', 55)
PY
```

|動作|番号とコマ|
|---|---|
|march 行進|0、4、7|
|watch 立ち番|0〜12|
|dice 腰掛けてさいころを投げる|2|
|lean 槍に体重を預ける|0|
|torch たいまつを上げる|3|
|kneel ひざをつく|1|

各動作のコマは 0〜71。1秒目は24。表の組み合わせを全コマ検査した。台、腰掛け、さいころ、背景は stage.py の場面側にある。衣と持ち物は audit.scene が返す。計算途中は基準身長の座標。各部品の p に model 番号ごとの scale を一度だけ掛ける。

### 全体を再生成する

```bash
python verify.py output/checks
python binary.py output/models
python inspect_glb.py output/models output/checks/glb.csv
python pictures.py output/stills people
python pictures.py output/stills sets
python pictures.py output/stills films
python pack.py output/stills output/checks output/review.zip
```

出力は CPU とメモリを使う。映画用のフレームを個別に読む場合は pictures.frame を使う。例は次のとおり。

```python
from audit import Checks
from pictures import frame
frame(0, 32, 2, [Checks(), Checks()]).save('output/march.png')
```

[モデル別実測値](checks/glb.csv) と [589行の時系列・立ち姿の記録](checks/frames.csv) を収録した。検査を通った静止点だけで別の動きを保証することはできない。新しい装備や表情を作った際は同じ検査を行う。
