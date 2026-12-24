/** Asset availability is separate from the editable scene document. */
export type GnmReadiness =
  | { phase: 'loading' }
  | { phase: 'ready' }
  | { phase: 'error'; detail: string };

function messageFrom(error: unknown, fallback: string): string {
  return error instanceof Error && error.message ? error.message : fallback;
}

export async function checkGnmReadiness(load: () => Promise<unknown>): Promise<GnmReadiness> {
  try {
    await load();
    return { phase: 'ready' };
  } catch (error) {
    return { phase: 'error', detail: messageFrom(error, 'GNM asset loading failed') };
  }
}

export function gnmReady(state: GnmReadiness): boolean {
  return state.phase === 'ready';
}

/** This browser action is a download request, not proof a file was saved. */
export async function requestBodyGlb(
  state: GnmReadiness,
  create: () => Promise<Blob>,
  download: (blob: Blob, filename: string) => void,
): Promise<string> {
  if (!gnmReady(state)) return 'Static body GLB unavailable until GNM assets are ready';
  try {
    const blob = await create();
    if (blob.type !== 'model/gltf-binary' || blob.size === 0) {
      throw new Error('The exporter did not return a nonempty binary GLB');
    }
    download(blob, 'morphstage_character.glb');
    return 'Static body GLB download requested (body mesh only)';
  } catch (error) {
    return 'Body GLB export failed: ' + messageFrom(error, 'Unknown export error');
  }
}
