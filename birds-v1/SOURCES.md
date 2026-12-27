# 飛行の根拠と設計値

本文の数値を読み、運動は新たに式で組んだ。写真、図版、追跡記録、論文の文章は作品にもデータにも入れていない。翼端は風を受けて曲がる。長さを固定する範囲は肩・肘・手首・手の先を結ぶ3本。

## 公開研究で確認した量

|資料と掲載ページ|使った量|範囲と条件|
|--|--|--|
|[The role of wingbeat frequency and amplitude in flight power](https://doi.org/10.1098/rsif.2022.0168)、[本文の表](https://pmc.ncbi.nlm.nih.gov/articles/PMC9403799/)|鳩の野外標本の質量456 g、翼開長0.647 m、翼面積0.064 m²。風洞では6.7 ± 0.4 Hz（147周期）、野外では5.2 ± 0.5 Hz|CC BY 4.0。鳩は風洞の平均を採用。飛び方により異なる|
|[Characterization of Wing Kinematics by Decoupling Joint Movement in the Pigeon](https://doi.org/10.3390/biomimetics9090555)、[3.1節](https://pmc.ncbi.nlm.nih.gov/articles/PMC12068018/)|連続羽ばたきで腕側の上端65.25°、下端−17.33°。手側の上端67.94°、下端−81.24°。翼の付け根から先で0.1周期の遅れ|CC BY 4.0。24周期の1個体の値を軸にした近似。厳密な波形や別種の実測値ではない|
|[身体装着型加速度計と飛行の力学](https://doi.org/10.1098/rsif.2013.0404)、[本文の Non-quadrature phase](https://pmc.ncbi.nlm.nih.gov/articles/PMC3758002/)|7 Hz で上下と前後の片振幅を8.5 mmとした計算例|CC BY 3.0。**モデルの値**。上下だけの基準に使用。鳩の実測変位とは区別する|
|[Universal wing- and fin-beat frequency scaling](https://doi.org/10.1371/journal.pone.0303834)、[式6と結果](https://pmc.ncbi.nlm.nih.gov/articles/PMC11152310/)|羽ばたきの目安 f = 0.88 √m / A。m は kg、A は m²|CC BY。鳩以外の基準周波数の推定に使用|
|[Radar micro-Doppler signatures of drones and birds at K-band and W-band](https://doi.org/10.1038/s41598-018-35880-9)、[本文の飛行個体](https://pmc.ncbi.nlm.nih.gov/articles/PMC6255807/)|サバンナワシ（Tawny Eagle）は質量1.84 kg、翼開長1.75 m|CC BY 4.0。大きさの目安。上昇気流では翼を保つ|

## この実装で選んだ値

|識別子|翼開長の基準 m|質量 kg|翼面積 m²|基準 Hz|
|--|--:|--:|--:|--:|
|dove|0.647|0.456|0.064|6.700|
|swallow|0.332|0.019|0.0102|11.892|
|sparrow|0.228|0.029|0.0108|13.876|
|eagle|1.750|1.840|0.363|3.288|
|crow|0.956|0.493|0.127|4.865|
|stork|1.940|3.200|0.470|3.349|

表のうち上で出典を示した量以外は造形用の仮定または推定。翼開長の半分を R とした。実際の外接幅は姿勢、羽弁の幅、遠近で違う。札には各呼び出しの実寸を記載。鳩の翼は片側10枚の初列、13枚の次列、6層の雨覆で構成した。羽ごとの幅と先端、鳥の配色、くちばし、脚、骨の長さ（0.137、0.169、0.119 R）は造形値。

腕側は 23.96 + 41.29 cos φ 度、手側は −6.65 + 74.59 cos(φ − 0.2π) 度を最大の振りとした。種、滑空、折り畳みで振れを減らす。大型種の飛行中は0.65倍。上下の片振幅は 0.0085 × 翼開長 / 0.647 m を基準に、振りの量と足の状態で減らす。位相、風に対して位置を保つ間の体の傾き、鳩の旋回半径3.35 mと速さ4.68 m/s、わしの旋回半径24 mと速さ10.4 m/s、群れの移動8 m/sは設計値。群れには個別の位相と0.90〜1.085倍の速度係数を与えた。

## 素材と比較

|対象|由来と条件|
|--|--|
|鳥、人物の後ろ姿、止まり木、空|このフォルダの手続き生成のみ。外部モデル、写真、羽根のテクスチャなし|
|光線追跡|同じリポジトリの [動物第2版の自作コード](https://github.com/proofgauge/morphstage/blob/997ad7bfeb22d8fc19a9e3d10fc0c673013a89d3/animals-v2/raster.cpp) をこのディレクトリに複製して改変。翼の透過光、羽枝、空を追加。MIT|
|構図と影の比較|美術館の収蔵資料 [1950.400](https://www.clevelandart.org/art/1950.400)、[1981.34](https://www.clevelandart.org/art/1981.34)、[2025.37](https://www.clevelandart.org/art/2025.37)、[1977.31](https://www.clevelandart.org/art/1977.31)。各公開記録で CC0 を確認。目で見比べる用途のみ|

絵の生成サービス、購入素材、既製の羽ばたき記録は使っていない。公開研究のライセンスは論文の条件で、数値以外の研究成果物は取り込んでいない。
