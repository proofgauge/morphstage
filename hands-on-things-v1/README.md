# 道具と手の動き

[動き一覧](tables/actions.csv) の key と同名の GLB を models から開き、アニメーションを再生する。人物は身長1.708 mを基準とする64関節の組み立て式の人形。受け渡しでは同じ階層を2組使う。動画だけを見る時は [actions.zip](preview/actions.zip) を展開し、index.html または A〜N の MP4 を開く。

## 呼び出す

Linux、Python 3.12 を使用。以下はこの README がある階層で実行する。GLB 生成は Python だけで動く。

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python src/export.py read --height 1.54 --desk .703 --seat .39 --mood hesitant --prop book --speed 1.18 --out work/short.glb
python src/export.py offer --prop book --coat 35577b --x 3 --y .1 --z -1 --heading 57 --out work/pass.glb
```

`prop` は一覧で対応を確認する。同じ動きで形の違う物を差し替えるには把持位置の調整が必要。色は6桁のRGB。配置は右手系、Y上、正面は+Z、位置はm、heading はY回りの度。家具の高さは床から測る。身長に合わせて手と物を同率で拡縮し、机と椅子の高さを指定寸法に戻して姿勢を解く。速さは0.65〜1.38倍。速くする時はキーの頻度も上げる。

```python
# PYTHONPATH=src python の例
from timeline import Action, Person, Place
from export import export
from move import Motion

m = Action('rise', Person(1.886), 'cane', Place(.841, .493), 1.0, 'weary')
body = Motion(m)
print(m.sec[-1], body.p.shape, body.r.shape)
export(m, 'work/stand.glb')
```

`body.p[frame,joint]` と `body.r` は配置前の基準身長での位置と回転。人物と物をまとめる placement に配置・倍率を適用する。体形のメッシュは各関節に固定。骨名・親子関係・親からの変位は skeleton.json に保持する。物は独立ノード。動画は同じ軌道を簡易スタジオで描くため、GLBを開くソフトの照明や布の陰影とは差が出る。

## テストと作り直し

```sh
python src/test_actions.py
python src/audit_actions.py
python src/export.py all
python src/replay.py
npm install --prefix work --no-save gltf-validator@2.0.0-dev.3.10
NODE_PATH="$PWD/work/node_modules" node validate.cjs
make
python src/view.py work/frames test
python src/view.py work/movies movie
python src/package.py work/movies
```

動画には g++ (C++17)、make、FFmpeg/libx264、ffprobe が必要。再計算では新しい動画用の空フォルダ名を選ぶ。test / movie の後ろに key を空白で並べると部分出力できる。movie の対象は timeline.DEMO の14件。索引や数表を作り直す時は全14本が必要。

元の体の検査には [基礎部品の初期設定](https://github.com/proofgauge/morphstage/blob/04c5d26de57578b9077f57c6d362dd9416c1d42d/README.md) で変換したファイルを使う。GNM_DIR に assets/gnm の絶対パスを設定し、make 後に `python extract.py`、`(cd base && python -m unittest test_motion)` の順で確認する。元の検査3件と追加の検査7件を実行済み。

## 確認値

[測り方](測り方.md)・[数表](tables/validation.csv)・[再生検査](tables/playback.csv)

|対象|結果|
|---|---|
|身長・机・座面の組（m）|1.540 / 0.703 / 0.390、1.708 / 0.766 / 0.441、1.886 / 0.841 / 0.493|
|plain、quick、hesitant、weary|通常、急ぎ、ためらい、疲れ。30動作の各組で時間と胸の平均傾きが4通り|
|計360条件、103,770コマ|握り97,188手コマ、5指の最大すき間0.864 mm以下、把持域の食い込み0|
|足と骨|接地205,188区間ですべり検出0、骨長差0.000001 mm未満|
|最大変位|指先32.232 mm、全関節35.698 mm以下。40 mm超過0|
|GLB 30本|Khronos のエラー・警告0。読み戻しの位置誤差上限0.000228 mm以下|
|無音動画|7組各2本、60 fps、287コマ、4.784秒未満。最大平均輝度変化0.157%未満|

## 弱い順

1. 初見の人が自由回答で動作を判別できる割合は未測定。特にパンを裂く時の断面と、電話を耳に当てる終点で物が小さい。採点手順はZIP内にある。
2. 接触は把持領域に対して測定する。戸と肘、机と袖など周辺物との全身衝突、手を離す途中の擦れ、指同士の重なりは未保証。手前から戸を見ると開き始めの人が隠れる。
3. 布の揺れや落下、水、炎は決めた軌道と形で表現する。座面の沈み、体重を受けた皮膚や布の変形、指先の肉の圧縮を解いていない。
4. 3組以外の身長と家具の組合せや再生機による補間は再検査が要る。歩行は足裏を水平にしているので、かかとからの体重移動は弱い。

[直し方](直し方.md) ・ [出典](資料.md)
