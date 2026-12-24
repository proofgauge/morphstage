import { describe, expect, it } from 'vitest';

import type { GnmAsset } from '../src/gnm/load';
import { buildWardrobe, resolveWardrobe } from '../src/wardrobe/build';

// All six triangles occupy exactly the same small patch at thigh height.
// Only the rig source influences and the last triangle's skin flag differ.
function sameHeightProbe(): GnmAsset {
  const jointNames = ['hips', 'spine_3', 'left_arm', 'right_arm', 'left_hand', 'right_hand', 'right_elbow', 'left_hand_index_1', 'left_leg', 'left_elbow', 'left_shoulder', 'right_shoulder'];
  const influences: [number, number][][] = [
    [[8, 1]],                      // left leg
    [[5, 1]],                      // right hand
    [[6, 0.3], [7, 0.3], [0, 0.4]], // upper sum 0.6, no single dominant joint
    [[7, 0.5], [0, 0.5]],           // upper/hips tie
    [[0, 0.75], [3, 0.25]],         // pelvis-dominated
    [[8, 1]],                        // not a complete skin triangle
  ];
  const vertexCount = influences.length * 3;
  const positions = new Float32Array(vertexCount * 3);
  const normals = new Float32Array(vertexCount * 3);
  const skinIndex = new Uint16Array(vertexCount * 4);
  const skinWeight = new Float32Array(vertexCount * 4);
  const skin = new Uint8Array(vertexCount).fill(1);
  const triangle = [0.08, 0.60, 0.04, 0.13, 0.60, 0.04, 0.10, 0.63, 0.04];
  for (let face = 0; face < influences.length; face += 1) {
    positions.set(triangle, face * 9);
    for (let corner = 0; corner < 3; corner += 1) {
      const vertex = face * 3 + corner;
      normals[vertex * 3 + 2] = 1;
      influences[face].forEach(([joint, weight], i) => {
        skinIndex[vertex * 4 + i] = joint;
        skinWeight[vertex * 4 + i] = weight;
      });
    }
  }
  skin[vertexCount - 1] = 0;
  const jointBind = new Float32Array(jointNames.length * 3);
  jointBind[1] = 1;
  jointBind[4] = 1.3;
  for (const [id, p] of [[2,[.18,1.45,0]], [9,[.43,1.31,0]], [4,[.68,1.17,0]], [3,[-.18,1.45,0]], [6,[-.43,1.31,0]], [5,[-.68,1.17,0]], [10,[.12,1.45,0]], [11,[-.12,1.45,0]]] as [number,number[]][]) jointBind.set(p, id*3);
  return {
    manifest: {
      schema: 'fixture', vertexCount, triangleCount: influences.length, jointCount: jointNames.length,
      jointNames, morphs: [], correctives: [], anatomy: [], chunks: {}, parts: {},
    },
    positions, normals, uvs: new Float32Array(vertexCount * 2),
    indices: Uint32Array.from({ length: vertexCount }, (_, i) => i),
    skinIndex, skinWeight, jointBind, jointParent: new Int16Array(jointNames.length).fill(-1),
    morphs: {}, correctives: {}, anatomy: {}, masks: { skin }, parts: {},
    rig: { rom: {}, scapulohumeral: { onset_deg: 30, ratio: 2 } },
  };
}

describe('business trouser source isolation', () => {
  it('distinguishes same-height leg, hand, mixed influences, and pelvis sources without changing the source mask', () => {
    const asset = sameHeightProbe();
    const originalSkin = asset.masks.skin.slice();
    const sources = (outfit: string) =>
      Array.from(buildWardrobe(asset, asset.positions, resolveWardrobe(outfit, '')).find(layer => layer.name === 'bottom')?.sources ?? []);
    expect(sources('business_suit')).toEqual([0, 1, 2, 12, 13, 14]);
    // Narrow scope: other outfits retain their existing selector.
    expect(sources('casual_tee_jeans')).toEqual(Array.from({ length: 15 }, (_, i) => i));
    expect(asset.masks.skin).toEqual(originalSkin);
  });
});
