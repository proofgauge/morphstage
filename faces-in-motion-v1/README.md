# Faces in Motion

24 fps の顔と呼吸の動き。数値だけなら NumPy と Python で使える。専用の顔モデルは配布しない。試写では Head v8 の同じ顔を保ち、Motion Base v1 の待ち姿に重ねた。

## まず見る

`preview/faces.zip` を展開する。初見で試す場合は、見本の対応表を読む前に `blind.html` をブラウザで開く。通信・回答の保存はない。1回の判定は無音の6問と、同じ人の8秒の待ち姿の左右比較。順序は毎回変わる。

| ファイル | 見るところ |
|---|---|
| 1〜6.mp4、同番号の JPG | 左から若い男性、若い女性、高齢女性。同じ動きでも速さと動く幅が違う。動画は各3秒。静止画は51コマ目を拡大 |
| A.mp4、B.mp4 | 同じ人物・体の動作・カメラ・服・照明。8秒ずつ |
| sizes.mp4 | 同じ動きを頭頂からあごまでが画面高の5%、15%、35%になる基準倍率で同時に表示。首振りによる投影長の差は残す |
| english.mp4 | 短い英語 “We move on. Be free.” を想定した発音。左は正面、右は横。音源なし。区間は example.csv |
| lines.mp4 | 4行を左から右へ。行末から行頭へ短く戻る |
| breath.mp4 | 左から疲れ、寒さ、泣いた後。肩と鼻の動きの差 |

<details><summary>対応表を開く</summary>

1 は考える、2 は祈る、3 はこらえる、4 は静かな悲しみ、5 はほっとする、6 は驚く。A は体の待ち動作に顔の動きを足さない比較用、B は視線の移動、まばたき、首、息を足した例。両方とも骨格から来る頭の動きは残す。

</details>

## 数字だけを使う

Linux、Python 3.12 で確認。コマンドはこのフォルダから実行する。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python src/drive.py work/first --mood wait --age 70 --seconds 60
python src/drive.py work/second --mood think --seconds 3 --strength .7
python src/drive.py work/third --mood speak --phones example.csv --seconds 4
```

出力先は新しいフォルダを指定する。controls.csv の時刻は秒。yaw は右（+X）を向き、pitch は見上げ、roll は正面から反時計回り。eye_x と eye_y は頭から見た相対角度。角度は度、focus_m は両目の中点から目標までの m。blink は 0 が開眼、1 が閉眼。鼻、肩、胸の値は頭頂からあごまでの高さ H に掛ける。その他の値は混合係数。口は rest、seal、wide、teeth、round、open の和が1になる。体格・年齢・頭の形をそのまま使い、既存リグの対応するチャンネルだけに重ねられる。

`--mood` は wait、sad、surprise、think、hold、relief、pray、speak、read、base。base は追加なし。`--strength` は感情の強さ 0〜1。0 でも生理的なまばたきと息は続く。`--breath` は rest、tired、cold、after。`--age` は動きの年齢 18〜100、`--seed` は個人の息の位相とまばたきの間隔。

## 立体に重ねる

Git、make、C++17、FFmpeg（libx264）、ffprobe を用意。Body 4.0 の変換済み body.json、body.bin、parts.bin、rig.json が必要。重みが手元にない場合は [Motion Base v1 の最初の一回](https://github.com/proofgauge/morphstage/blob/04c5d26de57578b9077f57c6d362dd9416c1d42d/README.md) の環境構築と変換を別フォルダで行う。関連する利用条件は [出どころ](出どころ.md) にまとめた。

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export GNM_DIR=/path/to/assets/gnm
sh setup.sh
python src/drive.py work/face --actor G --mood relief --seconds 3 --strength .85
python src/drive.py work/words --actor B --mood speak --phones example.csv --seconds 4
python -m unittest discover -s tests
python tests/full.py ABCDEFGHJKLN
```

setup.sh は公開の2つの版を固定して work 以下にコピーし、CPU 描画と体の計算をビルドする。`--actor` は Head v8 の cast.csv の ID。`--table` で同じ形式の別の配役を指定可能。`--body` で Motion Base v1 の NPZ を読める。body 配列は時刻順の (コマ数,37105,3)、24 fps、m 単位。省略時は wait を作る。

出力は時刻が先頭の NPY。skin、eye、water、teeth、tongue は m、+Y が上、+Z が正面。topology.npz の同名三角形で描画する。body は頭も置換した全身。body の三角形には首より上が含まれないので、skin も一緒に描く。source_index は skin から体の点番号への対応。delta_H は頭の回転と首の接合前の移動量。neutral_mm に delta_H × height_mm を加えると顔のローカル座標になる。centres と axes は両眼の中心と単位視線。髪と衣は試写のみに使う。

## 見本を作り直す

作業用の空き 3 GB 以上を用意する。再生成では work/samples、tables、preview の同名出力を更新する。

```sh
python src/clips.py B
python src/clips.py G
python src/clips.py K
python src/pack.py
```

### 表の読み方

- tables/actors.csv は各人の H と点数。channels.csv は全制御値、points.csv は顔の主要17点の各コマの移動量（H 比）。peaks.csv はそれぞれ最大に動いたコマの XYZ と頭の頂点番号。右は人物の右。
- frames.csv は右目、左目の順に見える面積（mm²）、最も開いた高さ、幅（mm）、許容範囲外の標本数、閉じ具合、移動と飛び。audit.csv は動画ごとの集計。movies.csv は再生時間、復号後の連続コマの全体平均輝度の最大変化率とバイト数。
- 眼球とまぶたの表面を頭の正面から 0.10 mm 間隔で別々に計算し、手前に眼球が来る標本を数える。全閉時には面積 0 を要求。開眼時も眼球中心から左右16.4 mm、下9.02 mm、上8.65 mm を超えた露出を止める。中心固定と瞳孔の向きは別の姿勢試験で確認する。
- 1コマだけの飛びは、同じ点が前後どちらからも 1.3% H より離れ、前後間は 0.3% H 未満のとき。連続コマ間 7.5% H 超も停止。顔、眼、歯、舌の局所座標、接合した顔、眼、全身の座標で調べる。目の速い動きも検査対象。毛先の各線や単一画素の変化はこの数には含めない。

調整方法と現状の制約は [直し方](直し方.md) に記載。
