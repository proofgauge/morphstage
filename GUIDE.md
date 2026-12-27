# Head v8 の使い方

## v7 からの変更

- 表の並び、GNM の接続、耳の下からあごまでの面、頬骨と下顎角の保ち方は v7 を引き継ぎます。女性の額、眉の下、鼻、頬の上、口とあごを relief.soften で調整します。表情を加える前に、頭を基準とする mm 単位で動かします。鼻先は鼻下に対する前後差を基準にします。口の上下の点の間隔に合わせて厚みを変え、唇の突出が比較範囲を外れないようにします。元の顔の奥行きと眼窩の高さの違いも残しています。
- 数値は同じ seed で固定されます。眉は毛根の高さをアーチから測って下の約4分の1を間引き、毛の太さは約0.86倍。虹彩の半径と照準を保ち、目の真ん中を通る縦断面で上下のまぶたの初期位置を求めます。目線が動いても基準を取り直しません。閉眼時は休んでいる時の補正を外します。
- 生えぎわの地色、束の長さと太さ、うぶ毛を同じ境界に沿って調整しました。白髪は光沢を弱め、濃い毛を残します。近景と遠景は同じ毛の流れから選びます。長いひげは根元から前へ引かず、肌から出てから下で束に分けます。体や布が動くカットは下の衣装合わせを使ってください。
- 色のむらは血色、黄み、日焼けで作り、毛穴の変化は主に粗さと高さに置きます。若い肌ではしみの追加を止めます。額のしわは細かくした面の変位にまとめました。眉を上げると溝の深さが変わるので、肌画像を再作成する必要はありません。
- `python changes.py OldHeads OldCrowd Heads Crowd` で女性14人の変更幅と平均距離を表示します。眉弓は変形に与えた値、眉の本数、鼻と口元は出力した形で比較します。中心付近の虹彩は `python lid_check.py Heads Crowd lids.csv` で測れます。前者は --gnm DIR も使えます。

## v7 から引き継ぐ仕組み


- 表情の前に planes.fair で頬骨から咬筋、下顎角へつながる部分を整えます。隣り合う面の辺の長さで重みを付け、耳、目、口を避けます。女性は下顎枝の表と横で、面を丸める位置をずらします。表情を変えても毛根は同じ取り付け面を追います。
- cast.csv の frame_hold は承認済みの主役12人で1です。左右それぞれ頬骨と下顎角の位置に周囲を広く合わせ直します。省略か0では配役を増やすときの広い変化幅を使います。胸元の縫い目と首の設定は維持します。
- spacing、wide、tilt と体格の組み合わせで眼窩の位置と目の長さを別々に決めます。目頭と目尻の動きに眼球の白い外側も合わせます。虹彩と瞳孔の大きさは維持します。rest_lid と年齢は開き具合に影響し、閉眼ではこの持ち上げを外します。
- water に左右の目頭の小さい面を加えました。頂点数を固定せず、同じファイルの water_faces、water_rgb、water_uv を組み合わせてください。目頭と下まぶたの色の差を出すため、全体を単色に置き換えないでください。

## 36人の立体計測

```
python pack.py Heads --res 1024
python people.py people.csv --out Crowd --level near
python landmarks.py Heads Crowd new.csv --strict
python aperture.py Heads Crowd visible.csv
blender -b --factory-startup -t 8 --python-exit-code 1 -P guides.py -- Heads new.points.csv marks --actor G
```

GNM の場所が標準と異なる場合は、最初の3行に --gnm DIR を添えます。比較元には delivery-head-v7 の生成物を使います。前後で同じ点番号、同じ単位、同じ右左を使います。前の配役の測定を作り直すときは最初の2行だけを v7 の道具と表で実行し、別フォルダーへ保存してから v8 で測ります。たとえば `python landmarks.py OldHeads OldCrowd old.csv`、続いて `python comparison.py old.csv new.csv joined.csv` で旧版と照合できます。個人別の出力は手元で管理します。

scaffold.py は表情を付ける前に中立の基準形を一度評価し、頬骨、左右の下顎枝・下顎体、眼の両端、上顎、歯列、あご先の支持位置を解きます。そこから頭の内部と表面に連続した変位を与え、GNM の体格・年齢・筋肉、咬筋、皮下組織、まぶたと口腔、肌、毛根を順に合わせます。実際の頭蓋骨をスキャンしたデータは含みません。輪郭線の図は計測点を結んだ補助線です。

追加表に face_depth（顔面の奥行き）、rim_height（眼窩縁の上下）、temple_set（こめかみの横位置）、ear_height（耳の上下）を mm で加えました。省略時は0です。主役12人は v6 の配役に frame_hold を加えました。単色にすると近かった5人（F、H、J、L、N）は、眼窩縁、額、頭頂、鼻、口元、あご、奥行きの組み合わせも調整しています。背面の頭蓋や首の縫い目を動かさず、近い役が残る時に形を分けるための値です。手で変更した行には再計測を勧めます。

## 形と色を切り分ける

```
python spread.py old.csv new.csv report.csv
python surface.py Heads Crowd OldHeads OldCrowd
python review.py Heads Crowd study --prior OldHeads --prior-bare oldStudy/bare
blender -b --factory-startup -t 8 --python-exit-code 1 -P plates.py -- study/womenBare.job study/womenBare
```

surface.py と review.py は --gnm DIR に対応します。spread.py は基準表と同じ単位で標本標準偏差を求めます。分母を人数にした時の比率も出します。16項目ずつの両方の比率と個別の上限を検査します。surface.py は主役12人で耳を除いた頬の断面を調べ、全員の左右の眼球中心で開口高を別に調べます。判定の範囲は [検査記録](CHECKS.md) にあります。

review.py は肌画像を作り、同じ作業フォルダーから使う撮影表を書きます。womenHair、womenBare、menHair、menBare は正面から横まで15度刻みです。color36 と equal36 は36人を色付きと単色で見ます。--prior を指定すると、pair、clay、guard にも v7、v8 の順で同じ角度と光を割り当てます。確認用の目と歯は各版で `python poses6.py poses` を実行して作れます。

plates.py の行は、保存名、形のファイル、肌のフォルダー、角度、照明、写す範囲、幅、高さ、サンプル数、注視点、毛の表示の順です。肌の欄が clay なら肌を単色にします。注視点は0または頭を基準とした x:y:z の m 表記です。毛は0で通常、1で全て無し、2で眉とまつ毛、3でまつ毛のみです。髪なし用の肌では hair と beard を bald と none にして毛の下の色も除きます。骨格は元のままです。

## 用意するもの

作成には Python 3 と NumPy を使います。着衣時の接触判定と確認用の絵には Blender 4.5.9 の Cycles を使います。各人物は架空の役です。地域名は配役用の設定です。年代や地域を代表する顔という意味はありません。

手元に morphstage の GNM Body 4.0 がある場合は body.json、body.bin、parts.bin、LICENSE.GNM.txt のあるフォルダーを --gnm で指定します。新たに作るときは [Google GNM](https://github.com/google/GNM) の公式 Body 4.0 と LICENSE を用意し、[morphstage の出力道具と同じ場所の補助ファイル](https://github.com/proofgauge/morphstage/tree/b33712c8facedd6fec6c865a086f899a95612d4a/tools) を使います。[元の手順](https://github.com/proofgauge/morphstage/blob/b33712c8facedd6fec6c865a086f899a95612d4a/README.md) に従い、GNM が読み込める場所で実行します。

```
python tools/export_gnm.py --weights /path/to/gnm_body.npz --license-file /path/to/GNM/LICENSE
```

この枝の作業フォルダーで次を実行します。以下の /path/to/assets/gnm は上で用意した場所に置き換えます。

```
python pack.py Heads --gnm /path/to/assets/gnm --tests poses
python head.py one/head.npz --gnm /path/to/assets/gnm --actor A --age 35 --build -0.12 --bone 0.76 --skin B18769 --hair curl --beard regular --target -0.279 1.595 1.259 --maps 1536
blender -b -t 12 -P portrait.py -- one/head.npz one/portrait.png --maps one --light morning,lamp --samples 12
```

pack.py の --cast AD なら2人だけを作ります。--tests は省けます。head.py の --maps は最初の1回と、肌や年齢、毛の種類、配役を変えたときに使います。画像は出力先と同じフォルダーに作ります。表情や視線だけを動かすときは同じ画像を使えます。--far で遠景の形を選びます。

## 役と芝居

cast.csv の1行が1人です。A、B、C、D、E、F は男性、G、L、J、N、H、K は順に20、20、35、35、50、70歳の女性です。skin、iris、dark は6桁の sRGB です。age は20〜85、build は −1〜1、bone は0〜1で、骨と皮下組織の見え方を調整します。wide、bridge、chin、lip、spacing は1前後の倍率です。tilt は眉の傾き、wing、mouth は小鼻と口の広がりを mm 単位で、height は顔の縦の比率を変えます。wave は巻きの強さです。seed を固定すると同じ人の毛と色むらが再現できます。

|指定|値と動き|
|---|---|
|--hair|curl 短い巻き毛、straight 短い直毛、shoulder 肩丈、thin 薄い白髪、bald 毛なし、coil 中央分けの低いまとめ髪、wreath 巻いた三つ編み、under 頭布用|
|--beard|none、short、regular、long、salt 白まじり|
|--mood|quiet 静か、sad 悲しい、surprise 驚き、fear 怖い、joy 喜ぶ、prayer 祈り、speech 話す|
|--amount、--blink、--squint、--talk|0〜1。表情の強さ、まばたき、目を細める量、発話時の開き。祈りは強さに応じて目を閉じる|
|--target X Y Z|両眼が追う世界座標の点を m で指定。下を見る例は 0 1.043 1.31。視野外の点は例外にするため先に頭を回す|
|--yaw、--pitch、--roll|度。正の yaw は +X、正の pitch は下。祈りの見本は --pitch 13 を併用|

## 顔を作り分ける列

表の1行を複製して id と seed を変え、--table で渡せます。基本12人の値付近から動かすのが目安です。外見が変わる列を変更したら、近景、遠景と肌の画像をまとめて作り直します。v1 の配役表には以下の列がありません。

|場所|指定方法|
|---|---|
|額と耳|hairline は目の高さを基準にした額中央の生え際の高さ、temple は額の両わきの上がり、slant は額の前後、vault は頭頂、occiput は後頭部。単位は mm。roundness は曲線の強さ。ear は耳の倍率。|
|ひげ|cheekline は頬の境界の上下量を mm で、link は口ひげからあごへのつながりの強さを0〜1で指定。seed で薄い場所と左右差を変える。wave は髪とひげの共通の巻きの強さ。|
|鼻|radix は鼻の付け根、hump は鼻すじの出入り、break_y はその高さ、drop は鼻先を下げる量、tip_z は前方への量。どれも mm。例えば C は鼻すじの上寄り、D はやや下寄りに山を作る。|
|頬とあご|malar は頬骨の横方向、gonion は下あごの角、jut はあご先の前後を mm で調整。chin_pad はあご先の肉付き、skew は小さな左右差。首の太さは neck の倍率。|
|目と眉|orbit は目の奥まり、rest_lid は静かな時に上まぶたを下げる量。いずれも mm。brow は眉の太さの倍率。左右の眼球は同じ世界座標の一点を見る。|

単位が mm の数は、元の形に加える変形の重みや基準位置です。他の変形も重なるため、完成した頭の寸法は出力した点から測ります。単独の頭を画面越しに正面の観客へ向ける場合は、--target にカメラの位置を渡してください。

## v5 の肌としわを描く

肌の表に sun 列を用意し、0〜1で日焼けの強さを指定します。列がない場合は0.66です。測定色を出発点に、場所ごとに日焼け、赤み、目の周囲の暗さとひげの青みを変えます。追加配役では18人が0.67〜0.94、6人が0.25〜0.36です。これは演出用の値です。毛穴は高さ画像、しみや小さな色むらは色画像に含みます。別の描画系でも画像と数値を使えます。

近景には毛根を結ぶ元の皮膚と、しわを細かく描く追加情報があります。顔を単独で描くなら次の手順を使います。

```python
from folds import refined
import numpy as np
with np.load('Heads/A/near.npz', allow_pickle=False) as f:
    raw = dict(f)
draw = refined(raw)
points, faces, uv = draw['skin'], draw['skin_faces'], draw['skin_corner_uv']
```

点と面と面ごとの UV はまとめて切り替え、法線は各コマで計算し直します。処理は各 fold_parent の2点の平均を順に追加し、fold_index の点にワールド座標の fold_offset を m 単位で加え、fold_replace の面を fold_tri と fold_uv に置き換えます。近景以外はそのまま返ります。元の面と二重に描かないでください。root_faces は常に raw の三角形を参照します。

体と一続きのメッシュが必要な場合は次のように読みます。frame は頭の作成に使った体の同じコマです。

```python
from attach import join
from anatomy import Base
base = Base(gnm_folder)
mesh = join(frame, base.skin, raw)
xyz = mesh['points']
body_faces, head_faces = mesh['body_faces'], mesh['head_faces']
head_uv = mesh['head_uv']
```

body_face_ids で胴体の面の元番号を取得します。頭の色や粗さの頂点値を使うなら head_index で xyz に対応させます。目、口、毛は別部品です。join は near と far に対応します。tiny は独自の面構成です。

## 体に合わせる

```
python head.py one/shot.npz --actor A --body motion.npz --frame 10 --gnm /path/to/assets/gnm --mood speech --talk 0.72
```

motion.npz は body に GNM Body 4.0 の点を元の順番で保存します。形は [T,37105,3] か [37105,3]、単位は m、上は +Y、顔の正面は +Z です。--frame は0始まりです。頭蓋の点から向き、位置、倍率を合わせ、首の境界を元の体に戻します。体を渡して --target を省くと、視線はその頭の前方を向きます。長い連続動作は Python の Base を一度だけ作り、各コマで head.make(base, actor, body=frame, target=point) を呼びます。motion.py に連続動作の例があります。

以下は接合用の元形状を確認する例です。近景の仕上げには上の join を使ってください。同じ体の皮膚メッシュを残し、source_index に対応する頂点を skin へ置き換えます。元の idx_skin のうち replace_skin_faces に並ぶ面に頭用のマテリアルと skin_corner_uv を割り当てます。元の目、角膜、歯、舌は描画から外し、新しい部品を追加します。首の136点は source_index[neck_index] です。下記のように接合面の順番も照合できます。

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

同じ人物で連続したコマを計算するとき、毛の束の曲がりは無表情の頭で決めます。各コマで動いた三角形の同じ位置に根元を戻します。頭を別の道具で回すときも、首の下まで頭と一緒に回すと肩に肌の点が現れます。体の境界を固定し、首で回転を弱めます。fit_hair.py は首の付け根を支点にして、同じ胴体に前後左右の動きを加えられます。

## 別の描画道具へ渡すデータ

- near.npz は近景、far.npz は遠景です。1コマずつ保存します。座標は世界座標で回転済みです。origin、rotation、scale を重ねて適用しません。Blender の軸に変換する場合は (x, -z, y) です。
- skin、eye、water、teeth、tongue、hair に各部の点があります。各部の末尾に _faces を付けると0始まりの三角形または四角形、_uv で点の UV、_rgb で線形 RGB です。皮膚には面の角ごとの skin_corner_uv を優先します。近景の歯は上12本と下12本に分かれます。遠景は上の前歯8本だけ残し、舌を省きます。眼球は虹彩、瞳孔、白目と角膜のふくらみをまとめた表面です。water は下まぶたの細い水の縁です。
- skin_color.png は sRGB、skin_roughness.png と skin_height.png は線形の8ビットです。高さは中間値0.5、差1で0.72mm、見本の強さ0.83です。materials.json は色、拡散、光沢、毛の幅と材料値の説明です。画像を読めないときは skin_rgb、skin_rough も使えます。
- 毛は二通りあります。線を使う場合は strands[本,点,3]、strand_radii[本,点]、fibre_color[本,3] を使います。束の見え方に合わせて子の毛を足せます。帯状の形を使う場合は hair、hair_faces、hair_uv、hair_rgb を両面で描きます。radii はその半幅です。両方同時に描くと濃くなります。遠景では同系統の近くの毛の色を線形空間で混ぜ、代表する毛束の太さを変えています。近景の毛の色をそのまま間引くと白髪が明滅しやすくなります。
- kind の0〜5は髪、あごひげ、口ひげ、眉、上まつ毛、下まつ毛です。root_faces は skin_faces に対する番号、root_bary はその三角形の3点の重みです。髪の形は頭や毛根に追従します。単体の head.py は接触を解きません。衣装との接触と慣性を加える手順は下記です。
- 付属の portrait.py は標準位置の見本専用です。台、背景、肩の布は確認用の小道具です。別の場所に立つ人を描くときは使う側のカメラと光を合わせてください。

## 1行ずつ配役を作る

`people.csv` の1行を複製し、先頭の id に別の名前を入れます。英数字、ハイフン、下線が使えます。日本語の文字も使えます。表の中で重複させません。色は6桁の16進数です。表計算ソフトでは先頭のゼロを残してください。

|列|値|
|---|---|
|sex|0 男、1 女|
|hair|0 巻き毛、1 直毛、2 薄毛、3 はげ、4 低いまとめ髪、5 巻いた三つ編み、6 頭布用、7 肩丈|
|beard|0 なし、1 短い、2 ふつう、3 長い、4 白まじり|
|dark、beard_color、skin、iris|髪、ひげ、肌、虹彩の色。白髪は年と種類に応じてここから変化|
|wrinkles、skew|しわの重みは0〜2。左右差の符号で側を変え、絶対値で量を調整|

age だけを変えると骨の設定、髪型、色むらの起点を保ったまま年を取ります。seed を変えると別の配役になります。女性用の髪を単体の --hair で変えた場合も、対応する肌の画像を更新できます。基本12人用の cast.csv は文字の指定に対応します。

```
python pack.py One --table people.csv --cast M02 --res 1536
python head.py aged/head.npz --table people.csv --actor M02 --age 70 --maps 1536
python people.py stage.csv --seed 989 --men 5 --women 3 --minimum 4.15 --avoid people.csv --out Background --level tiny
```

--seed を付けると新しい表を作ります。既存ファイルへの上書きはしません。付けなければ既存の表を読みます。--avoid は繰り返し指定できます。既存12人、追加指定の表、新しい表で先に採った人と、無表情の頭の27点と眼球の中心2点を比較します。色、髪、名前は距離に加えません。--minimum は対応点間の距離の二乗平均平方根で、単位は mm です。1人につき1000候補を選び直しても指定距離に届かなければ例外になります。値を変えずに別の seed で再試行できます。形の距離では人が見分けられるかを確定できません。

tiny.npz は背景用です。肌は頂点色を使い、肌の画像と近景用の毛の線は読みません。skin_cluster は元の頭から縮小後の点への対応で、元の頭の面は残しません。元の胴体の頭を外し、neck_source_index に neck_index の点を合わせます。約70〜110画素の顔を想定しました。近づく場合は far、near に切り替えます。

## 芝居と台詞

```
python head.py quiet-joy.npz --actor D --mood joy --amount .4 --soft
python head.py trouble.npz --actor B --mood prayer --amount 1 --strain --pitch 16
python head.py syllable.npz --actor C --mood speech --talk 1 --viseme seal --following open --blend .65
python speak.py talk --actor A
python test_poses.py assets/gnm poses ABDE --blind
blender -b --factory-startup -P stage.py -- poses Heads plates --cast ABDE --size 314 360 --samples 12
```

--blind は試写に必要な別人3人の形も作ります。喜びの --soft は口を閉じ、祈りの --strain は眉間と唇にも力を入れます。--amount は0〜1。祈りは0.4ですでに閉眼します。発話は rest 安静、seal 唇を合わせる、open 縦に開く、wide 横へ開く、round 丸める、teeth 前歯を下唇に近付ける、の6形です。--blend は次の形への進み具合です。acting.line は24 fps の時刻例です。音声や音素認識は使いません。夜は灯をカメラの左寄り、目に近い高さに寄せ、白目の上にまぶたの影を残します。光源位置と距離は portrait.setup の lamp を参照してください。

## v5 の衣装に合わせる

[delivery-v5](https://github.com/proofgauge/morphstage/tree/8938843a145a4de63bac59687b7c3638ef97249d) 側で `python examples.py down outfits` を実行し、出力ファイルを指定します。breeze と walk も同じ指定です。服の NPZ には robe_vertices[T,N,3]、robe_faces[F,4]、必要に応じて belt、veil、mantle も同じ形で用意します。体と服の動き、長さの単位と座標は一致させます。着衣の試写には各部品の _rgb も読みます。

```
blender -b --factory-startup -t 8 --python-exit-code 1 -P fit_hair.py -- outfits/down-body.npz outfits/down.npz bow --actor D --turn --frame 24
blender -b --factory-startup -t 8 --python-exit-code 1 -P fit_hair.py -- outfits/down-body.npz outfits/down.npz shoulder --actor F --hair shoulder --turn --frame 24 --audit-only
blender -b --factory-startup -t 8 --python-exit-code 1 -P fit_hair.py -- outfits/breeze-body.npz outfits/breeze.npz covered --actor G --hair under
blender -b --factory-startup -t 8 --python-exit-code 1 -P clothed.py -- outfits/down-body.npz outfits/down.npz bow Heads pictures
```

--frame なしでは全コマを順番に処理します。--turn は指定した1コマに72コマの頭の動きを加えます。--action には frame,pitch,yaw,roll,blink の列を持つ CSV も指定できます。frame は元の体と衣装の0始まりの番号です。--table と --actor で配役を替えられます。頭布の下は under を指定します。頭布そのものは v5 の入力を使います。

--keep 0 26 52 68 を加えると全コマの計算と検査は変えず、その4コマだけを書き出します。標準の出力は frame000.npz から始まり、元の体のコマ番号は body_frame です。fit.csv が検査表です。異常時にはコマ番号を示して止まります。--audit-only は検査だけを行います。--diagnose は原因調査時に最後のコマまで記録する指定です。異常のあるコマは使えません。新しい動きには新しい出力先を使います。

## 配役と色

基本の表には12人、people.csv には追加24人がいます。配役表は1行につき1人です。数値の列を増やすときは空欄を避け、全員に値を入れてください。追加の列を省略した場合は0を使います。

|場所|追加列と単位|
|---|---|
|額と頭|forehead_w は額の左右、vault_w は頭頂近くの幅、ear_out は耳の張り出し。いずれも片側の変形量を mm で指定|
|鼻とあご|nasion は鼻根の上下、ramus はあごの角の上下、chin_w はあご先の幅。いずれも mm|

配役選びでは鼻や目を含む29点の立体距離、頭頂と後頭部などを除いた正面方向の距離、目頭間、鼻幅、口幅、耳の高さ、両目の中心間を調べます。顔の横幅だけで差を稼がないようにしています。条件に合う候補を最大7個集め、正面の差と立体距離を合わせて選びます。今回の配役は people.csv です。v5 までの顎や日焼けの調整に加え、v6 で立体寸法と顔の奥行きを調整し、v7 では主役同士も同じ近さで検査します。以下の最初の行は別の表を作る例です。乱数を同じにしても、個別に調整した値は people.csv からのみ再現できます。形の範囲の根拠と限界は [出典](SOURCES.md) にあります。

```
python people.py cast24.csv --seed 5172 --minimum 4.15
python people.py people.csv --out Crowd --level near
python people.py people.csv --out Extras --level tiny
blender -b --factory-startup -P uncovered.py -- Crowd studies --angles 0 37
```

肌の基準色は measured.csv の sRGB 欄から丸ごと選びます。表に無い6桁の skin を渡すと、sRGB の3成分の差の二乗和が最小の実測色を使います。ランダム配役でも成分ごとの抽選はしません。肌の場所による局所差、ひげ跡と光によって最終の画素は変わります。24人の例は測定値の全域を均等に選んだ統計標本ではありません。年齢や地域から色を推定していません。

女性の首の長さは体側とのつなぎ目を残して調整しました。頭布用の under では v5 の頭布との接触を保つため、頭の位置を持ち上げる処理を省きます。髪型と head の形を決めてから、それに合う頭布を使います。頭布との組み合わせを変えたら必ず fit_hair.py で調べます。額と目じりのしわは顔の点の浅い溝です。動かすときは skin を更新し、面の向きと法線を計算し直してください。肌の色だけを貼り替えても表情に伴う影は変わりません。

## 喜びの動きと遠景

```
python head.py subtle/head.npz --actor A --mood joy --soft --amount 1 --maps 1024
python head.py small/head.npz --actor B --mood surprise --amount .4 --small 1 --far
python smile.py joy --actor A
blender -b --factory-startup -t 8 --python-exit-code 1 -P stage.py -- joy Heads frames --cast A --size 600 672 --samples 12
blender -b --factory-startup -t 8 --python-exit-code 1 -P distance_study.py -- Heads distant
```

smile.py は24コマ毎秒で3秒間、頬と口を別の時刻から動かします。smile.csv にそれぞれの値を残します。直接動かすときは head.make の cheek_lead を0〜1で指定し、口が開く数コマ前から増やします。口角には左右の変位の平均を使い、元々の顔の傾きは一部残します。

--small は0〜1。既定は0で、大きい顔には0のまま使います。60画素の見本は1。強さが0と1のときは補正しません。弱い表情の眉、まぶた、口の差を出すため、感情ごとに中間の強さを変えます。強さ0.4では驚きがおよそ0.61、恐怖がおよそ0.69になります。祈りと静かな顔は変えません。far と tiny は面数の選択で、補正とは独立です。60画素は目と歯を保った far で試しました。

## 視線と照明

```
python head.py look/down.npz --actor A --target 0 1.07 1.30 --lid-follow .84 --maps 1024
blender -b --factory-startup -P portrait.py -- look/down.npz proof.png --maps look --light sky,lamp
blender -b --factory-startup -P illumination.py -- Heads eyes --samples 20
```

--lid-follow は0で連動を止め、1で最大、既定は0.84です。Python からは head.make の lid_follow、または表の追加列 lid_follow で同じ値を渡せます。視線に合わせて上まぶたのふちを動かし、最後にまばたきを合成します。eye_rgb を線形の頂点色として使い、眼球の上に元の角膜を重ねないでください。虹彩の外側は暗く、白目の上にまぶたの影を含みます。光の反射は描画側で小さく抑えます。空の色を虹彩に直接足したり、黒目に発光を足したりすると暗い茶が失われます。

sky は大きな空の光、day は日なた、lamp は1灯と弱い環境光です。位置と光量は portrait.setup、目と肌の描画条件は portrait.py と materials.json にあります。--classic は診断用の一部切り替えです。v7 と比較する場合は、別の場所に置いた delivery-head-v7 のプログラムと配役表で同じ姿勢を作り、同じカメラと光で描きます。

## 配役を伏せた確認

同じ画像を全員に示すための手順です。OldCrowd と oldStudy/bare は v7 側で生成した追加24人と髪なしの肌です。v7 の試写画像や体データは収録していません。初めて見る人には mixed フォルダーだけを渡し、その人の答えを記録するまで key.csv は開きません。

```
python shuffle_cast.py jobs Heads study/bare OldCrowd oldStudy/bare blind
blender -b --factory-startup -t 8 --python-exit-code 1 -P plates.py -- blind/training.job blind/training
blender -b --factory-startup -t 8 --python-exit-code 1 -P plates.py -- blind/cast.job blind/cast
python shuffle_cast.py mix blind/cast blind/mixed blind/key.csv
python read_cast.py blind/mixed blind/guesses.txt blind/training
```

最後の行は FFmpeg と NumPy を使う補助比較です。別の24人の明暗と勾配の平均に各画像がどちらに近いかを1枚ずつ求め、配役記号を出します。入力は架空の配役の画素だけです。12人の内訳や対応表は渡しません。--light sky を最初の行に加えると空の光になります。試験記録を残すため、各試行の出力には新しい名前を使ってください。
