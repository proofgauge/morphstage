The code here builds on the MIT-licensed morphstage v5, the tunic cut, triangle tests and CPU studio in the earlier garment studies. See the repository LICENSE.

The posed exterior skin, teeth and eyes were computed with Google GNM Body 4.0. The body surfaces have been modified for proportions, articulation, colour and mesh indexing. They do not include model parameters, weights, the tongue, or the animation data for the tongue. Google GNM is distributed under the [Apache License 2.0](Apache-2.0.txt). Retain this notice and license with the meshes.

- https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781
- https://huggingface.co/google/gnm-v4

## 使用範囲

|由来|条件と使った範囲|
|---|---|
|[本体](https://github.com/proofgauge/morphstage/tree/b33712c8facedd6fec6c865a086f899a95612d4a)、[先行の裁断とポーズ](https://github.com/proofgauge/morphstage/tree/7636aaf1ff18739da8ac6cb5ecc2749da1a54927)、[交差検査と表示](https://github.com/proofgauge/morphstage/tree/24ceb7374f07c72cd2e821e694d6f3d5b89c82cc)|MIT、リポジトリの LICENSE を保持。座標系、人体読み込み、上衣の網目、三角面検査、CPU 描画と出力処理を変更して使用|
|上記公式 GNM Body 4.0|Apache-2.0。既存の共通素体をポーズ・体形・色・可視面について加工。重みの SHA-256 は 262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353。学習済み重み・未加工の素材パックは同梱しない|
|服、付属品、髪、布の画像、光|全て数式とコードで生成。別の画像、衣服モデル、ロゴ、外部テクスチャを取り込んでいない|
|[布の比較実験、図14](https://doi.org/10.1145/1964921.1964966)|ACM 著作権表示あり。実物のたわみの大小を目視で比較しただけ。図・数値データ・画素の転用なし|
|[Cleveland Museum of Art](https://www.clevelandart.org/open-access)、1991.233、1977.99、1981.14、1940.560、1990.120、1987.130|Open Access の CC0 表示を確認した図版。明暗のまとまりの参考。図版・画素の配布なし|
