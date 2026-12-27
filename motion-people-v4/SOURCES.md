# 使用した記録と条件

コードは [MIT](LICENSE)。記録は下記の条件を引き継ぐ。生成時に元ファイルを配る必要はない。クレジットにはこの節とリンクを残す。BVH の原本、外部のキャラクター、人体の重みは含まない。

## 表示と原文

- The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.
- [The 100STYLE Dataset — original dataset and creator credits](https://doi.org/10.5281/zenodo.8127870) · [Real-Time Style Modelling of Human Locomotion via Feature-Wise Transformations and Local Motion Phases](https://doi.org/10.1145/3522618) · [BVH retarget and conversion credits](https://github.com/orangeduck/100style-retarget/tree/dd49acf977a2be05f76d56b36f8d3d8324d4c092). Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Extracted, normalized, retimed and retargeted from the modified BVH edition. No endorsement implied. 著者表示は上記の原著・配布元への直接リンクで示す。[ライセンス第3条](https://creativecommons.org/licenses/by/4.0/legalcode.en)に従い、改変した旨と利用条件も示す。

| 記号 | 利用を確認したページと原文 | 範囲 |
|---|---|---|
| C | CMU Graphics Lab [原サイト](http://mocap.cs.cmu.edu/) の[保存ページ](https://web.archive.org/web/20250107175851/http://mocap.cs.cmu.edu/) “You may include this data in commercially-sold products, but you may not resell this data directly, even in converted form.” [FAQ の保存ページ](https://web.archive.org/web/20241229001943/http://mocap.cs.cmu.edu/faqs.php) “The motion capture data may be copied, modified, or redistributed without permission.” [BVH 変換版の許諾](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/READMEFIRST.txt) “place no additional restrictions on the use of this particular BVH conversion.” | 商用の作品内で利用できる。変換版を含む記録自体の転売は不可。公式サイトは保存された原文で照合した。 |
| S | [100STYLE の原配布記録](https://doi.org/10.5281/zenodo.8127870) と著者のデータセットページ “For creative or commercial work please credit in an appropriate way.” “This work is licensed under a Creative Commons Attribution 4.0 International License.” [BVH 配布元](https://github.com/orangeduck/100style-retarget/tree/dd49acf977a2be05f76d56b36f8d3d8324d4c092) “This version of the data is licensed under the same terms as the original dataset which is Creative Commons Attribution 4.0 International.” | 動きの再利用、改変、商用利用が可能。表示が必要。非商用の研究に限定された Geno.fbx は未使用。 |

## 区間と移し方

BVH の先頭を 0 とし、終了番号のコマは含めない。[原ファイルの SHA-256 と読み取り位置](recordings.json) で入力を固定した。C は [BVH ディレクトリ](https://github.com/una-dinosauria/cmu-mocap/tree/09a07f54f3bbb58797325f009282d0b2048a2871/data) の3桁の番号の下、S は [BVH アーカイブ](https://theorangeduck.com/media/uploads/Geno/100style-retarget/bvh.zip) の bvh ディレクトリにある。

|番号・ファイル名|条件|Hz|開始|終了|使った動きと補った箇所|
|---|---|---:|---:|---:|---|
|09_02.bvh|C|120|26|111|走行。骨盤の回旋と横揺れ、腕の振り、足の高さ。歩幅と接地を調整|
|20_02.bvh|C|120|38|176|二人の連結歩行の一人目。上体の位相を使い支える手を配置|
|21_02.bvh|C|120|38|176|同じ試行の二人目。体格を高齢者に合わせ、上腕に手を置く|
|22_04.bvh|C|120|27|476|肩に手を置かれる側の上体の反応|
|23_04.bvh|C|120|27|476|肩に手を伸ばす側の体重と向き。手先の目標は二人の肩幅と高さから計算|
|22_10.bvh|C|120|60|493|身を寄せる対動作。胸と頭の動き。抱擁の手の軌道は補作|
|23_10.bvh|C|120|60|493|同じ試行で身を寄せる側。背の接触位置は補作|
|26_11.bvh|C|120|84|423|かがんで持ち上げる記録。腰の落ち方と戻るタイミングを利用。子どもとの協調は補作|
|74_15.bvh|C|120|202|280|坂を進む姿勢と脚の運び。斜面に足裏を拘束|
|113_19.bvh|C|120|146|313|昇段時の脚の軌跡。段の位置を調整し、踏み替えを解く|
|Neutral_ID.bvh|S|60|301|1430|待機の重心移動。両手を合わせる|
|Old_ID.bvh|S|60|461|2030|待機の向きと荷重。手首を重ねる|
|Akimbo_ID.bvh|S|60|365|1190|腰の近くに手を置く待機|
|ArmsFolded_ID.bvh|S|60|343|1473|腕を組む待機。手を相手側の腕に沿わせる|
|WalkingStickRight_ID.bvh|S|60|393|1512|つえを使う待機。グリップと指を補作|
|ArmsBySide_ID.bvh|S|60|319|1307|腕を下げた待機。子どもの骨長で再計算|

動作の種類を説明する語は利用側の分類。各記録が完成映像と同じ状況で収録されたとは限らない。特に抱き上げ、抱擁、子どもや高齢者の動作は近い記録に接触、指、姿勢の補正を加えた再構成。人物の外見や体格は記録から再現していない。待機は表の区間内で左右の変化が大きい部分をさらに抽出する。

## 基盤と表示

|対象|条件と出典|扱い|
|---|---|---|
|変更元|[Motion People v3](https://github.com/proofgauge/morphstage/tree/14677afe2ab5ae0ccdb29ef16806b0a1f77a1689/motion-people-v3)、MIT|計算、関節、表面、検査、衣装と描画のコードを継承し変更した。旧版との比較にも使用。|
| 身体 | [GNM Body 4.0](https://huggingface.co/google/gnm-v4) と [公式コード](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781) は [Apache 2.0](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/LICENSE)。商用利用可。再配布時にはライセンスと該当する表示の保持、変更の表示等が必要 | [手順](README.md) で取得し SHA-256 を確認。体形、関節、指、足底を実行時に変形。重み、変換済みモデル、元のコードの配布は含まない |
| 変換・読み込み | [変換器](https://github.com/proofgauge/morphstage/tree/b33712c8facedd6fec6c865a086f899a95612d4a/tools) と [v5](https://github.com/proofgauge/morphstage/tree/8938843a145a4de63bac59687b7c3638ef97249d) は MIT | 読み込み部を v5 の actors.py から移植。著作権表示と許諾文は LICENSE に保持 |
| v1 互換の連結動作と新旧比較 | [PLOS ONE, doi:10.1371/journal.pone.0136043, 表 2](https://doi.org/10.1371/journal.pone.0136043)。[CC BY](https://creativecommons.org/licenses/by/4.0/)、商用利用可、要出典・改変表示 | 通常歩行の 30〜40 歳群と 61〜77 歳群の集計値。屋内歩幅は 70.6 / 66.8 cm に共通の 0.704 倍、身長倍率と体格補正。利き腕振幅は 53.4 / 35.7 度、速歩は 64.6 / 53.9 度、体軸回旋は 6.71 / 4.44 度。全振幅の半分を振動の係数にした |
| v1 互換の膝 | [BMC Musculoskeletal Disorders, doi:10.1186/s12891-023-06301-4, 表 5](https://doi.org/10.1186/s12891-023-06301-4)。[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)、商用利用可、要出典・改変表示 | 女性群の膝可動域 67.63 / 57.84 度の比を足の持ち上げ量に適用し、膝は逆運動学で解く。同研究で男性群は 62.74 / 62.72 度。見本で選んだ傾向を全年齢・性別の標準とはしない |
| 基盤 | [Motion Base v1 固定版](https://github.com/proofgauge/morphstage/tree/04c5d26de57578b9077f57c6d362dd9416c1d42d)、MIT、商用利用可 | GNM 読み込み、関節・皮膚変形、接触検査、描画、単体テストを継承して変更。著作権表示と許諾文を LICENSE に保持 |
|目視資料|[The Met 436964](https://www.metmuseum.org/art/collection/search/436964) と [436913](https://www.metmuseum.org/art/collection/search/436913) は Public Domain、[Open Access](https://www.metmuseum.org/policies/open-access)|立ち姿と布の落ち方を確認するための参照。絵は収録しない。|
|衣装と髪|このモジュールの wardrobe.py と studio.py、MIT|同じ配色の検査用の服を数式で生成。外部テクスチャは不使用。|

Python 依存は [NumPy](https://numpy.org/doc/stable/license.html) と [SciPy](https://scipy.org/about/) が BSD、[Pillow](https://pillow.readthedocs.io/en/stable/about.html) が HPND。動画は手元の [FFmpeg](https://ffmpeg.org/legal.html) を外部コマンドとして使う。libx264 を有効にしたビルドの配布は GPL の条件に従う。依存パッケージ、エンコーダー、GNM 本体は同梱しない。生成した全頂点列を配布する場合も、元のモデルと各素材の条件を別途確認する。
