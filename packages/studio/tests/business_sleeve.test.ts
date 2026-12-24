import { describe, expect, it } from 'vitest';
import fixture from '../../../tests/fixtures/business_sleeve_pattern.json';
import type { GnmAsset } from '../src/gnm/load';
import { businessTopFaces } from '../src/wardrobe/businessSleeve';
import { buildWardrobe, resolveWardrobe } from '../src/wardrobe/build';

// Shared independent triangles exercise pattern parity, not real anatomy.
function probe(): GnmAsset {
  const positions = Float32Array.from(fixture.positions.flat());
  const count = positions.length / 3;
  const normals = new Float32Array(positions.length);
  const skinIndex = new Uint16Array(count * 4);
  const skinWeight = new Float32Array(count * 4);
  for (let index = 0; index < count; index += 1) {
    normals[index * 3 + 2] = 1;
    skinIndex[index * 4] = fixture.perVertexJoint[index];
    skinWeight[index * 4] = 1;
  }
  return {
    manifest: {
      schema: 'fixture', vertexCount: count, triangleCount: fixture.faces.length,
      jointCount: fixture.jointNames.length, jointNames: fixture.jointNames,
      morphs: [], correctives: [], anatomy: [], chunks: {}, parts: {},
    },
    positions, normals, uvs: new Float32Array(count * 2),
    indices: Uint32Array.from(fixture.faces.flat()), skinIndex, skinWeight,
    jointBind: Float32Array.from(fixture.jointBind.flat()),
    jointParent: new Int16Array(fixture.jointNames.length).fill(-1),
    morphs: {}, correctives: {}, anatomy: {}, masks: { skin: new Uint8Array(count).fill(1) }, parts: {},
    rig: { rom: {}, scapulohumeral: { onset_deg: 30, ratio: 0.33 } },
  };
}

describe('business sleeve fixed source pattern', () => {
  it.each([0, 0.5, 1] as const)('uses the shared expected faces and no dominant hand at sleeve %s', sleeve_length => {
    const asset = probe();
    const expected = fixture.expectedFaceIds[String(sleeve_length) as keyof typeof fixture.expectedFaceIds];
    const mask = businessTopFaces(asset, sleeve_length);
    expect(Array.from(mask).flatMap((selected, index) => selected ? [index] : [])).toEqual(expected);
    const sourceIds = [...new Set(expected.flatMap(index => fixture.faces[index]))].sort((a, b) => a - b);
    const wardrobe = resolveWardrobe('business_suit', '', { sleeve_length, accessories: [] });
    const top = (rest: Float32Array) => buildWardrobe(asset, rest, wardrobe).find(layer => layer.name === 'top')!;
    const neutral = top(asset.positions);
    expect(Array.from(neutral.sources!).sort((a, b) => a - b)).toEqual(sourceIds);
    expect(neutral.indices.length).toBe(expected.length * 3);
    // Deliberately change current surface height: this changes positions,
    // but not the source material pattern or triangle index correspondence.
    const moved = asset.positions.slice();
    for (let index = 1; index < moved.length; index += 3) moved[index] += 0.25;
    const corrected = top(moved);
    expect(corrected.sources).toEqual(neutral.sources);
    expect(corrected.indices).toEqual(neutral.indices);
    expect(corrected.positions).not.toEqual(neutral.positions);
  });
});
