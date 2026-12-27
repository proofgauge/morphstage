# Morphstage · Head v8
1. [準備と使い方](GUIDE.md) · Python 3.10 以降と NumPy。GNM Body 4.0 の出力を assets/gnm に置くか --gnm DIR で指定します。
2. 近景では `folds.refined` か `attach.join` でしわの付いた面を描きます。`python pack.py Heads --res 1024` で男女各6人の near、far、tiny、肌の PNG 3種、材料の JSON を作ります。単位は m、上は +Y、前は +Z です。
3. `python head.py one/head.npz --actor A --mood joy --soft --maps 1024` で静かな喜び。60画素用の例は --far --mood fear --amount .4 --small 1 です。
4. [36人のばらつき](spread.csv) · [比較基準](norms.csv) · [形と再現手順](GUIDE.md)。`python spread.py old.csv new.csv report.csv` で男女別16項目を照合します。
5. `python people.py people.csv --out Extras --level tiny` で追加24人。別の配役例は `python people.py new.csv --seed 876 --avoid people.csv --minimum 4.15` です。
6. `blender -b --factory-startup -t 8 --python-exit-code 1 -P fit_hair.py -- body.npz clothes.npz dressed --actor D` で v5 の衣装に合わせます。
7. `python lid_check.py Heads Crowd lids.csv` で近景36人のまぶた、`python fixation.py` で視線を検査します。`blender -b --factory-startup -t 8 -P portrait.py -- one/head.npz face.png --maps one --light lamp` で CPU 試写します。
8. [検査表の読み方](CHECKS.md) · [出典と条件](SOURCES.md) · コードは [MIT](LICENSE)、GNM は Apache-2.0、算出色表は CC BY-SA 4.0。重みや画像、動画は含みません。
