# Motion People v4

実測した腰・胸・腕・足の動きを GNM Body 4.0 の骨長に合わせ、足裏と手の接触を補正する。1〜2人、24 fps、3〜20秒。1単位は1 m、上は +Y、前は +Z。人物原本は別途用意する。

[比較動画](preview/motion-people-v4.zip) ・ [検査](検査.md) ・ [全測定値](measurements.csv) ・ [弱い所](弱い所.md) ・ [直し方](直し方.md) ・ [記録番号と利用条件](SOURCES.md) ・ [呼出し用 JSON](motion-people-v4.part.json)

比較する場合は ZIP を展開し、最初に `index.html` を開く。左と右を個別に選び、配置を反転して再評価できる。新版だけを見る場合は `照合用.csv` の2列目と3列目が灰色・衣装のファイル名。すべての動画は無音。バージョンの違いは外見から推測できる場合もある。

## 動作環境と準備

Linux、Python 3.12、make、g++ の C++17、Git、curl を使う。動画の再生成は FFmpeg と ffprobe、libx264 が必要。以下のコマンドは bash 用。動作記録の抽出結果は同梱してあり、元の BVH の取り直しは不要。

```sh
git clone --depth 1 --branch delivery-motion-people-v4 https://github.com/proofgauge/morphstage.git motion
cd motion/motion-people-v4
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r export-requirements.txt
make
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p work
git init -q work/GNM
git -C work/GNM fetch --depth 1 https://github.com/google/GNM.git 69a73d4e70c0daacdb2af9e71cc8e52260868781
git -C work/GNM checkout --detach FETCH_HEAD
git init -q work/exporter
git -C work/exporter fetch --depth 1 https://github.com/proofgauge/morphstage.git b33712c8facedd6fec6c865a086f899a95612d4a
git -C work/exporter checkout --detach FETCH_HEAD
curl -fL --retry 3 https://huggingface.co/google/gnm-v4/resolve/main/v4_0/gnm_body.npz -o work/gnm_body.npz
echo '262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353  work/gnm_body.npz' | sha256sum -c - &&
PYTHONPATH="$PWD/work/GNM" python work/exporter/tools/export_gnm.py --weights work/gnm_body.npz --license-file work/GNM/LICENSE --out assets/gnm
```

同じ変換済みパックがあれば、仮想環境で `python -m pip install -r requirements.txt`、`make` の後に `export GNM_DIR=/absolute/path/to/gnm` を指定すればよい。パックには `body.json`、`body.bin`、`parts.bin`、`rig.json` が必要。基準版のコードはこのフォルダに複製し、変更した。`work` 以下、元データ、生成キャッシュ、共有ライブラリは配布しない。

## 出力

このフォルダで実行する。出力ファイルは新しいパスを指定する。同名の CSV にコマごとの基準検査を記録し、追加検査を含む集計を標準出力に表示する。失敗した場合は NPZ を書かない。

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p work
python perform.py wait2 work/fold.npz --seconds 8
python perform.py run work/run.npz --seconds 3
python perform.py lift work/lift.npz --seconds 6
python perform.py shoulder work/shoulder.npz --height 1.60 --other 1.80 --seconds 6
python perform.py stairs work/steps.npz --seconds 20
```

|動作名|指定内容|
|---|---|
|wait0、wait1、wait2|手を合わせる、帯の近くで待つ、腕を組む|
|wait3、wait4、wait5|手首に手を重ねる、つえで待つ、子どもが手を下げて待つ|
|run|前進する走行。平均 3.2 m/s、端の歩数を調節する|
|lift、hug|子を抱き上げて下ろす、近寄って抱きしめて離す|
|shoulder|一人目の手を二人目の外側の肩へ置く。身長を m で指定できる。等身長のほか、1.60 m と 1.80 m の両方向を検査|
|assist|老人が左手を隣の人の上腕に当て、隣の人は背に手を添える|
|slope、stairs|10度の上り坂、踏面 46 cm、蹴上 13.3 cm の上り階段|

既定は6秒。入力秒数を 24 倍して整数コマに丸める。身長は検査表の組み合わせを推奨する。範囲外の長さは拒否する。下り坂や別の動き用に残した `motion.py` のコマンドは v3 互換。今回の入口は `perform.py`。

### Python

```python
from perform import action
from wardrobe import picture
from examine import advance

take = action(name="wait0", seconds=6.0)
frames = next(iter(take))
picture(take, frames, take.case, scale=2).save("work/still.png")
print(frames[0].body.shape, frames[0].joints.shape)
print(advance(take.a.clips[0].walk, take.frames / 24))
```

`action` は反復可能な `Capture` を返す。1コマは人物順のタプル。身長差を指定するときは `Capture("shoulder", 6, 1.60, 1.80)`。コマ列だけを取得する API は試作用。納品キャッシュの検査を行う場合は `motion.export(take, Path("work/test.npz"))` を使う。

NPZ は `numpy.load(path, allow_pickle=False)` で開ける。T は秒数×24。20秒の二人分の体表は約 427 MB。検査と配列の複製にも作業メモリーが要る。

|キー|意味|
|---|---|
|fps、scale|毎秒のコマ数、体格の倍率|
|body、joints|ワールド座標の体表 (T, 37105, 3) と関節 (T, 64, 3)。体表は float32|
|contacts|左右の足裏の最低点が床上 1.5 mm 以内かを示す (T, 2)|
|object_position、object_axes、prop、action|小道具の原点、回転行列、種類、基礎動作。待機は wait、坂と階段は walk|
|末尾の _b|二人目がある場合の人物別の同じ項目。fps は共通|

0から T−1 までを再生し、同じ開始コマを二重に挿入しない。走行・歩行は地面も進むので、繰り返すたびに `advance` の3成分を座標に加える。階段の k 段目の中心は Z = 0.064 + k × 0.46 m、高さは Y = k × 0.133 m。最初の踏み替え前に一段低い足場も描く。坂の高さは Z × tan(10°)。衣装と髪は検査表示用で、体表 NPZ には含まれない。

## 検査と比較の再現

```sh
python -m unittest -v test_motion test_capture
python examine.py work/check.csv --jobs 3
python validate.py work/check.csv
python check_legs.py
git init -q work/baseline
git -C work/baseline fetch --depth 1 https://github.com/proofgauge/morphstage.git 14677afe2ab5ae0ccdb29ef16806b0a1f77a1689
git -C work/baseline checkout --detach FETCH_HEAD
make -C work/baseline/motion-people-v3
python movies.py work/films --baseline work/baseline/motion-people-v3
python movies.py work/films
python package_preview.py work work/review.zip
```

検査は実際の体表を全コマ解く。`check_legs.py` は走行、坂、階段の上着の断面を調べる。短い確認には `python examine.py work/short.csv --seconds 3 --jobs 2` と `python validate.py work/short.csv --seconds 3`。動画1組は両方の movies.py に同じ `--only hug` を追加すれば再生成できる。ZIP は13組がすべてそろったときに作る。通信しない比較画面で、二人に逆順で評価してもらい、回答と照合表を突き合わせる。

再抽出する場合のみ、[条件](SOURCES.md)を確認してから別の作業コピーで `python collect.py work/bvh` を実行する。未取得の元ファイルを読み、SHA-256 が一致したものから `curves.npz` を再構成する。配布先が範囲要求に応じない場合は、指定のアーカイブから該当する BVH を `work/bvh/<記録番号>.bvh` として事前に入れる。変換単体を販売できない記録が含まれる。

### 比較結果を集計する場合

二人が別々に、順番1と順番2をそれぞれ一つだけ使う。各動作で灰色と衣装を選び、どちらも最初の配置で回答してから「左右を交換」で再度回答する。13動作で一人52件。保存した二つの JSON を ZIP の展開先に置き、その場所で次を実行する。通信は行わない。

```sh
python votes.py votes-1.json votes-2.json results.csv
```

左右交換後も同じ動画を選んだ場合はそのファイル名を、左右が同じなら「同じ側」を記録する。「同じ」「わからない」と左右の選択が混じった場合は「保留」。二人とも2回ずつ同じ動画を選んだ場合だけ最終列を埋める。「照合用.csv」で版を調べる。記入漏れ、順番違い、別の動画の回答は受け付けない。誰が回答したかは収集せず、別々の人が回答したかどうかの認証はしない。
