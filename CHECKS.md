# Head v1 検査記録

## 測ったもの

|検査|方法と結果|限界|
|---|---|---|
|[形と視線](geometry.csv)|8人。三角形に換算し、近景252030〜489030、遠景39206〜48006。遠景の毛は近景と同じ根元から取り、11点のうち6点を残した。|肩の見本台は頭の面数に含めない。|
|首|1人136点。元の体と、倍率1.057、3軸回転、平行移動を加えた体の両方で最大差0 mm。|別の体型で首の色や法線が合うかは使う側の描画で確認する。|
|目|虹彩の中心から復元した視線と指定点との角度差は最大0.000188度。正面0.2 mm間隔で目の近くの奥行きを比べ、完全に閉じた16眼に露出点なし。|視線が初見で伝わるかは人による判定が必要。斜めからの全ピクセルの保証はない。|
|[表情](performances.csv)|8人×7表情、各人5つの振り向き位置の計96件。顔上部、口元、毛根の変化と毛の番号、色、面の順番を記録。|上部の数値は静止顔からの最大移動量。振り向き時は回転も含む。|
|[動作](motion.csv)|Aの3秒間、24 fps。全72コマで同じ根元と重み。取り付け誤差は最大0.000241 mm未満。最初と最後の毛の点列は一致。|毛の位置は形の検査。照明ノイズや細い線のちらつきの検査にはレンダーも必要。|
|[光と向き](viewing.csv)|各人を朝、昼の陰、灯ひとつ、逆光で確認。正面、37度、90度、138度、頭を24度下げた絵。全160枚。|制作者側の試写。第三者の採点は未実施。|
|[処理時間](final-timing.csv)|Blender 4.5.9、Cycles CPU、12スレッド、1280×720、4サンプル。毛と肌を加えた差の中央値は8人で近景0.400秒、遠景0.104秒。最大はそれぞれ0.653秒と0.276秒。|画像生成、起動、読み込み、保存は別。照明やサンプル数、他の処理による変動がある。|

時間は同じポーズ、カメラ、灯りで、皮膚を単色にして毛を除いた場合と、肌の画像3枚、表面下散乱、全ての毛の帯を使う場合を各3回交互に描いた。起動直後の1枚は除外した。各条件で、メッシュ作成から描画完了までを測った中央値同士の差が delta_s。合計は近景3.05〜3.92秒、遠景2.69〜3.54秒。小さな負の差は測定のばらつきとして残した。

## 試作で発見し、手を入れた箇所

- 眼球を覆いきれず、閉じた目から黒い点が見えた。角膜のふくらみを含む距離までまぶたを回した。
- 下あごを動かすと上唇中央まで下がった。上下の唇の面をたどって動く範囲を分けた。
- 髪が逆立った。つむじの流れに沿う束を作り、肩丈の髪には頭蓋から肩まで別の経路を与えた。
- 後ろ首に黒斑が出た。口の奥の色を首まで塗っていたので、奥行きを制限した。inspect_heads.py で口腔と後ろ首の両方を調べる。
- 遠景で上を向いたように見えた。カメラを引き、同じ毛束を間引いて輪郭を合わせた。
- 新しいフォルダーでコードと指定の外部 GNM から A を再生成し、近景・遠景の全配列、3画像、材質情報が一致した。Blender でも開いて描画した。

## 再検査

GNM が assets/gnm 以外にある場合、Python の各命令に --gnm と場所を追加する。

```
python pack.py Heads --tests poses
python inspect_heads.py Heads --out geometry-new.csv
python performances.py Heads --out acting-new.csv
python motion.py poses
blender -b -t 12 -P proof.py -- Heads poses tiles line --cast ABCDEFGH --samples 12
blender -b -t 12 -P proof.py -- Heads poses tiles turntable --cast EDGHAFCB --samples 5
blender -b -t 12 -P proof.py -- Heads poses tiles mood --samples 10
blender -b -t 12 -P proof.py -- Heads poses tiles eye --samples 9
blender -b -t 12 -P proof.py -- Heads poses tiles scale --samples 8
blender -b -t 12 -P proof.py -- Heads poses tiles movie --samples 8
ffmpeg -framerate 24 -i tiles/frame%03d.png -c:v libx264 -crf 14 -pix_fmt yuv420p -an turn.mp4
blender -b -t 12 -P timing.py -- Heads measured.csv --cast ABCDEFGH --reps 3 --samples 4
```

## 残る制約

夜や正面に光の回らない逆光では、暗い毛の束と瞳の境界が読みづらい。特に肩丈の毛先は、首を大きく回した時に服との接触を別途確認する。ひげの端の左右差と目を細めたときの下まぶたはさらに調整の余地がある。音声から発話形を求める機能は含まない。
