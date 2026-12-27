# Motion People v2

人物の年齢と動作から、毎秒 24 コマの全身メッシュと関節位置を生成する。片手で支える、二人で物を受け渡すなどの動きを、共通の時間と座標で扱える。寸法は m、上は +Y、基準の進行方向は +Z。姿勢は演出用で、医学的な推定には使えない。

## 最初の一回

Linux、Python 3.12、C++17 の g++、make、git、curl が必要。動画を書き出す場合は libx264 付き FFmpeg も用意する。初回だけ公式の重みを取得してローカルで変換する。[出典と利用条件](SOURCES.md) を参照。作業場所に 4 GB 以上の空きがあるとよい。

```sh
git clone --depth 1 --branch delivery-motion-people-v2 https://github.com/proofgauge/morphstage.git motion
cd motion/motion-people-v2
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

このフォルダから実行する。出力にはまだ使っていないファイル名を選ぶ。検査で問題があれば処理は失敗し、頂点列は書き出さない。`--report` を付けると失敗したコマも追える。

```sh
python motion.py walk work/walk.npz --age 25 --height 1.70 --speed 1.2 --seconds 7 --report work/walk.csv
python motion.py walk work/child.npz --age 8 --seconds 3
python motion.py walk work/older.npz --age 78 --shape woman --seconds 3
python motion.py lift work/duo.npz --seconds 3
python motion.py talk work/count.npz --gesture 1 --seconds 7
python motion.py write work/write.npz --seconds 20
```

| 動作名 | 動き |
|---|---|
| `walk`、`run`、`gate` | 歩く、走る、走りながら振り返る |
| `jar`、`cane` | 肩に載せて運ぶ、つえを使う |
| `wait`、`talk` | 体重移動と手組み、話す時の身振り |
| `sit`、`rise`、`kneel` | 椅子に座る、席を立つ、ひざをつく |
| `write`、`knead`、`wrap` | 筆記、生地を押す、布を巻く |
| `lead`、`lift`、`assist` | 子と手をつなぐ、抱き上げる、肩と腰を支える |
| `hug`、`handshake`、`shoulder`、`water` | 抱き合う、手を握る、肩に触れる、器を渡す |

- `--age` は 4〜100。指定だけで頭身、脚長、背中、歩調を変える。`--height` は身長を上書きする。`--shape` は `adult`、`man`、`woman`、`mother`。最後の二つは同じ体形で、抱き上げる姿勢と相手は `lift` で付く。
- `--seconds` は 1 コマ単位に丸める。単独の歩行では開始時から一定速で、最後のコマまで減速しない。`--speed` は m/s。脚長に対して速すぎると例外になる。二人歩行には共通の速度を使う。
- `--gesture` は 0 から順に、開く、数える、胸、下に押す、左右に分ける、頭だけ。省略時は 1.55 秒ごとに切り替える。`wait` は 8 秒、`write` は 14 秒以上で一連の変化を見られる。
- 二人の既定値は組ごとに決めてある。`lead` は 8 歳、`lift` は 4 歳と組む。ほかの組み合わせは `Take("lead", 7, Profile(34, "woman"), second=Profile(8))` のように指定し、必ず検査する。

## データの読み方

```python
import numpy as np
with np.load("work/duo.npz", allow_pickle=False) as packet:
    print(packet["fps"], packet["body"].shape, packet["body_b"].shape)
    print(packet["joints"][0, 0], packet["contacts_b"][0])
```

`body` は (コマ数, 37105, 3) の float32、`joints` は (コマ数, 64, 3)。すでに世界座標へ変換済みなので `scale` の二重適用に注意。頂点順は同じ Body 4.0 のまま。`contacts` は足ごとの接地フラグで、左列から X が負の側、正の側。二人目の配列には `_b` が付く。`prop`、`object_position`、`object_axes` は道具の種類、基準点、ローカル軸を列にした回転行列。空の `prop` の変換は使わない。器と水がめは底の中心、布は芯の中央、ペンは握り位置。`write` にはペン先の `tip_world` と筆を下ろす時刻を示す `writing` も入る。灰色の頭部カバー、衣服、机、道具は `studio.py` が描画時に作る。

## 見本を再生成する

比較相手は固定コミットから別の作業ディレクトリに取得する。以下は FFmpeg で無音の H.264 を作る。`--keys MNOP` だけなら旧版の取得は不要。`--keys 'L*'` で二人の接触と動作、体形一覧、回答用紙と答えを作る。出力フォルダは毎回替える。

```sh
git init -q work/baseline
git -C work/baseline fetch --depth 1 https://github.com/proofgauge/morphstage.git 04c5d26de57578b9077f57c6d362dd9416c1d42d
git -C work/baseline checkout --detach FETCH_HEAD
make -C work/baseline
export GNM_DIR="$PWD/assets/gnm"
python samples.py work/view
```

A〜I の 9 本は、名前と年齢を見せずに 3 区分を答えてもらう。身長を比べられるよう画角を統一した。J と K は同じ画角での左右比較。先に `test.txt` を読んで全員の回答を固定し、その後で `answers.txt` を開く。正答数を全回答数で割り、回答者数も記録する。現時点では外部の回答は未収集で、認識率の合否は未判定。

## 検査と結果

20 動作をそれぞれ 3、7、20 秒で生成した。体形別と見本用の条件を合わせた 79 組、延べ 21,840 人コマで、足裏のずれは最大約 1.38 mm。接触の 7,428 測定点で最大のすき間は約 2.54 mm。対象面のめり込み、三角形の交差、座面内部への侵入、急な跳ね、連続静止の検出はいずれも 0。外部観察者による判定は含めていない。

```sh
python -m unittest test_motion
python verify.py work/recheck.csv --jobs 2
python landmarks.py work/current.csv
src="$PWD/landmarks.py"
(cd work/baseline && python - baseline.csv < "$src")
```

`verify.py` は全身メッシュの全コマを検査する。長い二人用クリップではメモリを使うため、余裕が少ない時は `--jobs 1` を使う。[全コマの集計](checks.csv) は各行が一人分。二人の接触は 0 番の行にまとめる。空欄は対象外。[旧版との実測比較](landmarks.csv) は、7 秒の歩行で旧版の既定の歩調と今回の 25 歳の 1.2 m/s、78 歳の既定速度を比較する。旧版の膝は腰基準で 90.46 mm、今回の約 2.4 倍だった。 [調整方法と残る課題](直し方.md) も参照。

- 1.70 m、25 歳、1.2 m/s の歩行は最初の 4 歩が 66.07〜66.11 cm。着地時は足を約 14 度上げ、蹴り出しで約 30 度下げる。7 秒の立脚中はひざが 6.75〜11.77 度。
- 同じ歩行のひざの 1 コマ移動は、骨盤の平行移動を引くと最大 37.61 mm、地面基準では 87.36 mm。全身が平均 50 mm/コマ進むため、地面基準では 40 mm を超える。`knee_pelvis_mm` と `knee_world_mm` を分けた。`jumps` はこれとは別で、前後の速度の急な反転と中間点のずれを v1 と同じ式で判定する。
- 待機 8 秒で骨盤が 41.8 mm 移動し、荷重を抜いたひざは 12.2 度と 13.5 度。座る直前の上体は 21.9 度、着座後はほぼ直立。会話中の腰の移動幅は 32.8 mm。筆記は 14 秒で 5 行、15 区間、1 回のインク補給。
- `slip_mm` は床から 1.5 mm 以内に残った同じ足裏頂点が最初の接地点から動いた水平距離。`min_y_mm` は床との最小距離。走る時の空中局面と抱き上げた子は床を離れる。`quiet_frames` は全頂点がほぼ静止した連続コマ数。
- 接触区間の `gap_mm` と `depth_mm` は対象の二つの面を向かい合わせに投影し、0.71 mm 刻みで測った符号付き距離の最大値。指と手首は左右の点群の最近距離。`skin_hits` は自分の表面の三角形交差数、`cross_frames` は二人の表面同士の交差を検出したコマ数。これらは衣装や道具の検査ではない。
