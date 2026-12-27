# 頭髪とひげ

公式の GNM Body 4.0 の顔を共通に使い、毛の形を取り替える。髪は M01〜30、F01〜20、C01〜10、E01〜06。順に男性向け、女性向け、子ども向け、薄い髪。F の13種には頭布が付く。B01〜20 はひげで、髪と組み合わせられる。顔や年齢の形を変えずに比較できる。

## 準備

Linux、C++17、OpenMP、make、Embree 4 の開発用ヘッダーと共有ライブラリが必要。動画には FFmpeg、libx264、ffprobe を使う。既に下記の公式ファイルがある場合は、部品フォルダで `python -m pip install -r requirements.txt`、`make` を実行し、`GNM_DIR` に変換済みのフォルダを指定する。

```sh
git clone --depth 1 --branch delivery-hair-beard-v1 https://github.com/proofgauge/morphstage.git locks
cd locks/hair-beard-v1
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r export-requirements.txt
make
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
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
export GNM_DIR=assets/gnm
```

ライブラリのファイル名に版番号が付く場合は `make EMBREE=-l:libembree4.so.4` が使える。別の検索先は CPPFLAGS と EMBREE で設定する。`runtime.sha256` は検査に使った変換後の照合値。公式の入力がそろわない時は読み込みを止める。

## 1人の髪を作って使い回す

```python
from hair import Hair, prepare

prepare()
h = Hair("M05", "B05", mm=80, fill=.95, kink=.42, grey=.1, line=4)
for frame in (0, 24, 48, 95):
    fibres = h.frame(frame / 24, "wind", secondary="turn")
    print(h.depths(fibres))
    h.render(fibres, az=26, elev=6, aa=2).save(f"head-{frame:03d}.png")
```

- `prepare` は表面と衝突判定用の表をプロセスで共有する。`Hair` は生成した毛と毛先の移動範囲を保持する。`frame` は時間を秒で受け取り、任意の時刻へ移動できる。`rest`、`walk`、`turn`、`breeze`、`wind` が使える。2.86秒で外力が終わり、慣性が残る。
- 出力は形状 `(本数,19,4)` の float32。最後の4列は X、Y、Z、半径で、すべて mm。Y が上、+Z が顔の正面。`h.rgb` は各束の線形色。根元は先頭。`h.base` は読み出し専用として扱う。ほかの描画器では座標と半径を1000で割って m に換算してから頭部の変換を掛ける。
- `render` は頭部確認用の平行投影。`span` は幅 mm、`az` と `elev` は方位・仰角で度数。`depths` は顔を含む肌、肩に掛けた衣、頭布の順に最大の入り込みを返す。`gallery.pose` は動作の確認用に首から上の向きと上下動を相対カメラで表す。全身の移動は呼出側が与える。
- `styles.csv` が一覧で、各 `cards/*.part.json` は初期値の呼び出しと繊維だけの外形寸法を持つ。装着品のため地面、座席、固定カメラは持たない。

## 再生成

```sh
python verify.py
python gallery.py stills
python lineup.py
python gallery.py wind
python footage.py
```

`proof` に全種類の一覧、近景8枚、輪郭試験、24 fps の動画4本ができる。2回目の動画作成には既存のファイルがない作業先を用意する。一覧で B の比較に使った頭髪はすべて M08。輪郭の紙は印刷時に拡大縮小せず、左の線が10 mmになることを確認する。

[検査の表と限界](検査.md) · [時代と資料](SOURCES.md) · [直し方](直し方.md) · [利用条件](LICENSE)
