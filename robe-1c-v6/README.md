# 毛の長衣、肩に掛ける外布、頭布

[見本一式](preview/robe.zip) ・ [衣の調整](直し方.md) ・ [資料と利用条件](参照資料.md) ・ [動作別の集計](results.csv) ・ [全コマ](frames.csv) ・ [膝の断面](lap.csv) ・ [手元と裾の変位](support.csv)

5人分の型紙と、各3秒の動きを生成する。体は GNM Body 4.0。上が +Y、正面が +Z、着る人の左が +X。世界の単位は m、毎秒24コマ。外布は一枚の開いた四角い格子で、左肩から背を通って右肩を回り、胸を斜めに渡って左腕へ戻る。両端の角を残した。

|入力名|体と衣の組み合わせ|動きの入力名|
|---|---|---|
|worker|173 cm、うす茶の膝下丈|kneel 膝をつく、raise_arms 両手を上げる|
|noble|182 cm、生成りの足首丈とあかねの上着|stand 呼吸を伴う立位|
|woman|163 cm、あいの長衣と染めない毛の色の薄い頭布|walk 歩く、adjust 両端を手で持って寄せる|
|elder|168 cm、灰色の長衣|sit 腰を下ろす、rise 立ち上がる|
|child|148 cm、頭・頬・あご・胸郭・肩幅を変えた黄土の短衣|run 小走り|

## 準備

Linux、Python 3.12、g++ と make を使う。動画は FFmpeg と ffprobe、比較と旧版は Blender と DejaVu Sans を使う。確認した版は Blender 4.3.2、FFmpeg 7.1.5。以下はこの README のあるディレクトリで実行する。出力は毎回新しい場所を指定する。

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install numpy==2.3.5 scipy==1.17.0 Pillow==13.0.0
export OPENBLAS_NUM_THREADS=1
make -C dress
python3 -m unittest dress.test_dress
```

変換済みなら body.json と body.bin、parts.bin、rig.json をまとめたディレクトリを環境変数 GNM_DIR に絶対パスで指定する。既定はこのフォルダ内の assets/gnm。初めてのときは[配布条件](参照資料.md)を確認してから、次の例でローカルに用意する。作業用の親ディレクトリを変えたいときは最初の行を変える。

```sh
D="$(pwd)/work/runtime"
mkdir -p "$D/export"
python3 -m pip install absl-py 'etils[enp,epath]' einops immutabledict jaxtyping opt-einsum
curl -fsSL https://huggingface.co/google/gnm-v4/resolve/main/v4_0/gnm_body.npz -o "$D/body.npz"
echo "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353  $D/body.npz" | sha256sum -c -
mkdir -p "$D/GNM"
curl -fsSL https://codeload.github.com/google/GNM/tar.gz/69a73d4e70c0daacdb2af9e71cc8e52260868781 | tar -xz --strip-components=1 -C "$D/GNM"
git -C "$D/export" init -q
git -C "$D/export" fetch --depth 1 https://github.com/proofgauge/morphstage.git b33712c8facedd6fec6c865a086f899a95612d4a
git -C "$D/export" archive FETCH_HEAD tools | tar -xf - -C "$D/export"
PYTHONPATH="$D/GNM" python3 "$D/export/tools/export_gnm.py" --weights "$D/body.npz" --license-file "$D/GNM/LICENSE"
export GNM_DIR="$D/export/assets/gnm"
```

## 使い方

```sh
# 座る動き1本と立位の型紙1点。座面の高さは 0.440 m
python3 -m dress.run work/first sit noble --mesh
# 全動作と5人の立位を再検査。計測だけなら --mesh は不要
python3 -m dress.run work/qa --jobs 4
# 全方向の静止画、旧版との比較3枚、動画8本
python3 -m dress.show work/pictures --jobs 4
python3 -m dress.scale work/pictures
# 旧版の立位、歩行、前傾歩行、手を合わせる例を従来の処理で再作成
python3 -m dress.legacy work/earlier
```

1本だけ描く例は `python3 -m dress.show work/one --only movie --actions walk`。静止画だけなら `--only views`、比較は `--only pairs`。コア数やメモリが少なければ並列数を下げる。家庭用のCPUでは全動画の描画に数分以上を見込む。

--mesh で動作ごとに NPZ ができる。robe、belt、tail と、該当する場合は mantle または hood が入る。各層の _vertices は [時刻, 点, 3]、_faces は [面, 4]、_uv は [面, 4, 2]、_rgb は [点, 3] の線形色。対角線 0–2 で三角形にする。薄い布は両面を描く。fps、scale、height_cm も保存する。体も合わせる場合は同じ環境で次のように得る。配布用には体のキャッシュを入れない。

```python
from dress.motions import actor, pose
from dress.run import frame_parts
m = pose(actor('elder'), 'sit', 32)
body, triangles, _ = frame_parts(m)['body']
```

動画は追従カメラを使い、頭布を直す動きだけ胸から上に寄る。scale.jpg は身長の比較。各役の jpg は正面・側面・背面、grey は側面と背面。pair は旧版を左、新版を右に置いた。旧版は同じ体の点列を服に通し、両方に同じ縮尺・視点・照明と色系統を使った。旧版の look は上着11、座り31、頭布12。

## 数値の読み方

- 8動作×72コマと5立位で、体と衣、衣同士、衣の自己交差を検査。縫い目で頂点を共有する隣接面を自己交差から除く。角膜も含む。着座時は座面も対象。全層の最低点、有限値、面・UV の固定を確認する。
- 各頂点で前後の移動の長さの和から直行距離を引いた半分と、前後の中点からの距離を測る。基準体で 10 mm と 25 mm を超えると停止。各人の倍率を掛けて判定する。連続する2回の逆向きの移動も別に検査する。各移動が 0.3 mm 超で内積の正規化値が −0.8 未満を反転とした。
- 全動作で交差、跳ね、連続反転の検出は各0。膝をつくときの裾は床から最小 1.17 mm。立位で外布と左前腕の袖の標本点の最短距離は 12.82〜15.86 mm。頭布の角は指先から 3.62 mm を保つ。歩行で帯の根元の左右の移動幅は骨盤に対して約13 mm、端は約101 mm。
- lap.csv は左右の同じ位置と中央に上から線を下ろした差。正なら中央が低い。膝中心の近くの x=±117 mm、z=25 mm では 12.17 mm から 15.81 mm。z=0 では 6.54 mm の盛り上がりから 6.11 mm の下がりに変わった。外側でも測り、旧版で計測範囲に面がない点は MISS として残した。
- 古い服を使う場合は v5/wardrobe.py をそのまま呼べる。入力の body は GNM 順の [コマ,37105,3]。v5 の出力では帯と端が一体。legacy の出力内に例がある。

## 残る課題を大きい順に

1. 上着は肩と腕の位置を基準にし、襞の寄り方を決めている。左腕との間隔がわずかに残り、正面の弧の間隔もややそろう。任意の外力で滑る布や、同一の織り長を厳密に守る計算には対応していない。
2. 腰をかけた両膝の上にはまだ余裕が多い。椅子の寸法や立ち座りの速さを変えるときは再調整が要る。検査は標本コマと座面の箱が対象で、椅子の脚やコマの間の連続衝突は測っていない。
3. 頭布は肩の縁に多少の張りが残る。指は両端を持った状態から開始する。子どもは体の比率を変えた近似で、年齢や灰色の輪郭の印象は第三者に未確認。
