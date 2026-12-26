# Morphstage · Head v3
1. [使い方と GNM の準備](GUIDE.md) · Python 3.10+ と NumPy。GNM Body 4.0 の書き出し先を assets/gnm に置くか --gnm DIR で指定します。
2. `python pack.py Heads` で男性6人と女性4人を作成。各人に near、far、tiny の NPZ、肌の PNG 3枚、材料値 JSON を出力します。
3. `python head.py scene/head.npz --actor B --mood joy --amount .4 --maps 1536` で単独の顔、--lid-follow で視線に伴うまぶたの動きを調整します。
4. `python people.py people.csv --out Extras --level tiny` で24人を作成。別の配役を引く例は `python people.py new.csv --seed 876 --avoid people.csv --minimum 3.85` です。
5. `python speak.py talk` で6つの口形をつないだ72コマを出力します。距離は m、上が +Y、前が +Z です。
6. `blender -b --factory-startup -t 8 --python-exit-code 1 -P fit_hair.py -- body.npz clothes.npz dressed --actor D` で v5 の衣装との接触を解きます。
7. `blender -b --factory-startup -t 8 -P portrait.py -- scene/head.npz face.png --maps scene --light lamp` で CPU 試写。--light sky は朝の空、lamp は一灯です。
8. [検査の範囲と結果](CHECKS.md) · [出典と利用条件](SOURCES.md) · [MIT](LICENSE) · GNM は Apache-2.0。モデル本体、重み、画像、映像は含みません。
