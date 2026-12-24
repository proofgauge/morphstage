> **ステータス: 開発途中 / 実験段階（試用・実運用向けではありません）**

設計と引き継ぎメモ: [DESIGN_HANDOFF.md](DESIGN_HANDOFF.md) · [実物資料と品質基準](docs/reference-quality-gates.md)

# morphstage

パラメトリックな 3D 人体 / キャラクター制御と、コード駆動の映像・ゲームアセット制作のための実験的なリポジトリです。

ブランドは **proofgauge**。コードのライセンスは **MIT**。SMPL / SMPL-X および MakeHuman / MPFB2 の GPL コードは使いません。個別の素材・配布・用途の権利要件は別途確認が必要です。

English: [README.md](README.md)

## 構成

同じ JSON（`morphstage.scene.v1`）が次の両方を駆動します。

1. **Web 3D Studio**（`packages/studio`）— GNM Body のモーフ、腰・胸椎・骨盤・左右の膝、跛行と杖歩行、無衣装の解剖人体と古典ドレープを含む衣装、教会美術を含む画風、カメラ、照明、風、雨、タイムライン、JSON 入出力、静的人体 GLB 書き出し
2. **Blender ヘッドレスレンダラ**（`blender/morphstage_render.py`）— 同じ GNM キャラクターによる Cycles CPU の連番 PNG / MP4、シーンの初期姿勢の GLB / FBX

人体メッシュは Google GNM Body（Apache-2.0）を使う設計です。pickle を使わずに書き出します。衣装・髪・杖・ステッキはモーフ後のバインドメッシュ上で生成し、解剖学リグでスキニングします。配布リポジトリに実体のあるバイナリメッシュは含まれないため、ローカルで生成するまでは人物を描画できません。

## クイックスタート

```bash
python3 tools/export_gnm.py --weights /path/to/gnm_body.npz --license-file /path/to/GNM/LICENSE
npm --prefix packages/studio install
npm --prefix packages/studio run dev

python3 tools/bake_assets.py --out assets/baked
blender -b -P blender/morphstage_render.py -- presets/studio_turntable.json --out out/turntable
blender -b -P blender/morphstage_render.py -- presets/church_fresco.json --out out/fresco --look fresco
```

公式 [google/GNM](https://github.com/google/GNM) の手順で環境を用意し、Python から公式チェックアウトを参照できるようにしてから出力します。Linux/macOS の例は `PYTHONPATH=/path/to/GNM python3 tools/export_gnm.py --weights /path/to/gnm_body.npz --license-file /path/to/GNM/LICENSE`、Windows PowerShell では `$env:PYTHONPATH="C:\path\to\GNM"` の後に `python tools/export_gnm.py --weights C:\\path\\to\\gnm_body.npz --license-file C:\\path\\to\\GNM\\LICENSE` を実行します。公式Body v4のハッシュをローカルで確認し、自動ダウンロードは行いません。[GNM復旧・検査手順](docs/gnm-recovery.md)と[シーン入出力検査](docs/studio-import-fidelity.md)を参照してください。
`assets/gnm/` と `packages/studio/public/gnm/` に作成された `body.bin`・`parts.bin`・`body.json`・`rig.json` を確認してください。
必要なら Studio を再起動・再ビルドし、画面の **Retry GNM load** で再試行できます。

メッシュ読込に失敗してもレシピのパラメータ編集、JSON 入出力はできます。人物プレビューや再生と GLB 出力は必要な素材が揃うまで無効です。ブラウザの **Export body GLB** は現時点では静的なモーフ後の人体メッシュのみをダウンロード要求する機能で、衣装・リグ・アニメーション・舞台全体を含みません。
実際の書き出し先はブラウザ側で確認してください。ランタイムの `gnm_body.glb` はモーフターゲット付きの中立人体メッシュで、glTF のスケルトンは未接続です。ベイクはこの GLB とライセンスのコピーで、姿勢・リグ・衣装・動作を焼き込む処理ではありません。Blender の GLB / FBX は初期姿勢のシーンを書き出します。詳細と残る相互運用検証は [GLB 書き出しの仕様](docs/glb-export.md) を参照してください。

[実物資料の観察と受入条件](docs/studio-quality.md)を参照してください。

## モーフ・姿勢・歩行

`weight`, `muscle`, `height`, `age`, `gender`, `shoulder`, `hip`, `belly`, `chest_volume`, `bust_size`, `pectoral_definition`, `ribcage_width`, `waist_hip_ratio`, `limb_length`, `posture_slouch`, `face_depth`, `brow_depth`, `nose_projection`, `cheek_prominence`, `jaw_sharpness`

胸と胴のスライダーは `0.5` を基準にした双方向で、男性像にも女性像にも使えます。

照明は太陽の方位・高度・色温度に加え、月明かりの夜、露出、暗部の持ち上げ、キー対フィル比を扱います。夜でも顔と解剖が黒く潰れないよう、フィルムのトウで自然に持ち上げます。

姿勢: `lumbar_bend`, `thoracic_stoop`, `pelvic_tilt`, `knee_flex_l`, `knee_flex_r`

歩行: `limp_side`, `limp_bias`, `hip_drop`, `stride_compensation`, `cane_hand`

クリップには日常動作、睡眠と起き上がり、祈りのバリエーション、`walk_cane`、`limp` があります。舞台演出では人物を隠して影だけを残すモードと、逆光シルエットを選べます。詳細は [docs/parameters.md](docs/parameters.md) を参照してください。

## 画風

フォトリアル、エコルシェ、大理石、ブロンズ、ビザンティン金地イコン、モザイク、教会フレスコ、ゴシック・ステンドグラス、サンギーヌ、スフマート、バロックのテネブリスム、浮世絵、印象派、点描、水彩、石墨・木炭デッサン、現代イラスト。

各プリセットは実作品の顔料、調子、筆致、支持体から着想を得た手続き的な近似で、実作品と同等の再現性は未検証です。詳細は [docs/looks.md](docs/looks.md) を参照してください。

## ライセンス

MIT。GNM Body は Apache-2.0。第三者表示は [NOTICE](NOTICE)、[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)、[docs/licenses.md](docs/licenses.md) にあります。
