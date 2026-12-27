# 図像と寸法をどう読んだか

年代設定は7世紀前半の東ローマ。年代の確かな器、着用具、少し前の図像、軍事文献を分けた。下記の長さは cm。器の径を武器の長さに換算していない。項目の右端は身長170の人体に合わせて決めたモデルの値。

|資料・年代|読み取れる形と実測値|モデルで採った形、推定部分|
|---|---|---|
|宮廷工房の銀皿 [464377](https://www.metmuseum.org/art/collection/search/464377)、[464380](https://www.metmuseum.org/art/collection/search/464380)、629〜630年|銀皿の径49.4、26.6。槍、脛の履物、腰を覆う短い衣、武装を示す姿勢。表現対象は制作年代より古い|槍237.7、筒のある履物の上端は直立時およそ40。銀皿に見える古典的な兜や裸の膝は転用しない|
|組立式の兜 [24685](https://www.metmuseum.org/art/collection/search/24685)、6〜7世紀|鋼・銅合金・金。高さ21.8、径19.9、907 g。細い帯金、額帯、頂部のつまみ。帰属は東ローマまたはゲルマン系。頬板と鎖の後垂れは解説による復元|帽体と頂部の高さ21.8、額帯幅19.9、前後24.2。帯金6本。頬板約13、鎖垂れ約18は推定。幅に鋲の突起を含めない|
|東ローマの兜 [35692](https://www.metmuseum.org/art/collection/search/35692)、6世紀|鉄・銅合金・金、高さ19.4、幅20.3、2102 g。金を用いた高級品|色と帯金の仕上げの比較。官位を判定できる資料ではない|
|ラヴェンナの聖堂内陣北側のモザイク、547年頃。[図の位置と年代](https://en.wikipedia.org/wiki/Basilica_of_San_Vitale)、[観察した写真](https://commons.wikimedia.org/wiki/File:Sanvitale03.jpg)|左端の警護兵。緑の長円盾、周縁の金の帯と青い点、青い中央金具、ギリシア文字 Χ と Ρ の合字。上側右に輪が来る。盾の実寸は不明|外形66.2×88.8。線と環を立体で作った。同じ図案が7世紀の全軍に残った証拠はない|
|エジプト出土の衣 [475116](https://www.metmuseum.org/art/collection/search/475116)、4〜7世紀|136×104。袖のある織り上がり、軍の規格ではない|袖口を手首まで通し、裾を腰帯で膝上まで引き上げる。立位の肩から裾は約77。短い外套の中央丈56、65.1、71.5|
|軍事教本 `Strategikon` 第1巻第2章と第12巻B、6世紀末〜7世紀初頭とされる。成立時期には諸説。[装備の概説](https://en.wikipedia.org/wiki/East_Roman_army)|長い槍、盾、直剣、弓、矢筒、鎖、脚を覆う衣の組合せ。兵種による差がある|槍柄径3.2、直剣の刃73.2、さやの先まで約73、弓の上下124.4、筒約51。弓と直剣は別置き。軍の支給寸法は不明|
|[武具の概観と参照文献](https://en.wikipedia.org/wiki/Byzantine_army#Armor)、下流域の砦の出土品を扱う `Thraco-Dacica` 1 (2009), pp.125–129 などの二次的な記載|6世紀前半からの小札、6〜7世紀のバルカン半島での出土分布。後代の型を避けた。革だけの胸当ては特に不確実|小札の行間約4.2、重なる縁と紐。鎖は輪の心径1.52、線径0.36。読み取りやすく太め。革の型紙と三段階の配色は造形判断|

## 出所と利用条件

- 兜、衣、顔、金具、刀身、盾の輪郭と合字、関節制御、門、材質の数値、組み立てた GLB は自作。配布コードと合わせて [MIT](LICENSE)。画像、フォント、スキャンデータ、第三者のメッシュの貼り込みはない。
- 館の公開データと対象写真は [Open Access](https://www.metmuseum.org/about-the-met/policies-and-documents/open-access) の CC0 公開対象を目視参照。モザイクそのものは古代の作例。写真は [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/)、概説は [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。閲覧にとどめ、文章・写真・画素・書き写した輪郭の再配布なし。
- [形状と描画の先行実装](https://github.com/clarityframework/bible-props/tree/77e1fed3d2b98ec3a10a8ba947aa7d23cccd22e9/last-night-v1) で自作した面生成、石材、照明、書き出しを調整。先行リポジトリ全体のライセンスを意味しない。
- [GNM Body 4.0](https://huggingface.co/google/gnm-v4) 及び [実装とライセンス](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781) は Apache-2.0。ローカルで関節寸法、骨格、干渉検査のみに使用。人体表面や重み、変換済みのデータを収録しない。読み込みは [MIT の既存実装](https://github.com/proofgauge/morphstage/tree/14677afe2ab5ae0ccdb29ef16806b0a1f77a1689/motion-people-v3) を使用。
- 実行時に使う NumPy、SciPy は BSD 系、Pillow は HPND、Embree 4 は Apache-2.0。動画化に使う外部 FFmpeg の条件はビルドにより異なる。各ソフトのバイナリは含まない。
