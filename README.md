# Hands v1

年齢、体格、手仕事の強さと動作を指定して、24 fps の手の表面と関節を NPZ に書き出す。生成時に指と物の距離、三角形の交差、コマ間の動きを検査する。データの読み方は下記、寸法の根拠と利用条件は [出典](SOURCES.md)、計測結果は [検査表](checks.csv) を参照。

## 準備

Linux x86-64、Python 3.12、g++（C++17、OpenMP）、make、git、curl、sha256sum を使用。形の出力と検査は CPU だけで動く。初回の変換用に 2 GB 以上の空きを推奨する。

```sh
git clone --depth 1 --branch delivery-hands-v1 https://github.com/proofgauge/morphstage.git hands
cd hands
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r export-requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
make libsurface.so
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

同じ変換済みの `body.json`、`body.bin`、`parts.bin`、`rig.json` があれば、`requirements.txt` の依存と `make libsurface.so` だけでよい。変換済みのディレクトリを `GNM_DIR` に指定できる。単発では `--gnm` が優先。シェルを開き直したら仮想環境を有効にし、スレッド数を再設定する。

## 出力

```sh
python hands.py --age 70 --sex m --build thin --work 0.8 --seed 3 --pose write --seconds 5 hand.npz
python hands.py --age 25 --sex f --work 0.06 --seed 5 --pose cloth --report work/lift.csv work/lift.npz
python hands.py --age 45 --sex m --work 0.48 --seed 2 --pose lamp work/lamp.npz
```

`--age` は18〜99歳、`--sex` は m または f、`--build` は thin、normal、strong。`--work` は0〜1で、0に近ければ柔らかく、0.4前後は筆記など、0.8以上は関節が太く乾燥した外仕事の手。`--seed` は0以上の整数。`--seconds` は1秒以上、標準は4秒。短くすると受け渡しなどが速すぎて検査で止まることがある。まず4秒の例で試す。

新しい出力名を指定する。検査に失敗すると NPZ は確定せず、`--report` があれば失敗したコマまでの CSV が残る。1秒・片手あたり約17 MB、生成時は一時ファイルを含めて約2倍の空きが必要。

| 動作 | 内容 | 接触を測る指 |
|---|---|---|
| `write` | 葦ペンで線を引き、先を浮かせて戻す。手首と指の周期は別々 | 親・人差し・中 |
| `page` | 親指と人差し指で紙をつまんでめくる | 親・人差し |
| `scroll` | 巻物を押さえる | 人差し〜小 |
| `cane` | 杖を握る | 全指 |
| `lamp` | 下から支え、もう一方が取っ手を持ってから離す | 渡す手は親〜薬、受け取る手は親〜中。両手で支える時間あり |
| `cloth` | 布をまとめ、指を閉じながら持ち上げる | 親・人差し・中 |
| `bread` | 左右に引いてパンを割る | 両手とも親〜薬 |
| `warm` | 炭火の上に手をかざす | なし |
| `pray` | 両手を丸めて指先を合わせる | 左右の対応する全指 |
| `relax` | 手首に少し遅れて順に指を緩める | なし |
| `study` | 形を確認する開いた手 | なし |

## NPZ の読み方

```python
import numpy as np
with np.load("hand.npz", allow_pickle=False) as a:
    v = a["vertices"][0, 0]
    f = a["triangles"][0]
    rgb = a["albedo_srgb"]
    print(v.shape, f.shape, a["gap_mm"].max(), a["compression_mm"].max())
```

`T` はコマ数、`H` は手の数、`N` は片手の頂点数、`O` は接触物の数。長さは m、時間は秒。指の順は親指から小指。正面が手のひらになる座標で、静止した右手の指の方向が +Y、親指側が +X、手のひら側が +Z。

| キー | 形と用途 |
|---|---|
| `vertices` と `triangles` | (T,H,N,3) と (H,面数,3)。ワールド座標の頂点と0始まりの頂点番号。左手の面の向きは反転済み |
| `joint_xyz` | (T,H,5,4,3)。各指の付け根・2関節・先端の運動学上の基準点。親指は手根側・MP・IP・先端 |
| `angles_deg` | (T,H,5,4)。親指は対立・方位・仰角・IP屈曲、他は開き・MP・PIP・DIP。単位は度 |
| `material`、`nail_digit`、`albedo_srgb` | 頂点ごとの材質（1は皮膚、2は爪）、爪の番号（1〜5、皮膚は0）、0〜1の sRGB。`material_xyz` は模様を固定する座標、`creases` はしわ・乾燥の重み |
| `prop_center`、`prop_basis`、`prop_radii` | (T,O,3)、(T,O,3,3)、(O,3)。物の中心、基底の列、楕円体の半径または紙の半幅。円柱は (r,0,r) でローカル Y 軸に沿う。灯は本体と取っ手、パンは左右の順。細部や台は `studio.py` で生成 |
| `active`、`gap_mm`、`compression_mm` | (T,H,5) の接触指定と (T,) の最大すき間、最大押し戻し量。距離の2項目は mm。接触指定がないときは0 |
| `time`、`fps`、`schema` | 各コマの開始時刻、24、`hands.v1`。動作名と入力パラメータも格納 |

## 検査と描画

```sh
python -m unittest -v
python verify.py --jobs 3 --output work/recheck.csv
```

`verify.py` は6組の手で10動作を各96コマ計測する。検査表は各行の最大値と件数。並列実行では行順が変わる。特定の動作を再現するには `--poses write lamp` などを加える。

- 接触する指ごとに指腹の候補点を選び、描画用の三角形までの最短距離と解析形状への距離評価の大きい方を記録する。候補点で測る値は、指腹全体の最短距離の上限。祈る手は対称面に最も近い指先の対で測る。上限1 mm。`compression_mm` は押し戻した皮膚頂点の最大変位で上限2 mm。
- 円柱、箱、楕円体の内外と、書き出す精度に丸めた手どうし・小物との三角形の横切りを調べる。手の自己交差も全コマで検査する。共有辺と、自分の爪床に埋めた爪の根・側縁は除く。厳密な同一平面上の重なりやコマ間の連続衝突まで保証する検査ではない。
- `midpoint_mm` は隣り合う2コマの中点から中央の頂点が外れた距離の最大値。3 mm超を跳ねとして数える。`reversal_mm` は連続2区間の道のりから両端の直線距離を引いた値の半分。1.2 mm超、または3階差分の長さ `jerk_mm` が3.5 mm超のときを震えの候補として数える。24 fps 用の判定値。数値の合格と、初めて見る人の印象は別に扱う。

画像・動画を作る場合は Embree **4** の開発パッケージ（例として Debian 13 の `libembree-dev`）と libx264 対応 FFmpeg を追加する。出力先には新しいフォルダを使う。

```sh
make
OMP_NUM_THREADS=4 python render.py work/views
```

`--set movies`、`--set grips`、`--set ages`、`--set compare` で個別に描画できる。動画は896×624、無音、24 fps、各4秒。比較の左は GNM 由来の表面を同じ手首補正・寸法・関節制御で曲げたもの。右は皮膚の凹凸、色、爪を加えたもの。指の角度、物、画角と照明を左右で揃える。

布の折り目とパンの割れ方は指定した形の変化。受け渡しの両手は同じ寸法を使う。年齢や仕事の違いは描画用の表現で、初見の第三者による識別率は未計測。
