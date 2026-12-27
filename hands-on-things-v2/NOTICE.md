# 出どころと許し

|区分|出どころと条件|使った範囲|
|---|---|---|
|運動、布、床、衣服、人形、物、色、模様|自作コード、MIT。本文は LICENSE|座標と比較用画像を生成。外部の動画・画像・動作記録の取り込みなし|
|従来版と描画・関節処理|[v1](https://github.com/proofgauge/morphstage/tree/974f5e72ddbbd7d423a5da24662a4ff1c0d97804/hands-on-things-v1) とその資料表にある同系統のコード、MIT|比較に使用。描画と骨の処理を変更。旧版の動作は別プロセスで読み込む|
|関節の仕様|[GNM Body 4.0](https://huggingface.co/google/gnm-v4)、[Apache 2.0](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/LICENSE) 、本文は Apache-2.0.txt|v1 の skeleton.json の関節名、基準位置と親。頂点・学習済み重みは含めない|
|座り姿の目視参照|[CMA 2009.314](https://www.clevelandart.org/art/2009.314)、[1943.562](https://www.clevelandart.org/art/1943.562)、[Open Access](https://www.clevelandart.org/open-access) CC0|布と膝、腕の位置を見比べた。絵は配布物に含めていない|
