import { describe, expect, it } from 'vitest';

import businessPortrait from '../../../presets/business_portrait.json';
import { parseScene } from '../src/contract/scene';
import type { GnmAsset } from '../src/gnm/load';
import { buildWardrobe, resolveWardrobe } from '../src/wardrobe/build';

// Two triangles at calf/thigh heights; a contract probe only, not real anatomy.
function hemProbe(): GnmAsset {
  const positions = Float32Array.from([
    0.08, 0.20, 0.04, 0.13, 0.20, 0.04, 0.10, 0.23, 0.04,
    0.08, 0.60, 0.04, 0.13, 0.60, 0.04, 0.10, 0.63, 0.04,
  ]);
  const normals = Float32Array.from([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1]);
  const skinWeight = new Float32Array(24);
  for (let i = 0; i < 6; i++) skinWeight[i * 4] = 1;
  return {
    manifest: {
      schema: 'fixture', vertexCount: 6, triangleCount: 2, jointCount: 10,
      jointNames: ['hips', 'spine_3', 'left_shoulder', 'left_arm', 'left_elbow', 'left_hand', 'right_shoulder', 'right_arm', 'right_elbow', 'right_hand'],
      morphs: [], correctives: [], anatomy: [], chunks: {}, parts: {},
    },
    positions, normals, uvs: new Float32Array(12),
    indices: Uint32Array.from([0, 1, 2, 3, 4, 5]),
    skinIndex: new Uint16Array(24), skinWeight,
    jointBind: Float32Array.from([
      0, 1, 0, 0, 1.3, 0, .16, 1.3, 0, .25, 1.3, 0, .55, 1.3, 0, .85, 1.3, 0,
      -.16, 1.3, 0, -.25, 1.3, 0, -.55, 1.3, 0, -.85, 1.3, 0,
    ]), jointParent: new Int16Array(10).fill(-1),
    morphs: {}, correctives: {}, anatomy: {}, masks: { skin: new Uint8Array(6).fill(1) }, parts: {},
    rig: { rom: {}, scapulohumeral: { onset_deg: 30, ratio: 2 } },
  };
}

describe('business trouser length', () => {
  it('uses the shared default for the actual business portrait preset and adds calf coverage', () => {
    const scene = parseScene(businessPortrait);
    const { outfit, outfit_color, wardrobe } = scene.character;
    expect(outfit).toBe('business_suit');
    expect(wardrobe?.hem_length).toBeUndefined();
    const current = resolveWardrobe(outfit, outfit_color, wardrobe);
    const authoredShort = resolveWardrobe(outfit, outfit_color, { ...wardrobe, hem_length: 0.52 });
    expect(current.hem_length).toBe(0.85);
    expect({ ...current, hem_length: 0.52 }).toEqual(authoredShort);

    const asset = hemProbe();
    const sourceIds = (state: typeof current) =>
      Array.from(buildWardrobe(asset, asset.positions, state).find(layer => layer.name === 'bottom')?.sources ?? []);
    expect(sourceIds(authoredShort)).toEqual([3, 4, 5]);
    expect(sourceIds(current)).toEqual([0, 1, 2, 3, 4, 5]);
  });

  it.each([0, 0.52, 1])('preserves an explicitly authored hem length %s', value => {
    const scene = parseScene(businessPortrait);
    scene.character.wardrobe = { hem_length: value };
    const roundTrip = parseScene(JSON.parse(JSON.stringify(scene)));
    expect(resolveWardrobe(roundTrip.character.outfit, roundTrip.character.outfit_color, roundTrip.character.wardrobe).hem_length).toBe(value);
  });

  it('does not change the shared hem defaults of other outfits', () => {
    for (const [outfit, expected] of Object.entries({
      none: 0, anatomical_figure: 0, minimal_base: 0.18, casual_tee_jeans: 0.42,
      hoodie_joggers: 0.48, sport_set: 0.28, trench_coat: 0.82, overcoat: 0.88,
      skirt_blouse: 0.62, trousers: 0.95, egyptian_shendyt: 0.48, roman_tunica: 0.7,
      roman_toga: 0.92, greek_chiton: 0.88, greek_himation: 0.9, deity_drape: 0.9,
      venus_drape: 0.78, classical_cloak: 0.86, renaissance_drape: 0.94,
    })) {
      expect(resolveWardrobe(outfit, '').hem_length, outfit).toBe(expected);
    }
  });
});
