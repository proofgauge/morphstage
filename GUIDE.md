# Head v2 の使い方

## 用意するもの

作成には Python 3 と NumPy を使います。確認用の絵だけ Blender 4.5.9 の Cycles を使います。各人物は架空の役です。地域名は配役用の設定です。年代や地域を代表する顔という意味はありません。

手元に morphstage の GNM Body 4.0 がある場合は body.json、body.bin、parts.bin、LICENSE.GNM.txt のあるフォルダーを --gnm で指定します。新たに作るときは [Google GNM](https://github.com/google/GNM) の公式 Body 4.0 と LICENSE を用意し、[morphstage の出力道具と同じ場所の補助ファイル](https://github.com/proofgauge/morphstage/tree/b33712c8facedd6fec6c865a086f899a95612d4a/tools) を使います。[元の手順](https://github.com/proofgauge/morphstage/blob/b33712c8facedd6fec6c865a086f899a95612d4a/README.md) に従い、GNM が読み込める場所で実行します。

```
python tools/export_gnm.py --weights /path/to/gnm_body.npz --license-file /path/to/GNM/LICENSE
```

この枝の作業フォルダーで次を実行します。以下の /path/to/assets/gnm は上で用意した場所に置き換えます。

```
python pack.py Heads --gnm /path/to/assets/gnm --tests poses
python head.py one/head.npz --gnm /path/to/assets/gnm --actor A --age 35 --build -0.12 --bone 0.76 --skin B77955 --hair curl --beard regular --target -0.279 1.595 1.259 --maps 1536
blender -b -t 12 -P portrait.py -- one/head.npz one/portrait.png --maps one --light morning,lamp --samples 12
```

pack.py の --cast AD なら2人だけを作ります。--tests は省けます。head.py の --maps は最初の1回と、肌や年齢、毛の種類、配役を変えたときに使います。画像は出力先と同じフォルダーに作ります。表情や視線だけを動かすときは同じ画像を使えます。--far で遠景の形を選びます。

## 役と芝居

cast.csv の1行が1人です。A、B、C、D、E、F は男性、G、H は女性です。skin、iris、dark は6桁の sRGB です。age は20〜85、build は −1〜1、bone は0〜1で、骨と皮下組織の見え方を調整します。wide、bridge、chin、lip、spacing は1前後の倍率です。tilt は眉の傾き、wing、mouth は小鼻と口の広がりを mm 単位で、height は顔の縦の比率を変えます。wave は巻きの強さです。seed を固定すると同じ人の毛と色むらが再現できます。

|指定|値と動き|
|---|---|
|--hair|curl 短い巻き毛、straight 短い直毛、shoulder 肩丈、thin 薄い白髪、bald 毛なし|
|--beard|none、short、regular、long、salt 白まじり|
|--mood|quiet 静か、sad 悲しい、surprise 驚き、fear 怖い、joy 喜ぶ、prayer 祈り、speech 話す|
|--amount、--blink、--squint、--talk|0〜1。表情の強さ、まばたき、目を細める量、発話時の開き。祈りは強さに応じて目を閉じる|
|--target X Y Z|両眼が追う世界座標の点を m で指定。下を見る例は 0 1.043 1.31。視野外の点は例外にするため先に頭を回す|
|--yaw、--pitch、--roll|度。正の yaw は +X、正の pitch は下。祈りの見本は --pitch 13 を併用|

## 顔を作り分ける列

表の1行を複製して id と seed を変え、--table で渡せます。元の8人の値付近から動かすのが目安です。外見が変わる列を変更したら、近景、遠景と肌の画像をまとめて作り直します。v1 の配役表には以下の列がありません。

|場所|指定方法|
|---|---|
|額と耳|hairline は目の高さを基準にした額中央の生え際の高さ、temple は額の両わきの上がり、slant は額の前後、vault は頭頂、occiput は後頭部。単位は mm。roundness は曲線の強さ。ear は耳の倍率。|
|ひげ|cheekline は頬の境界の上下量を mm で、link は口ひげからあごへのつながりの強さを0〜1で指定。seed で薄い場所と左右差を変える。wave は髪とひげの共通の巻きの強さ。|
|鼻|radix は鼻の付け根、hump は鼻すじの出入り、break_y はその高さ、drop は鼻先を下げる量、tip_z は前方への量。どれも mm。例えば C は鼻すじの上寄り、D はやや下寄りに山を作る。|
|頬とあご|malar は頬骨の横方向、gonion は下あごの角、jut はあご先の前後を mm で調整。chin_pad はあご先の肉付き、skew は小さな左右差。首の太さは neck の倍率。|
|目と眉|orbit は目の奥まり、rest_lid は静かな時に上まぶたを下げる量。いずれも mm。brow は眉の太さの倍率。左右の眼球は同じ世界座標の一点を見る。|

単位が mm の数は、元の形に加える変形の重みや基準位置です。他の変形も重なるため、完成した頭の寸法は出力した点から測ります。単独の頭を画面越しに正面の観客へ向ける場合は、--target にカメラの位置を渡してください。

## 体に合わせる

```
python head.py one/shot.npz --actor A --body motion.npz --frame 10 --gnm /path/to/assets/gnm --mood speech --talk 0.72
```

motion.npz は body に GNM Body 4.0 の点を元の順番で保存します。形は [T,37105,3] か [37105,3]、単位は m、上は +Y、顔の正面は +Z です。--frame は0始まりです。頭蓋の点から向き、位置、倍率を合わせ、首の境界を元の体に戻します。体を渡して --target を省くと、視線はその頭の前方を向きます。長い連続動作は Python の Base を一度だけ作り、各コマで head.make(base, actor, body=frame, target=point) を呼びます。motion.py に連続動作の例があります。

同じ体の皮膚メッシュを残し、source_index に対応する頂点を skin へ置き換えます。元の idx_skin のうち replace_skin_faces に並ぶ面に頭用のマテリアルと skin_corner_uv を割り当てます。元の目、角膜、歯、舌は描画から外し、新しい部品を追加します。首の136点は source_index[neck_index] です。下記のように接合面の順番も照合できます。

```python
import numpy as np
from anatomy import Base
base = Base(gnm_folder)
with np.load(path, allow_pickle=False) as h:
    vertices = frame.copy()
    vertices[h['source_index']] = h['skin']
    face_ids = h['replace_skin_faces']
    assert np.array_equal(base.skin[face_ids], h['source_index'][h['skin_faces']])
    loop_uv = h['skin_corner_uv'].copy()
```

同じ人物で連続したコマを計算するとき、毛の束の曲がりは無表情の頭で決めます。各コマで動いた三角形の同じ位置に根元を戻します。頭を別の道具で回すときも、首の下まで頭と一緒に回すと肩に肌の点が現れます。体の境界を固定し、首で回転を弱めます。distance.py の neck_update は静止した胴体に合わせた試写例です。

## 別の描画道具へ渡すデータ

- near.npz は近景、far.npz は遠景です。1コマずつ保存します。座標は世界座標で回転済みです。origin、rotation、scale を重ねて適用しません。Blender の軸に変換する場合は (x, -z, y) です。
- skin、eye、water、teeth、tongue、hair に各部の点があります。各部の末尾に _faces を付けると0始まりの三角形または四角形、_uv で点の UV、_rgb で線形 RGB です。皮膚には面の角ごとの skin_corner_uv を優先します。遠景は歯と舌を省きます。眼球は虹彩、瞳孔、白目と角膜のふくらみをまとめた表面です。water は下まぶたの細い水の縁です。
- skin_color.png は sRGB、skin_roughness.png と skin_height.png は線形の8ビットです。高さは中間値0.5、差1で0.43mm、見本の強さ0.72です。materials.json は色、拡散、光沢、毛の幅と材料値の説明です。画像を読めないときは skin_rgb、skin_rough も使えます。
- 毛は二通りあります。線を使う場合は strands[本,点,3]、strand_radii[本,点]、fibre_color[本,3] を使います。束の見え方に合わせて子の毛を足せます。帯状の形を使う場合は hair、hair_faces、hair_uv、hair_rgb を両面で描きます。radii はその半幅です。両方同時に描くと濃くなります。遠景では同系統の近くの毛の色を線形空間で混ぜ、代表する毛束の太さを変えています。近景の毛の色をそのまま間引くと白髪が明滅しやすくなります。
- kind の0〜5は髪、あごひげ、口ひげ、眉、上まつ毛、下まつ毛です。root_faces は skin_faces に対する番号、root_bary はその三角形の3点の重みです。髪の形は頭や毛根に追従します。肩や服との接触と、風や慣性による追加の揺れは含みません。
- 付属の portrait.py は標準位置の見本専用です。台、背景、肩の布は確認用の小道具です。別の場所に立つ人を描くときは使う側のカメラと光を合わせてください。
