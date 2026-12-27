# Motion People v3

手足の位相、歩く道、体格、待つ時のしぐさ、相手との接触を指定し、毎秒 24 コマの関節と表面を生成する。単位は m、上は +Y、正面は +Z。既存の GNM Body 4.0 を手元で読み込む方式。重みや動画はこのフォルダに入っていない。

[実測表](measurements.csv) ・ [旧版との比較](comparison.csv) ・ [検査条件と弱点](検査.md) ・ [直し方](直し方.md) ・ [出典と利用条件](SOURCES.md)

## 最初の一回

Linux、Python 3.12、C++17 の g++、make、git、curl が必要。動画を書き出す場合は libx264 付き FFmpeg も用意する。初回だけ公式の重みを取得してローカルで変換する。[出典と利用条件](SOURCES.md) を参照。作業場所に 4 GB 以上の空きがあるとよい。

```sh
git clone --depth 1 --branch delivery-motion-people-v3 https://github.com/proofgauge/morphstage.git motion
cd motion/motion-people-v3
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

すでに同じ変換済みの `body.json`、`body.bin`、`parts.bin`、`rig.json` がある場合は、`requirements.txt` の依存だけを入れ、`make` 後に `export GNM_DIR=assets/gnm` の右辺に変換済みファイルのあるディレクトリを指定する。別のシェルでは仮想環境を有効化し、上のスレッド数も再設定する。

## 動かす

このフォルダで実行する。未使用の出力名を指定する。検査に通らない場合はキャッシュを書き出さない。`--report` があると、各コマの失敗箇所を CSV で追える。2人の 16 秒は全身データだけで約 342 MB になる。検査用の一時メモリーにも余裕を取る。

```sh
python motion.py walk work/slow.npz --speed 0.5 --seconds 7
python motion.py walk work/bend.npz --path '[[0,0],[0,1],[0.5,1.5],[1.2,1.5]]' --report work/bend.csv
python motion.py walk work/hill.npz --path '[[0,0],[0,2]]' --slope -10
python motion.py walk work/stairs.npz --path '[[0,0],[0,1.36]]' --stair 0.18
python motion.py run work/child.npz --age 6
python motion.py gate work/hem.npz --shape woman --age 28 --hem
python motion.py wait work/watch.npz --wait 2 --seed 17 --seconds 16
python motion.py lift work/lift.npz --seconds 3
```

| 動作 | 指定方法 |
|---|---|
| `walk` | 平地は `--speed` を毎秒 0.3〜1.4 m で指定。`--path` は横と奥行きの点列。始めと終わりで両足を止め、道の長さと秒数から速度を決める。速度の同時指定は不可 |
| 坂と階段 | +Z に進む直線で、坂の角度 `--slope` は ±10 度まで。階段は `--stair` が 1 段の高さで ±0.15〜0.18 m。符号が負なら下り。段数は距離を 0.34 m で割って丸める。坂と階段は別々に指定 |
| `run`、`gate` | 走る、走りながら横を見る。成人女性の標準は片手ですそをたくし上げる形。`--hem` または `--no-hem` で切り替える |
| `jar`、`jar_rest`、`cane` | 肩に載せて歩く、置く前に立って持つ、つえで歩く。`jar_rest` は静止区間で、壺を床に置く手順は含まない |
| `wait` | `--wait` の 0 は手を組む、1 は帯に手、2 は腕組み、3 は手首に手、4 はつえ、5 はもじもじする。省略時は `(seed - 4) % 6`。隣同士の種を 1 ずつ変える。種は視線や呼吸の時刻にも効く |
| `lead`、`lift`、`assist`、`hug`、`shoulder` | 手を引く、抱き上げる、腕にすがる、抱き合う、肩に手を置く。`--stoop` は第1人物の背中の丸み。0〜1 で、腕や指の接触計算の前に反映する |
| `sit`、`rise`、`knead`、`wrap` | 椅子に座る、立ち上がる、こねる、巻く |
| 旧動作 | `talk`、`kneel`、`write`、`handshake`、`water` は引き続き利用可能。新版の実測表の対象外 |

### 2人の年齢を変える

```python
from pathlib import Path
from partners import Take, Profile
from motion import export
from studio import view

clip = Take("lead", 3, Profile(80), Profile(6), stoop=1, seed=4)
rows, issues = export(clip, Path("work/pair.npz"), Path("work/pair.csv"))
frames = next(iter(clip))
view(clip, frames, dressed=True, scale=2).save("work/pair.png")
```

`body` は時刻順の 37,105 頂点、`joints` は 64 関節で最後の軸は x, y, z。`contacts` は 2 足の接地、`object_position` と `object_axes` は小物の位置と向き。第2人物には `_b` が付く。`numpy.load` の `allow_pickle=False` で読める。衣服は `studio.view` で描く見本で、頂点キャッシュには含めていない。

### 検査を再現する

```sh
python -m unittest -v test_motion
python matrix.py work/check.csv --jobs 2
python verify.py work/check.csv
```

`matrix.py` は全身の三角形を毎コマ検査するため時間がかかる。対象を絞る場合は `--select walk run wait0` のように指定する。`verify.py` は全項目の表だけを受け付ける。体格の対応は `matrix.take_case` を参照。

### 旧版と見比べる

旧版も同じ環境でコンパイルする。以下の `work` は手元の作業領域として使い、キャッシュ、画像、動画を Git の管理対象から外す。

```sh
git init -q work/baseline
git -C work/baseline fetch --depth 1 https://github.com/proofgauge/morphstage.git 2de30f35e824dd7483b30ab6baaffd7d3fdc6c04
git -C work/baseline checkout --detach FETCH_HEAD
make -C work/baseline/motion-people-v2
python compare.py work/traces --reference work/baseline/motion-people-v2
python samples.py old work/images --reference work/baseline/motion-people-v2
python samples.py new work/images
python samples.py pack work/images --output work/view --crf 20
```

`clay.mp4` と `cloth.mp4` は同じ順序で各 3 秒。`clips.csv` が目次。比較の前には動画と答えの `key.csv` を見せず、`cards` だけを渡す。左右の並びは場面ごとに変えてある。各カードは左上から右へ 6 組ずつ、次の行へ進み、1/12 秒おきの全 36 組を読む。初見の 2 人が別々に `judge-1.csv` と `judge-2.csv` に A、B、同等のいずれかと理由を記入する。採点を終えてから答えと照合する。
