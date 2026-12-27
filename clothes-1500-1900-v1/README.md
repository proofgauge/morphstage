# 4時代の西洋衣服 35着

[図版と年代順テスト](preview/clothes-1500-1900-v1.zip) ・ [資料と想像した箇所](資料.md) ・ [直し方](直し方.md) ・ [動作別](results.csv) ・ [全コマ](frames.csv) ・ [札](card-tests.csv) ・ [露出](coverage.csv) ・ [室内の明度](night.csv)

## 見方

ZIP を展開して index.html を開く。通信は不要。組 A〜D から選び、古いと思う順に4枚を押す。最後に答え合わせをする。名前と年代は回答まで表示されない。組 D は子どもだけの組。初見で試すときは、図版を見る前に組と並べた順、迷った2枚を記録する。端末から回答を送信する機能はない。

「全図版を見る」で各人の正面、横、背中の組が35枚、接写8枚、立位・歩行・着座・筆記の組が4枚、暗い室内5枚を開ける。画像を押すと原寸表示。子どもの全身は見やすいように大きく写した。

## 使う服を選ぶ

scenes/ の名前は記号と年をハイフンでつないだもの。例は faculty-1600.glb。GLB は m、上が +Y、正面が +Z。標準の身長は大人1.70 m、子ども1.23 m。帽子はその外。form- で始まるノードが取り外せる人台。ファイルは立った姿勢で、埋め込みの布と頂点色を使う。

|年|記号と役|
|---|---|
|1520、1600|faculty 大学教師、friar 黒い修道服、pressman 印刷職人、trader 商人、matron 商家の妻、field 農民、crown 王、clerk 役人、guard 兵|
|1520|rope 茶の修道服、noble 貴族、child 村の子|
|1600|deck 船の乗組員。オランダの町の人は trader-1600|
|1630|puritan 清教徒の男、coif 清教徒の女、child 子ども|
|1760、1780|1760 は preacher 野外説教の牧師、pit 炭鉱夫、lady 貴婦人。1780 は sailor 水夫、child 船の見習い|
|1860〜1880|1860 は settler 開拓者。1870 は mission 宣教師、mill 工場の働き手。1880 は nurse 看護人、child 学校の子|

以前の18着の型を src/costume.py で修正。肩から腕を下ろし、ひじで布が余るようにした。修道衣は帽子を外し、黒い革帯と茶衣の縄を分けた。1520年の妻の頭布は後ろを覆う。1600年の教師は房のない柔らかな角帽。兵には灰色の鉄と擦り傷、1520年型には前だけの膝当てを付けた。金の縁は王と役人に限定した。

## 動作を取り出す

Debian 13、Python 3.12、NumPy、SciPy、Pillow、C++17、OpenMP、Embree 4 開発用ヘッダと共有ライブラリを使った。カレントディレクトリはこの README の場所。作業用の複製で実行する。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 OMP_WAIT_POLICY=PASSIVE
sh compile.sh
python src/run.py work/take --role faculty-1600 --action write --height 168 --write-body
python src/run.py work/take --role mill-1870 --action walk --height 185 --dirt .8 --patch 2 --wear .7
```

--role は拡張子を除く GLB 名。--action は stand、walk、sit、write。--height は cm で大人168、185、子ども117、132。既存の動作ファイルは上書きしない。交差検査で失敗した動作も書き出さない。

7世紀版に合わせた NPZ は 24 fps、80コマ、m、+Y が上で +Z が前。衣服ごとの *_vertices は [80,N,3]、*_faces は0始まりの四角面 [F,4]、*_uv は面の各角 [F,4,2]。対角線は0と2を結ぶ。*_yarn は素材座標2成分と摩耗量、*_material は布1・2、革3、金属4。*_rgb と *_vertex_rgb はリニア色。--write-body で別に出る *-body.npz の body と faces は人台の頂点列と三角面。

```python
import numpy as np
with np.load("work/take/faculty-1600-write-168.npz", allow_pickle=False) as take:
    for k in take.files:
        if k.endswith("_vertices"):
            print(k, take[k].shape)
```

cards/ の札から呼ぶ場合は src を Python の検索パスに加える。座標は生成中と同じ Z 上、−Y 前。戻り値は Player と頂点位置。人物の足元を原点とした。椅子や室内を設置する部品は含まない。座面と机、筆記具は比較画像だけの補助。4時代に対応する区分がないため world は省略した。

## 全体を再生成する

Node.js と npm も用意する。assert を有効にして実行。コンパイラが libembree4.so.4 を見つけられない場合は compile.sh 内のリンク指定を環境の共有ライブラリ名に合わせる。

```sh
npm install --no-save --no-package-lock gltf-validator@2.0.0-dev.3.10
mkdir -p textures
python src/surface.py
python src/export.py --probe
python initial.py
node validate.cjs
python src/cards.py --write
python src/motion.py --jobs 3
python src/studio.py
python src/studio.py --night
python src/studio.py --detail
python src/actions.py
python src/album.py
```

- GLB 35件、形式エラーと警告0。最大6,369,524バイト。札35枚、113画角の中心に衣服か人台が見える。標準と身長1.70 m の両足の高さ誤差は0 mm。全身図の最小余白は2.15%以上。
- 35着 × 4動作 × 2身長 × 80コマで22,400コマ。人台と着衣の全三角面を照合し、交差0組。床下0、最大移動28.22 mm 未満、前後コマの中点からのずれ9.65 mm 未満。歩行はその場で足を運ぶ。支持足の高さを検査した。
- 標準寸法の各動作7コマ目を8方位から照射。胴、上腕の芯、脚、足の芯の露出0画素。1520年の妻の背面で人台の頭と耳が見えた画素も0。投影は260×390で、手、首、顔、まくった袖の下の前腕は意図して見せる。
- 暗い室内で5着を撮影。保存後の JPEG の明度を部品ごとに集計。白い襟の中央値114〜186、黒布21〜35。最も暗い黒布でも下位1%点は11。明度6未満または249超の比率は各部0.04%未満。室内の方向光と壁の反射を近似した条件での測定。

## まだ弱いところ

1. 初見の第三者が4時代を正順に並べられるかは未測定。職人や子どもの服は年代をまたいで似る。史料のない制服や宗派ごとの細部は想像を含む。
2. 手は簡単な木の人台。筆記は前腕と手首の運動まで。指の握り、別の骨格や GNM での着用、着席への遷移、歩行の水平接地は未検証。
3. 肩の継ぎ目、重ねた布どうし、着座時の張った前掛けは接写で不自然な箇所がある。布の重さと動きを断面と曲げで近似した。衣服どうしや家具との衝突は保証しない。
