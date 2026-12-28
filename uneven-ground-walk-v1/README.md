# でこぼこの道を歩く

高さ画像と道の点列から、毎秒24コマの歩行を計算する。各足の置き場を決め、靴底に合う平面を求める。片足が空中にある間は支持足の位置と向きを固定する。段の高さを使って、着地の前から腰の位置、ひざの曲げ、視線を変える。

[6場面の点データ](tracks.csv) ・ [場面別の測定](checks.csv) ・ [地面と体の組み合わせ](matrix.csv) ・ [検査と弱点](検査.md) ・ [直し方](直し方.md) ・ [出典と利用条件](SOURCES.md)

## すぐに点を取り出す

このフォルダを作業ディレクトリにする。記録済みの動きは Python 3.12 の標準ライブラリだけで読み出せる。ネットワーク、認証、人体モデルは不要。

```sh
python3 -S points.py read rock 76
python3 -S points.py read help 48 --actor 1
```

`points.sample("trace", 60, 1)` も同じ辞書を返す。`time` は秒、`left` と `right` は支持フラグ。`points` の値は世界座標の (X,Y,Z) を m で表す。上が +Y、始点での進行方向が +Z。上が Z の系へ渡すときは、対象の座標系の向きを確認し、例えば右手系で +X を保つなら (X,−Z,Y) とする。

| case | 内容 | コマ数 |
|---|---|---:|
| climb | 荷物を背負い、左右交互に上がって戸口でかがむ | 118 |
| cane | 杖をつき、毎段両足をそろえて下りる | 176 |
| rock | 岩に手を置き、少し止まって横向きに下りる | 184 |
| help | 傾いた石の道で隣の人の手を取る | 112 |
| trace | 砂で先行者の足跡に足を置く | 123 |
| mud | 荷物を背負い、ぬれた土で歩幅を狭める | 113 |

`tracks.csv` は1人1コマ1行で、コマと人物の番号は0から始まる。2人の場面では同じ `frame` の行を同時に使う。`lockL` と `lockR` は着地と離地の境目で両方1になる。19点には胴体、両目、両腕と両脚が含まれる。`focus` は視線の先の点。杖の先端と握りは `tip` と `grip` で、杖がなければ空欄。靴底の接点と足首の関節は高さが違う。

## 新しく計算する

Linux、Python 3.12、make、C++17 の g++、[依存パッケージ](requirements.txt) と検証済みの GNM Body 4.0 変換データを使う。画像からの計算も映像出力もローカルで行う。動画出力だけは libx264 付き FFmpeg が必要。

1. 手元の変換データ `body.json`、`rig.json`、`body.bin`、`parts.bin` を同じディレクトリに置く。付属のモデルを探す必要はない。利用者が持つ変換データを環境変数 `GNM_DIR` で指定する。未変換なら [変換手順](SOURCES.md) を参照。欠けている時は処理を止める。
2. 次の例では手元に用意したパッケージを `wheels`、変換データを `assets/gnm` に置く。依存パッケージが導入済みなら `make` から始める。

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --no-index --find-links wheels -r requirements.txt
make
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 GNM_DIR=assets/gnm
python example_map.py trial
python points.py generate trial/run.json trial/path.csv
python points.py read custom 20 --source trial/path.csv
```

`example_map.py` は新しいディレクトリに16ビットの階段画像と設定例を作る。自分の画像を使う時は設定と同じ場所に置き、`image` をそのファイル名にする。生成先は新しい名前を選ぶ。

| 設定 | 意味 |
|---|---|
| map | 8または16ビットのグレースケール PNG。列は +X、行は +Z へ進む。`origin` は左上の画素中心の [X,Z]、`cell` は画素間の [X間隔,Z間隔]。高さは `offset + 画素値 × metres_per_code` |
| map.material | `stone`、`sand`、`mud`。砂の沈みは16 mm、ぬれた土は9 mm |
| path | [X,Z] の点を進む順に2点以上。段では最初と最後を踏み面の中央に置き、脇に足と杖の余白を残す |
| person | `age` は18〜100歳、`height` は1.35〜2.05 m、`kg` は35〜145 kg、`shape` は adult、man、woman、`load` は0〜30 kg、`cane` は真偽値 |
| paired、sideways、rest | 両足をそろえる、横を向く、休止する着地点番号。省略時は67歳から両足をそろえる。横向きでも両足をそろえる |

高さ画像を入力とする。1地点に上下2枚の床を持つ構造には対応しない。足を置けない段や範囲外の入力では `登れない` と理由を返す。計算後の検査に失敗した場合も新しい表を保存しない。

## 例の再生成と検査

```sh
python -m unittest -v test_walk
python audit.py measured
python audit.py measured --matrix
python view.py study
```

最後のコマンドは6本の無音動画を新しい出力先に生成する。1本だけなら `python view.py study2 --case rock`。最初の動画は平地からの補正と今回の歩行を並べた比較用。どちらがどちらかは評価後に [検査の記録](検査.md) で確認する。

Python では `walk.walk(name="up", steps=6)` で標準の歩行、`examples.take("help")` で介助を組み立てる。後者は `.count` コマあり、`.sample(48, skin=True)` で人物ごとの `p` (64関節)、`r` (バインド姿勢からの回転)、`skin` (表面の頂点) を得る。姿勢を変更する場合は [直し方](直し方.md) を参照。
