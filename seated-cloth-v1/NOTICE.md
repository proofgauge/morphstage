The code here builds on the MIT-licensed morphstage v5, the tunic cut, triangle tests and CPU studio in the earlier garment studies. See the repository LICENSE.

The posed exterior skin, teeth and eyes were computed with Google GNM Body 4.0. The body surfaces have been modified for proportions, articulation, colour and mesh indexing. They do not include model parameters, weights, the tongue, or the animation data for the tongue. Google GNM is distributed under the [Apache License 2.0](Apache-2.0.txt). Retain this notice and license with your generated meshes. The motion files here contain garment meshes only.

- https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781
- https://huggingface.co/google/gnm-v4

## 使用範囲

|由来|条件と使った範囲|
|---|---|
|[本体](https://github.com/proofgauge/morphstage/tree/b33712c8facedd6fec6c865a086f899a95612d4a)、[先行の裁断とポーズ](https://github.com/proofgauge/morphstage/tree/7636aaf1ff18739da8ac6cb5ecc2749da1a54927)、[交差検査と表示](https://github.com/proofgauge/morphstage/tree/24ceb7374f07c72cd2e821e694d6f3d5b89c82cc)|MIT、リポジトリの LICENSE を保持。座標系、人体読み込み、上衣の網目、三角面検査、CPU 描画と出力処理を変更して使用|
|上記公式 GNM Body 4.0|Apache-2.0。既存の共通素体をポーズ・体形・色・可視面について加工。重みの SHA-256 は 262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353。学習済み重み・未加工の素材パックは同梱しない|
|服、付属品、髪、布の画像、光|全て数式とコードで生成。別の画像、衣服モデル、ロゴ、外部テクスチャを取り込んでいない|
|[日常着の実装](https://github.com/proofgauge/morphstage/tree/7cda8e7807b1fa1e4487268f40f9b484a9f923c0/clothes-modern-v1)|MIT、人体の読み込み、衣服の裁断、描画、交差判定をこのフォルダ用に変更。本体のライセンスを維持|
|[収蔵品の条件](https://www.clevelandart.org/open-access)、[2009.314](https://www.clevelandart.org/art/2009.314)、[1943.562](https://www.clevelandart.org/art/1943.562)、[1976.91](https://www.clevelandart.org/art/1976.91)|Cleveland Museum of Art、公開 API の各 share_license_status が CC0。座った人の肩、膝から裾への落ち方、座面まわりのたるみを自分の目で見比べた。時代考証の根拠にはせず、画素も使っていない|
