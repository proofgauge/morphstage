# 話し手と聞き手の動き

音声の強い語を選び、二人の肩、肘、手首、指、顔、目、腰と足の位置を24コマ毎秒で作ります。声を出さない時間も、話者交代に先立つ吸気、視線を落とす間、相手を向く動きが続きます。

## まず映像を見る

[試聴・試写用 ZIP](preview/speaking.zip) を展開して、先に index.html を開きます。H.264 と AAC の再生に対応したブラウザを使います。

- 無音の試写では、6本を無作為な順に見て左の人の話し方を選びます。正解が4本以上かを最後に確認できます。
- 声との比較では、同じ声を使う二つの映像を同時に再生します。各問で声に合わせた側を無作為に左右へ振り分けます。無作為な時刻の比較動画はページ内に収めました。6問中5問以上で7割を超えます。「差を感じない」も分母に含みます。回答は保存も送信もしません。

**初めて見る人による正答率と選択率は未測定です。** 下の検査結果は動作データと動画に対するものです。

|10秒の映像|種類|見どころ|
|---|---|---|
|01|tell 語る|立った年長者が本を左手に載せ、右手で道筋をなぞる|
|02|ask 問う|椅子で首を傾け、両手を広げて待つ|
|03|teach 言いきかせる|片手の杯を示し、人さし指で順序を伝える|
|04|pray 祈る|床に座り、目を閉じ、両手を寄せてから上げる|
|05|scold しかる|前に体重をかけ、制止と指さしを使い分ける|
|06|comfort なぐさめる|胸の前の手を相手の方へ静かに開く|

stills の各名称は第1の身ぶり、wide は第2の身ぶりの全景です。点データは [points](points)、読み込める音声と語の表は [examples](examples) にあります。文は合成音声用に作った短い英語の練習文です。

## 手元で使う

Linux、Python 3.12、NumPy、Pillow、OpenMP が使える g++ を用意し、このフォルダで実行します。通信や認証は使いません。ライブラリを手元の wheel から入れる場合は `python -m pip install --no-index --find-links /path/to/wheels -r requirements.txt` を先に実行します。

```sh
sh compile.sh
python acting.py examples/ask.wav examples/ask.json work/out.npz
python -m unittest -v
```

音声は8 kHz以上の16ビット PCM WAV、1～2チャンネルです。語の start と end は先頭からの秒で、重なりのない順に並べます。who は左が0、右が1です。省略すると0になります。声が小さくても強調したい語には `"stress": 0.7` のように加点できます。値0が通常、−0.5で半分です。音声に合わせて語の範囲を指定してください。

```json
{
  "intent": "ask",
  "actors": [
    {"body":"woman","posture":"chair","carry":"none"},
    {"body":"man","posture":"chair","carry":"none"}
  ],
  "words":[
    {"word":"Which","start":0.5,"end":0.9,"who":0},
    {"word":"way","start":0.9,"end":1.45,"who":0,"stress":0.7},
    {"word":"now","start":1.45,"end":1.84,"who":0},
    {"word":"Left","start":2.8,"end":3.2,"who":1}
  ]
}
```

body は elder、man、woman、young、posture は stand、chair、floor、carry は none、book、cup。intent は上表の英語です。1回に1種類を設定します。短い返事には手の合図を足さない場合があります。語の前に0.28秒、後ろに1.14秒の余裕が必要です。

```python
from acting import make, Pair
from PIL import Image
import numpy as np
a = make('ask')
Image.fromarray(a.frame(52, 960, 2)).save('work/view.png')
custom = Pair('examples/tell.wav','examples/tell.json')
with np.load('points/tell.npz',allow_pickle=False) as d:
    print(d['points'][:,0,d['labels'].tolist().index('wristR')])
```

points の順は時刻、人物、点、XYZ。1本は (240, 2, 68, 3) で単位は m、Z が上、正面の基準は +Y、L と R は本人の左右です。seconds はコマの秒、labels は各点の名前、指の0から3は付け根から先端です。normal は掌から法線方向に45 mm離れた点です。object は支持点で、何も持たない手では palm と同位置です。marks、turns、words は JSON 文字列です。state、cast、modes は同梱の描画器用です。

## 再生成と検査

```sh
python audit.py
python cards.py
python film.py
python pack.py
```

動画を作るときは libx264 と AAC を扱える ffmpeg、ffprobe が必要です。見本の声を最初から作り直す場合だけ、先に eSpeak 1.48.15 の libespeak.so.1 と en-us 音声データを用意し `python voices.py` を実行します。標準外の場所では ESPEAK_ROOT に espeak-data を含むディレクトリを指定します。生成は同名の成果物を更新します。

|検査|結果|
|---|---|
|[12の合図](results/timing.csv)|肩と体幹の動きを除いた最初の腕の変化は強調語の0.173～0.244秒前。6本とも10秒で2回|
|[体格、姿勢、持ち物を総当たり](results/grid.csv)|216条件、51,840コマ。立ち膝5.59～9.83度。指の逆曲げ0度、手首の横曲げ0.001度未満。全方向の手首角度も23.01度以下。足のすべり0 mm、1コマの飛び0件|
|[各1分の拡張](results/minute.csv)|各音声を6回続け、語から再計算。全ての連続30秒内で身ぶりの重複0。静かな3種類はどの10秒でも1～3回|
|[札6枚](results/cards.csv)|1.70 mの体で12の支持位置を再計算。足と床の差0 mm、12画角で壁や柱による遮り0。相手の返事は8.43秒、胸が最も上がるのは8.33秒|
|[通常](results/measure.csv) と [無作為な時刻](results/control-times.csv)|同じ音声、顔、体幹、カメラ、手の形と所要時間を使用。腕の開始時刻のみ変更。[比較側の関節検査](results/control.csv)、[動画の復号検査](results/decoded.csv) も収録|

1コマの飛びは点の移動が100 mm超、2階差が33 mm超、または連続した8 mm超の移動が急に反転する場合です。指は掌に沿う方向と法線方向の二つから符号付き角度を求めます。身ぶりの重複は名前と、両腕の山での姿勢の近さの両方を調べます。

## まだ弱い所

1. 初見の人による判定が残っています。語る動きと教える動きは手を低くした瞬間に似て見えます。
2. 声の強さは音量と長さを中心に推定します。抑揚だけで意味の変わる箇所は stress の指定が必要です。口は音量による開閉です。
3. 左手の支持は簡易的です。指と小物、衣と膝の接触や全身の衝突を厳密には解いていません。近くで見ると肩の継ぎ目や布の硬さが残ります。

[直し方](直し方.md) ・ [出典と外部ツールの条件](SOURCES.md) ・ [許諾](LICENSE)
