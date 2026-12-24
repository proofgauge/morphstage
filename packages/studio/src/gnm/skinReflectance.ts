// Regional optics in Blender use neutral-source attributes; this is the
// uniform preview equivalent of the measured cheek proxy, not a measured map.
// Weyrich et al. SIGGRAPH 2006 Fig.15; matched Beckmann/GGX half-width.
const DRY_ROUGHNESS = 0.58861322168558;
const SKIN_IOR = 1.38;
const SPECULAR_INTENSITY = 4 * 0.234;

export function skinSurface(wetness: number) {
  if (!Number.isFinite(wetness)) throw new Error('Skin wetness must be finite');
  const w = Math.min(1, Math.max(0, wetness));
  return {
    roughness: DRY_ROUGHNESS * (1 - 0.25 * w),
    ior: SKIN_IOR,
    specularIntensity: SPECULAR_INTENSITY,
    clearcoat: 0.8 * w,
    clearcoatRoughness: 0.18,
  };
}
