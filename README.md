# 群衆を置く

座席や足元の座標を渡すと、人物ごとに体格、顔の寸法、服、役割、振り向く時刻を決め、24 fps のデータと無音動画を作る。初めに [見本 ZIP](preview/crowd.zip) の listen.mp4 を開き、席の対応は listen-top.jpg で確認できる。

## 動かす

Linux、Python 3.12、OpenMP 対応の g++、ffmpeg と ffprobe を使う。ffmpeg は libx264 を有効にする。Debian 13 で g++ 14.2、FFmpeg 7.1.5、NumPy 2.3.5、Pillow 13.0 を確認した。GPU、外部モデル、追加ダウンロードは不要。最初の呼び出しで work/ に共有ライブラリを作る。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python crowd.py --place seats.json --people 80 --mood listen --look 0,1.2,0 --seed 5 --seconds 6 out/listen
.venv/bin/python crowd.py --mood wait --people 60 --view close out/wait
.venv/bin/python crowd.py --mood walk --people 40 --view back out/walk
.venv/bin/python crowd.py --mood far --people 300 out/far
.venv/bin/python joints.py out/listen
```

各フォルダーに people.json と poses.npz、動画 preview.mp4 を書く。同じ場所では同名の出力を更新する。動画が要らなければ `--data-only`。規定では4秒、幅960画素、16対9、4スレッド、縦横2標本ずつ。幅は `--pixels 1536` のように32の倍数で選ぶ。`--aa 1` は試写、`--aa 2` は納品見本と同じ。視点は front、back、top、close。着席の正面は広間の中心から片側を見る。全80席を見るには top、発言者や手元を追うには close を使う。

| モード | 人数 | 動き |
|---|---:|---|
| listen | 80 | 7世紀の司教。話し手が一人手を挙げる。ほかは耳を寄せる、本を読む、うつむく、聞き手に戻る |
| wait | 60 | 1世紀の立ち姿。57人の足場に抱き手3人を含め、幼児3人も個別の顔と体を持つ。杖、会話、前をのぞく姿勢 |
| walk | 40 | 足を着く地点と時刻を個別に決め、七歩ごとに短い両足支持を置く。歩幅と速度は各人に保存 |
| far | 300 | 投影サイズを抑えた遠景。顔の小部品と指を省き、衣の分割も減らす |

## 次の工程に渡す

位置と長さは m、時間は秒、角度は rad。場所の JSON は配列で、右が X、奥が Y、上が Z。床の高さは0。各行は次の形式で、向きは床に投影した後で正規化する。

```json
[{"node":"C01","position":[-2,0,0],"forward":[1,0,0],"chair_height":0.46}]
```

元の広間の `seat_center_m` 形式もそのまま読める。座面の Z を椅子の高さに使う。席の範囲は0.36～0.55 m。位置を渡さない場合、着席は同梱の80席、他は自動配置。立ち待ちでは総数のうち最大3人を抱かれる子に割り当てる。`--look` だけは人体側の Y 上向きの順番で `X,高さ,奥行き`。目標を真後ろに置くと首の角度上限で止まる。

- **people.json** の actors は ID 順。node は設置先。carrier は抱き手の ID。head は顔の寸法、body は身長と体格、cloth は元の仕立て行、render は実際の46変数。色の RGB は0～1の線形近似で、表示色を二乗した値。delay は注視を始める時刻、span は移行に使う秒数。歩行では両足停止を除く時計を使う。
- **poses.npz** に float32 で profiles［人数,46］、keys［コマ数,人数,20］、folds［人数,17,64］を保存する。列名は JSON の profiles と keys。folds は裾から首までの段と、前中心からの周回順。travel は前進距離。yaw、tilt、bow は頭の水平回転、傾き、前屈。side、breath は横と上下の変位。hand、open、blink、lip は動作量。eyes は視線の補正角。footL、footR の XYZ は人物基準の接地点と持ち上げ量。arms と sway は腕振りと重心移動、engaged は動作区間の印。
- 人物原点は `(x,y,0) + travel * (sin(bearing),cos(bearing),0)`。局所 X は `(cos(bearing),-sin(bearing),0)`。抱かれる子の足の列は使わず、carrier と子の姿勢で位置を決める。
- **legs.npz** は joints.py を実行したときだけ作る。actors が元の人物 ID、hip_knee_ankle は［コマ,人,左右,股・膝・足首,XYZ］の世界座標。接地点から足首まで67 mm。抱かれた子を除く。描画は衣の外面と靴だけを使い、受け渡し用の膝は二節の逆運動学で補う。

```python
from pathlib import Path
from crowd import Cast
from PIL import Image

c = Cast.restore(Path("out/listen"))
Image.fromarray(c.frame(43, "front", 1536, 2)).save("still.png")
```

## 検査と再生成

```sh
.venv/bin/python check.py
.venv/bin/python build.py
```

check.py は全4群を検査して work/checked に表と測定値を出す。build.py は検査から始め、静止画15枚、4秒の動画4本、表3点を作って preview/crowd.zip にまとめる。描画秒数は環境ごとに変わる。

[検査の読み方と弱点](CHECKS.md) ・ [直し方](直し方.md) ・ [生成元と使用条件](FILES.md) ・ [速度](seconds.json) ・ [全員の比較表](nearest.csv)
