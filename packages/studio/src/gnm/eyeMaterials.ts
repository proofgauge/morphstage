/** Same source face assignment as Blender eye_material_indices. */
export function eyeMaterialGroups(
  indices: Uint32Array, iris: Uint8Array, pupil?: Uint8Array,
): { indices: Uint32Array; counts: [number, number, number] } {
  if (indices.length % 3 || indices.some((index) => index >= iris.length)
      || (pupil && (pupil.length !== iris.length || pupil.some((value, i) => value && !iris[i])))) {
    throw new Error('Invalid GNM eye source material groups.');
  }
  // Keep every original face and winding. Stable material groups make
  // three batches, instead of a draw call at every material boundary.
  const batches: number[][] = [[], [], []];
  for (let i = 0; i < indices.length; i += 3) {
    const a = indices[i]; const b = indices[i + 1]; const c = indices[i + 2];
    const irisCount = Number(Boolean(iris[a])) + Number(Boolean(iris[b])) + Number(Boolean(iris[c]));
    const pupilCount = pupil
      ? Number(Boolean(pupil[a])) + Number(Boolean(pupil[b])) + Number(Boolean(pupil[c])) : 0;
    const material = pupilCount >= 2 ? 2 : irisCount >= 2 ? 1 : 0;
    batches[material].push(a, b, c);
  }
  return {
    indices: new Uint32Array([...batches[0], ...batches[1], ...batches[2]]),
    counts: [batches[0].length, batches[1].length, batches[2].length],
  };
}
