# 衣装と動作の引き継ぎ

## ここから再現する

1. この枝のファイルを空の作業場所に展開する。体の元データは含めない。[固定した書き出し手順](https://github.com/proofgauge/morphstage/tree/b33712c8facedd6fec6c865a086f899a95612d4a#readme)で Google GNM Body 4.0 を用意する。手元に同じ書き出しがあれば再利用できる。actors.py が元データの識別値と点数を照合する。
2. Python、NumPy、Blender 4.5.9、FFmpeg と ffprobe を使う。GPU は使わない。下の GNM_DIR は body.json と body.bin がある場所に置き換える。Blender を直接指定するときは `--blender` に実行ファイルを渡す。出力先は毎回空の場所を選ぶ。
3. まず祈りを作り直す。次に16動作へ進む。下の2行は別々に実行できる。動画が不要なら `--film` を外す。表から作る10着は朝の光が上段、ランプの光が下段。
   
```text
python examples.py prayer single --gnm GNM_DIR --views --film --chart
python examples.py all run --gnm GNM_DIR --views --film
```

4. `run` に各動作の身体、衣装、検査表、3方向の静止画、連番画像、無音動画ができる。下の2行で異常の検出と圧縮後の動画を試せる。身体データと作業中の連番は共有しない。

```text
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P test_stop.py -- run GNM_DIR
python inspect_film.py run/prayer.mp4=90 run/mantle-walk.mp4=28
```

## 直す場所

- 身体の動きは actions.py と cast.py にある。右腕は人物本人の右。マント着用時は `--support` で右腕を外に出し、曲げた左腕で折り返しを受ける。頭布の見本は `--female` を使う。対応する引数と見るべきコマは [examples.csv](examples.csv) にある。
- 長い服と帯は wear.py の pressure で同時に解く。帯の張力、服の余り、体からの押し返しを22回更新し、上がった太ももの圧を二つの層に伝える。結び目からの二本の端は帯の配列に含めた。袖は露出した側を腕の面までの距離に応じて落とす。
- [wardrobe.csv](wardrobe.csv) の width と drop は布の幅と腰からの丈、hem は裾の高低差を決める振幅。単位は m。weight はひだの深さに効く相対的な重さ。belt と sleeve は倍率、pull は締め付け、scale は体の基準寸法に対する比率。`*_rgb` は6桁の色。outer は 0 が長い服のみ、1 がマント、2 が頭布。outer_width と outer_drop は外布の寸法。
- outer.py は肩、上腕、ひざと台から支持面を作り、折り返しとひだを配置する。長方形に戻した寸法の推定値は、変形後の各行と各列を辺に沿って測った長さの平均。局所的な伸縮にはばらつきがある。衣装全体には姿勢ごとの拘束を使っており、織り糸の動力学までは解いていない。
- cinema.py で照明、羊毛の凹凸、布端の見かけの厚み 2.4 mm を設定する。検査は描画用の厚みと細分化を加える前の出力メッシュに対して行う。台の上面は床と同じ座標系で高さを指定する。台の範囲は X が −0.245～0.245 m、Z が −0.69～−0.30 m。位置や大きさを変えるときは wardrobe.py の slab と描画側を合わせる。

## 体格と衣装を変える

[cast.csv](cast.csv) は公開用に独立して作成した GNM の10体。身長は m、yaw、bow、stoop、forward は rad。頭の幅、奥行き、高さは倍率で指定する。1～6 が男性、7～10 が女性で、それぞれ衣装表の14～23を使う。24は1番の挙手用、25～29は1～5番の2着目。次の例で、人物ごとの静止画、動作、後ろ姿、朝と室内の2着ずつを再現できる。

```text
python cast.py 1 clasp hands.npz --gnm GNM_DIR
python examples.py breeze wind --gnm GNM_DIR --film
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P compare.py -- --report people-test.csv --gnm GNM_DIR
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P compare.py -- --view rear.png --samples 14 --gnm GNM_DIR
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P fits.py -- hands-test.csv --gnm GNM_DIR
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P looks.py -- hands.npz wardrobe.csv pairs.png --men --samples 10 --gnm GNM_DIR
```

- [体格別](cast-results.csv)と[5体各2着](clasp-10.csv)を比較する。後者は各49コマ。背中のすき間は帯の背面9列、13段から服の面への最短距離。手は左右の面の交差を別に調べ、24番で片手の点から反対の手の面までの最短距離を記録する。手先や指を見せる作品では個別の芝居を加える。
- wrist はひじから手首までの割合。0で元の短い袖、1で手首丈。cuff は前腕側のゆとりの倍率。belt_width は公称幅を m で指定する。0なら基準幅、上から belt 倍する。knot は1が並べて垂らす形、2が交差、3が片側を短く返す形。0は初期形状を再現するための設定。輪の輪郭は胴の断面から求める。端は帯に沿わせた造形で、結びの摩擦や締め直しの力は未計算。
- 頭布は outer_width と outer_drop を m で指定する。offset は横のずれを m で指定する。pin の符号が掛ける側、絶対値が掛け方の強さ。0で歩行などに使う広い形、左右に掛ける場合は ±0.2～0.9 程度から試す。wind は裾へ届く弱い波の強さ。0で無風。1で見本と同じ。空気の流体計算は行わない。頭と肩の姿勢、腕の外側と布の縁から、ひだと裾の落ちる位置を求める。
- 着せ始めは `wardrobe.py` に `--lead .9` を足す。22枚の準備区間で上腕と前腕を親子の回転で動かし、手先は前腕に追従する。本番の先頭まで検査して準備区間を除く。元の姿勢がすでに座位なら胴と脚は座位のまま。前のコマの力を持ち越す方式ではない。準備区間そのものを見るには [lead.mp4](lead.mp4) を開く。
- 前の道具と同じコマンド形式が必要な場合は下の2本を使う。robe.py は最初に0.9秒間を検査し、cloth、belt、tails に分かれた配列を出す。waist は締め付けの目安、opening は袖寸法の調整に使う。点の数は旧版と異なる。wool.py はこの形式と wardrobe.py の形式を読み、vertices、faces、uv を出す。必要なら `--head` に同じ姿勢の頭の点と面を持つ別の NPZ を指定する。既存の下の服に交差があっても停止する。失敗時は元データの床、帯と服、腕の通り道の順に確認する。

```text
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P robe.py -- body.npz tunic.npz --scale 1 --wrist 1 --belt-width .038 --knot 2 --gnm GNM_DIR
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P wool.py -- body.npz tunic.npz cover.npz --style veil --offset .02 --pin -.5 --drop 1.08 --scale 1 --gnm GNM_DIR
```

## 見た目と数値を別々に確かめる

[動作別の結果](motion-results.csv)と[コマごとの結果](checks.csv)を開く。コマは0番始まりで、秒はコマ番号を24で割る。空欄はその衣装に存在しない層または台を表す。CPU秒数は動画の描画などと同時に処理したときの実測値で、機種や負荷によって変わる。

各コマで身体と各衣装の面、衣装同士、各衣装自身、台との交差を数える。床より低い点があれば失敗とする。前後への移動距離の和から2コマ間の直線距離を引いた値の半分が30 mm、または前後の中点からの距離が65 mmを超えたら停止する。値は体格倍率に合わせる。ループでは先頭と末尾も連続として検査する。外布の平均寸法差は縦横とも絶対値5％未満。マントの幅は同じ姿勢の身体・長い服・帯を合わせた正面幅の1.35倍未満。

## 続ける場合の優先箇所

- [4人の比較](four.png)でうなじから左右の肩に移る所と腕まわりの余りを点検する。選んだ造形は78回目。79・80回目の肩を強く寄せる案は折り返しが重なるため採用しなかった。次は背中の縦ひだを保ち、ひじの外のふくらみと端の折り返しを検討する。寸法の平均が合っても局所の伸びは残り得る。
- [clasp.mp4](clasp.mp4) の17～24番でひじ内側の折り返しと帯の上端を見る。手首丈の検証範囲は上記の手組みと挙手の準備。6動作と全寸法の総当たりを済ませたわけではない。

- 祈りの33～56番は、手首を寄せすぎると脇の布が自分自身を通る。42番の手のひらのくぼみと背中の帯を3方向で拡大する。袖の開きは挙手の27番でも確認する。
- 台に座るときは21番、33番、46番を見比べる。ひざ下の角張りと背面の布の折れが次の改善候補。マントを着たときは左手を下げすぎると太ももの布に当たる。
- 小物は手の位置に合わせて描いた。容器と指の接触、足裏の滑り、身体自身の全面的な交差判定は衣装の合格判定の対象外。泣く演技は首と肩の動きで示す。涙や表情の造形は含めていない。
- 次の動作では必ず新規の身体データで再検査する。フレーム間の連続衝突やあらゆる体型での無交差を保証するものではない。作業は [研究用の枝](https://github.com/proofgauge/morphstage/tree/research/robe-motion-v3/research/robe_motion_v3) から始め、過去の納品枝を変えない。
