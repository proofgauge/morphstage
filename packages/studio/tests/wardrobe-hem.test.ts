import { describe, expect, it } from 'vitest';
import type { GnmAsset } from '../src/gnm/load';
import { buildWardrobe, CLASSICAL_DRAPES, resolveWardrobe } from '../src/wardrobe/build';

// Independent unit-test triangles for the builder, never a substitute
// runtime GNM pack. Real dressed geometry is covered by the Python CI.
function meshFixture(): GnmAsset {
  const positions = new Float32Array([
    -0.05, 1.20, 0.1, 0.05, 1.20, 0.1, 0, 1.30, 0.1,
    0.08, 0.35, 0.1, 0.16, 0.35, 0.1, 0.12, 0.45, 0.1,
    -0.08, 0.35, 0.1, -0.16, 0.35, 0.1, -0.12, 0.45, 0.1,
    0.12, 0.02, 0, 0.18, 0.02, 0, 0.15, 0.03, 0.05,
    -0.12, 0.02, 0, -0.18, 0.02, 0, -0.15, 0.03, 0.05,
    // Additional independent waist samples for the new measured profile.
    -0.16, .93, -.10, .16, .93, -.10, 0, .96, .13,
  ]);
  const vertexCount = positions.length / 3;
  const normals = new Float32Array(positions.length);
  const skinWeight = new Float32Array(vertexCount * 4);
  for (let index = 0; index < vertexCount; index += 1) {
    normals[index * 3 + 2] = 1;
    skinWeight[index * 4] = 1;
  }
  const jointNames = [
    'hips', 'spine_3', 'spine_2', 'left_shoulder', 'left_arm',
    'neck', 'head', 'left_foot', 'right_foot', 'spine_1', 'left_knee', 'right_knee',
  ];
  return {
    manifest: {
      schema: 'unit-test.geometry', vertexCount, triangleCount: vertexCount / 3,
      jointCount: jointNames.length, jointNames,
      morphs: [], correctives: [], anatomy: [], chunks: {}, parts: {},
    },
    positions,
    normals,
    uvs: new Float32Array(vertexCount * 2),
    indices: Uint32Array.from({ length: vertexCount }, (_, index) => index),
    skinIndex: new Uint16Array(vertexCount * 4),
    skinWeight,
    jointBind: new Float32Array([
      0, .95, 0, 0, 1.30, 0, 0, 1.18, 0, .15, 1.42, 0, .22, 1.35, 0,
      0, 1.48, 0, 0, 1.62, 0, .15, .06, 0, -.15, .06, 0,
      0, 1.02, 0, .12, .45, 0, -.12, .45, 0,
    ]),
    jointParent: new Int16Array(jointNames.length).fill(-1),
    morphs: {}, correctives: {}, anatomy: {}, masks: { skin: new Uint8Array(vertexCount).fill(1) },
    parts: {},
    rig: { rom: {}, scapulohumeral: { onset_deg: 0, ratio: 0 } },
  };
}

describe('shared hem trim policy in Studio wardrobe construction', () => {
  it('omits the unattached chiton ring while retaining fabric, accessories and safety fold', () => {
    const fixture = meshFixture();
    const classical = buildWardrobe(fixture, fixture.positions, resolveWardrobe('greek_chiton', '#efe6d4'));
    const safe = buildWardrobe(fixture, fixture.positions, resolveWardrobe('greek_chiton', '#efe6d4', {
      modesty_mode: 'youtube_safe',
    }));
    for (const layers of [classical, safe]) {
      const names = layers.map((layer) => layer.name);
      expect(names).not.toContain('hem_trim');
      expect(names).toEqual(expect.arrayContaining(['chiton', 'belt', 'sandals_left_foot', 'sandals_right_foot']));
      const cloth = layers.find((layer) => layer.name === 'chiton');
      expect(cloth?.indices.length).toBeGreaterThan(0);
      expect(cloth?.sources?.length).toBeGreaterThan(0);
      const lower = layers.find(layer => layer.name === 'chiton_lower');
      expect(lower?.indices.length).toBeGreaterThan(0);
      expect(lower?.sources).toBeUndefined();
    }
    expect(classical.map((layer) => layer.name)).not.toContain('chiton_fold');
    const fold = safe.find((layer) => layer.name === 'chiton_fold');
    expect(fold?.indices.length).toBeGreaterThan(0);
    expect(safe.find((layer) => layer.name === 'chiton')).toEqual(classical.find((layer) => layer.name === 'chiton'));
  });

  it.each(['classical', 'youtube_safe'] as const)(
    'preserves every other classical preset hem ring in %s mode',
    (modesty_mode) => {
      const fixture = meshFixture();
      const presets = CLASSICAL_DRAPES.filter((preset) => preset !== 'greek_chiton');
      expect(presets).toHaveLength(8);
      for (const preset of presets) {
        const layers = buildWardrobe(fixture, fixture.positions, resolveWardrobe(preset, '#efe6d4', {
          modesty_mode, accessories: [],
        }));
        const trim = layers.filter((layer) => layer.name === 'hem_trim');
        expect(trim, preset).toHaveLength(1);
        expect(trim[0].indices.length, preset).toBeGreaterThan(0);
      }
    },
  );
});
