# 手と道具の動き v2　初回分

出力済みの motion/*.npz を NumPy で直接読める。5秒、24 fps、標準体格の14例。まず灰色と着衣の見本を見る場合は preview の ZIP を展開し、中の index.html を開く。通信も音も使わない。比較の対象者が2人いる場合は別々に順番を選ぶ。対応8組には左上から行ごとに時系列の60枚を付けた。生成前の index.html はひな型。

|キー|主な動き|
|---|---|
|rise / read / drape|杖を支えに2回揺れて立つ、本を止めてから顔を上げる、椅子に外套を渡して手を離す|
|underline / write / dip|左手を紙に置き、右手3指で下線・筆記・インク補充|
|mend / wake / bow|座って網目を広げて繕う、横を向いて肘を支えに起きる、立位から床に伏せて戻る|
|walk / welcome|手足が逆に出る歩行、戸を開けた後の招き|
|sort / choose / bring|金貨・果実・杯を隠さず見せる試験区間|

## 作り直す

Linux、Python 3.13、C++17、make、FFmpeg と ffprobe。仮想環境からこのフォルダで実行する。比較には隣の hands-on-things-v1 も必要。

```sh
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
make
python export.py all
python export.py read --profile elder --seconds 8 --out work
python audit.py
python cards.py --write
python -m unittest test_tracks
python movies.py /tmp/handreview
python package.py /tmp/handreview
```

```python
from timeline import Action, Person, Place
from move import Motion
from export import export, values
a = Motion(Action('rise', Person(1.708), 'cane', Place(.766, .441), seconds=5))
export(a, 'work/rise.npz')
data = values(a)
print(data['p'].shape, data['names'])
```

長さは m、Y が上、正面は +Z、本人の右は −X。Place は机高、座高、配置 x,y,z、向きの度数。--profile は man / tall / woman / elder。--bones file.json は skeleton.json 順で親からの長さ64個（根は無視、残りは正）、または静止座標64×3。--seat、--desk で家具を指定。標準環境の試験は3、5、8秒。速度を変えると枚数も変わる。

- np.load(path, allow_pickle=False) で読む。p はフレーム×64×3の関節位置、r は各関節の静止方向からワールドへの3×3回転。親に再乗算しない。静止点 rest、階層 parents、時刻 time、fps、名称 names を付けた。Motion 内は身長正規化済み。values で配置と実寸を反映する。
- 物は名前に _p と _r が続く。可変寸法は _stretch、把持区間は grip_right / grip_left、ペン先は tip、針は shuttle。外套は cloak_points と平らな状態の cloak_cut_m（1.4 m 四方、53×47）、網は net_points。全フレームに座標がある。
- *.part.json の呼び出しと実測外形は cards.py で照合する。固定の場所やカメラを持たない動作のため立ち位置・座席・視点の指定はない。

## 測り方

metrics.csv は14動作×4体格×3尺、計21,504コマ。空欄は対象外。接地中の足のずれと高さは表の精度で0 mm。連続する変位の内積が負のとき短い方を戻り量とし最大8.729 mm。把持中の指のすき間は最大0.608 mm。指節の31点と指の厚みから算出する食い込み上限は1.357 mm。物の把持軸付近で測り、硬貨は有限の形で扱う。

立位の膝7.45〜11.12度、休めた肘14.5度、手首の横23.27度未満・前後57.59度未満、指の反り0度。腕の挙上に対する鎖骨の回転は0.339〜0.342。歩く手足の前後相関は同側で−0.999。招きは55%以上、小物3種の見せ場で人形を除いた投影面積に対する可視率は76.7%以上。筆記中の先端誤差0.83 mm以内、顔上げ30.45度以上、枕の沈み20 mm、礼の額の高さ32.72〜39.19 mm。詳細は audit.py と弱点.md、出どころは NOTICE.md。
