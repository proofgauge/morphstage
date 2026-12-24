import morphSpec from '../../../../schema/morphs.json';
import wardrobeSpec from '../../../../schema/wardrobe.json';
import lookSpec from '../../../../schema/looks.json';

export const MORPH_NAMES = morphSpec.morphs as unknown as readonly [
  'weight',
  'muscle',
  'height',
  'age',
  'gender',
  'shoulder',
  'hip',
  'belly',
  'chest_volume',
  'bust_size',
  'pectoral_definition',
  'ribcage_width',
  'waist_hip_ratio',
  'limb_length',
  'posture_slouch',
  'face_depth',
  'brow_depth',
  'nose_projection',
  'cheek_prominence',
  'jaw_sharpness',
];

export const FACE_RELIEF = ['face_depth', 'brow_depth', 'nose_projection', 'cheek_prominence', 'jaw_sharpness'] as const;
export const TORSO_BIPOLAR = ['chest_volume', 'bust_size', 'pectoral_definition', 'ribcage_width', 'waist_hip_ratio'] as const;

export type MorphName = (typeof MORPH_NAMES)[number];
export type MorphState = Record<MorphName, number>;
export const MORPH_DEFAULTS: MorphState = { ...morphSpec.defaults };

export const OUTFITS = morphSpec.outfits as unknown as readonly string[];
export type OutfitId = (typeof OUTFITS)[number];

export const SKIN_PRESETS = morphSpec.skins as unknown as readonly ['light', 'medium', 'deep'];
export type SkinPreset = (typeof SKIN_PRESETS)[number];
export const SKIN_HEX: Record<SkinPreset, string> = { ...morphSpec.skin_hex };

export const LIGHTING_PRESETS = morphSpec.lighting_presets as unknown as readonly [
  'three_point',
  'dramatic_rim',
  'soft_daylight',
  'studio_highkey',
  'clean_studio',
  'cathedral_glass',
  'caravaggio_candle',
  'golden_hour',
  'rainy_dusk',
  'moonlit_night',
];
export type LightingPreset = (typeof LIGHTING_PRESETS)[number];

export const CLIPS = morphSpec.clips as unknown as readonly string[];
export type ClipId = (typeof CLIPS)[number];

export const LOOKS = lookSpec.looks as unknown as readonly [
  'photoreal',
  'ecorche',
  'sculpture_marble',
  'sculpture_bronze',
  'byzantine_icon',
  'byzantine_mosaic',
  'fresco',
  'stained_glass',
  'sacred',
  'renaissance_sanguine',
  'renaissance_sfumato',
  'baroque',
  'ukiyoe',
  'impressionism',
  'pointillism',
  'watercolor',
  'dessin_graphite',
  'dessin_charcoal',
  'illustration',
];
export type LookId = (typeof LOOKS)[number];
export const MATERIAL_LOOKS = lookSpec.material_looks as unknown as readonly LookId[];

export const LOOK_ERAS: { era: string; eraJa: string; looks: LookId[] }[] = lookSpec.eras.map((item) => ({
  era: item.en,
  eraJa: item.ja,
  looks: item.looks as LookId[],
}));

export const HAIR_STYLES = wardrobeSpec.hair_styles as unknown as readonly string[];
export const BEARD_STYLES = wardrobeSpec.beard_styles as unknown as readonly string[];
export const FABRICS = Object.keys(wardrobeSpec.fabrics);
export const FABRIC_SPECS = wardrobeSpec.fabrics as Record<string, { roughness: number; metalness: number; sheen: number }>;
export const CLASSICAL_DRAPES = wardrobeSpec.classical_drapes as unknown as readonly string[];
export const HEM_TRIM_EXCLUDED_PRESETS = wardrobeSpec.hem_trim_excluded_presets as unknown as readonly string[];
export const UNCLAD_PRESETS = wardrobeSpec.unclad_presets as unknown as readonly string[];
export const METALS = wardrobeSpec.metals as Record<string, string>;
export const ACCESSORIES = wardrobeSpec.accessories as unknown as readonly string[];
export const WARDROBE_DEFAULTS = wardrobeSpec.defaults;
export const PRESET_DEFAULTS = wardrobeSpec.preset_defaults as Record<string, Record<string, unknown>>;

export const HEIGHT_M = morphSpec.height_m;

export const MORPH_LABELS: Record<MorphName, { en: string; ja: string }> = {
  weight: { en: 'Weight / fat', ja: '体重・脂肪' },
  muscle: { en: 'Muscle', ja: '筋肉' },
  height: { en: 'Height', ja: '身長' },
  age: { en: 'Age', ja: '年齢' },
  gender: { en: 'Gender', ja: 'ジェンダー' },
  shoulder: { en: 'Shoulders', ja: '肩幅' },
  hip: { en: 'Hips', ja: 'ヒップ' },
  belly: { en: 'Belly', ja: '腹部' },
  chest_volume: { en: 'Chest volume', ja: '胸郭のボリューム' },
  bust_size: { en: 'Bust size', ja: 'バスト' },
  pectoral_definition: { en: 'Pectoral definition', ja: '大胸筋の彫り' },
  ribcage_width: { en: 'Ribcage width', ja: '胸郭の幅' },
  waist_hip_ratio: { en: 'Waist-to-hip ratio', ja: 'ウエストとヒップの比' },
  limb_length: { en: 'Limb length', ja: '四肢長' },
  posture_slouch: { en: 'Posture', ja: '姿勢' },
  face_depth: { en: 'Facial depth', ja: '顔の彫りの深さ' },
  brow_depth: { en: 'Brow and eye socket', ja: '眉弓と眼窩' },
  nose_projection: { en: 'Nasal bridge', ja: '鼻梁の高さ' },
  cheek_prominence: { en: 'Cheekbone', ja: '頬骨の張り' },
  jaw_sharpness: { en: 'Jawline', ja: '顎の線' },
};

export const OUTFIT_LABELS: Record<string, { en: string; ja: string }> = {
  casual_tee_jeans: { en: 'Casual tee & jeans', ja: 'Tシャツとジーンズ' },
  business_suit: { en: 'Business suit', ja: 'ビジネススーツ' },
  hoodie_joggers: { en: 'Hoodie & joggers', ja: 'パーカーとジョガー' },
  sport_set: { en: 'Sport set', ja: 'スポーツセット' },
  trench_coat: { en: 'Trench coat', ja: 'トレンチコート' },
  minimal_base: { en: 'Minimal base', ja: 'ミニマルベース' },
  overcoat: { en: 'Overcoat', ja: 'オーバーコート' },
  skirt_blouse: { en: 'Skirt & blouse', ja: 'スカートとブラウス' },
  trousers: { en: 'Trousers', ja: 'トラウザーズ' },
  none: { en: 'Unclad figure', ja: '無衣装の人体' },
  anatomical_figure: { en: 'Anatomical figure', ja: '解剖彫刻の人体' },
  egyptian_shendyt: { en: 'Egyptian shendyt', ja: 'エジプトの腰布' },
  roman_tunica: { en: 'Roman tunica', ja: 'ローマのトゥニカ' },
  roman_toga: { en: 'Roman toga', ja: 'ローマのトガ' },
  greek_chiton: { en: 'Greek chiton', ja: 'ギリシアのキトン' },
  greek_himation: { en: 'Greek himation', ja: 'ギリシアのヒマティオン' },
  deity_drape: { en: 'One-shoulder deity drape', ja: '片肩の神像ドレープ' },
  venus_drape: { en: 'Venus hip drape', ja: 'ヴィーナスの腰布' },
  classical_cloak: { en: 'Classical cloak', ja: '古典のマント' },
  renaissance_drape: { en: 'Renaissance silk drape', ja: 'ルネサンスの絹ドレープ' },
};

export const LOOK_LABELS: Record<LookId, { en: string; ja: string }> = {
  photoreal: { en: 'Photoreal', ja: 'フォトリアル' },
  ecorche: { en: 'Écorché', ja: 'エコルシェ' },
  sculpture_marble: { en: 'Marble sculpture', ja: '大理石彫刻' },
  sculpture_bronze: { en: 'Bronze sculpture', ja: 'ブロンズ彫刻' },
  byzantine_icon: { en: 'Byzantine gold icon', ja: 'ビザンティン金地イコン' },
  byzantine_mosaic: { en: 'Byzantine mosaic', ja: 'ビザンティン・モザイク' },
  fresco: { en: 'Church fresco', ja: '教会フレスコ' },
  stained_glass: { en: 'Gothic stained glass', ja: 'ゴシック・ステンドグラス' },
  sacred: { en: 'Sacred painting', ja: '宗教画風' },
  renaissance_sanguine: { en: 'Sanguine chalk', ja: 'サンギーヌ素描' },
  renaissance_sfumato: { en: 'Sfumato', ja: 'スフマート' },
  baroque: { en: 'Baroque oil', ja: 'バロック油彩' },
  ukiyoe: { en: 'Ukiyo-e', ja: '浮世絵' },
  impressionism: { en: 'Impressionism', ja: '印象派' },
  pointillism: { en: 'Pointillism', ja: '点描' },
  watercolor: { en: 'Watercolor', ja: '水彩画風' },
  dessin_graphite: { en: 'Graphite dessin', ja: '石墨デッサン' },
  dessin_charcoal: { en: 'Charcoal dessin', ja: '木炭デッサン' },
  illustration: { en: 'Illustration', ja: 'イラスト風' },
};

export function canonicalLook(value: string | undefined): LookId {
  const aliases = lookSpec.aliases as Record<string, string>;
  const mapped = value ? aliases[value] ?? value : 'photoreal';
  if ((LOOKS as readonly string[]).includes(mapped)) return mapped as LookId;
  return 'photoreal';
}

export function clamp01(value: number): number {
  return Math.min(1, Math.max(0, value));
}

export function normalizeMorphs(input: Partial<MorphState> | undefined): MorphState {
  const next = { ...MORPH_DEFAULTS };
  if (!input) return next;
  for (const name of MORPH_NAMES) {
    const value = input[name];
    if (typeof value === 'number' && Number.isFinite(value)) {
      next[name] = clamp01(value);
    }
  }
  return next;
}

export function zeroMorphs(): MorphState {
  return {
    weight: 0,
    muscle: 0,
    height: 0,
    age: 0,
    gender: 0,
    shoulder: 0,
    hip: 0,
    belly: 0,
    chest_volume: 0.5,
    bust_size: 0.5,
    pectoral_definition: 0.5,
    ribcage_width: 0.5,
    waist_hip_ratio: 0.5,
    limb_length: 0,
    posture_slouch: 0,
    face_depth: 0.5,
    brow_depth: 0.5,
    nose_projection: 0.5,
    cheek_prominence: 0.5,
    jaw_sharpness: 0.5,
  };
}

export function resolveSkinHex(skin: string, customHex?: string): string {
  if (customHex && /^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})$/.test(customHex)) {
    return customHex;
  }
  if (skin === 'light' || skin === 'medium' || skin === 'deep') {
    return SKIN_HEX[skin];
  }
  if (/^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})$/.test(skin)) {
    return skin;
  }
  return SKIN_HEX.medium;
}

export function lerpMorphs(a: MorphState, b: MorphState, t: number): MorphState {
  const next = { ...a };
  const u = clamp01(t);
  for (const name of MORPH_NAMES) {
    next[name] = a[name] + (b[name] - a[name]) * u;
  }
  return next;
}
