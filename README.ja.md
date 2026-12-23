> **ステータス: 開発途中 / 実験段階（試用・実運用向けではありません）**

設計と引き継ぎメモ: [DESIGN_HANDOFF.md](DESIGN_HANDOFF.md)

# morphstage

パラメトリックな 3D 人体 / キャラクター制御と、コード駆動のフォトリアル映像・ゲームアセット制作のためのリポジトリです。

ブランドは **proofgauge**。ライセンスは **MIT**。商用利用を前提とし、SMPL / SMPL-X および MakeHuman / MPFB2 の GPL コードは使いません。

English: [README.md](README.md)

## 構成

同じ JSON（`morphstage.scene.v1`）が次の両方を駆動します。

1. **Web 3D Studio**（`packages/studio`）— GNM Body のモーフ、腰・胸椎・骨盤・左右の膝、跛行と杖歩行、無衣装の解剖人体と古典ドレープを含む衣装、教会美術を含む画風、カメラ、照明、風、雨、タイムライン、JSON 入出力、GLB 書き出し
2. **Blender ヘッドレスレンダラ**（`blender/morphstage_render.py`）— 同じ GNM キャラクターによる Cycles CPU の連番 PNG / MP4、GLB / FBX

人体メッシュは Google GNM Body（Apache-2.0）です。pickle を使わずに書き出します。衣装・髪・杖・ステッキはモーフ後のバインドメッシュ上で生成し、解剖学リグでスキニングします。

## クイックスタート

```bash
python3 tools/export_gnm.py
npm --prefix packages/studio install
npm --prefix packages/studio run dev

python3 tools/bake_assets.py --out assets/baked
blender -b -P blender/morphstage_render.py -- presets/studio_turntable.json --out out/turntable
blender -b -P blender/morphstage_render.py -- presets/church_fresco.json --out out/fresco --look fresco
```

## モーフ・姿勢・歩行

`weight`, `muscle`, `height`, `age`, `gender`, `shoulder`, `hip`, `belly`, `chest_volume`, `bust_size`, `pectoral_definition`, `ribcage_width`, `waist_hip_ratio`, `limb_length`, `posture_slouch`, `face_depth`, `brow_depth`, `nose_projection`, `cheek_prominence`, `jaw_sharpness`

胸と胴のスライダーは `0.5` を基準にした双方向で、男性像にも女性像にも使えます。

照明は太陽の方位・高度・色温度に加え、月明かりの夜、露出、暗部の持ち上げ、キー対フィル比を扱います。夜でも顔と解剖が黒く潰れないよう、フィルムのトウで自然に持ち上げます。

姿勢: `lumbar_bend`, `thoracic_stoop`, `pelvic_tilt`, `knee_flex_l`, `knee_flex_r`

歩行: `limp_side`, `limp_bias`, `hip_drop`, `stride_compensation`, `cane_hand`

クリップには日常動作、睡眠と起き上がり、祈りのバリエーション、`walk_cane`、`limp` があります。舞台演出では人物を隠して影だけを残すモードと、逆光シルエットを選べます。詳細は [docs/parameters.md](docs/parameters.md) を参照してください。

## 画風

フォトリアル、エコルシェ、大理石、ブロンズ、ビザンティン金地イコン、モザイク、教会フレスコ、ゴシック・ステンドグラス、サンギーヌ、スフマート、バロックのテネブリスム、浮世絵、印象派、点描、水彩、石墨・木炭デッサン、現代イラスト。

各プリセットは実作品の顔料、調子、筆致、支持体の画法に合わせています。詳細は [docs/looks.md](docs/looks.md) を参照してください。

## ライセンス

MIT。GNM Body は Apache-2.0。第三者表示は [NOTICE](NOTICE)、[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)、[docs/licenses.md](docs/licenses.md) にあります。
