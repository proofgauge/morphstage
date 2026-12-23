import * as THREE from 'three';
import { GLTFExporter } from 'three/examples/jsm/exporters/GLTFExporter.js';
import { applyMorphs, loadGnmAsset } from '../gnm/load';
import type { MorphState, OutfitId } from '../humanoid/morphs';

export async function exportCharacterGlb(
  outfit: OutfitId,
  morphs: MorphState,
  outfitColor: string,
  skinHex: string,
): Promise<Blob> {
  const asset = await loadGnmAsset();
  const rest = applyMorphs(asset, morphs, {});
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(rest, 3));
  geometry.setIndex(new THREE.BufferAttribute(asset.parts.skin, 1));
  geometry.computeVertexNormals();
  const mesh = new THREE.Mesh(
    geometry,
    new THREE.MeshStandardMaterial({ color: skinHex, roughness: 0.46, metalness: 0.02 }),
  );
  mesh.name = `gnm_${outfit}`;
  mesh.userData = { outfit, outfitColor, morphs };
  const root = new THREE.Group();
  root.name = 'morphstage_character';
  root.add(mesh);
  const exporter = new GLTFExporter();
  const result = await exporter.parseAsync(root, {
    binary: true,
    includeCustomExtensions: false,
  });
  geometry.dispose();
  (mesh.material as THREE.Material).dispose();
  if (result instanceof ArrayBuffer) {
    return new Blob([result], { type: 'model/gltf-binary' });
  }
  return new Blob([JSON.stringify(result)], { type: 'model/gltf+json' });
}

export function downloadBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
