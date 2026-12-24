import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';
import { AssetViewport } from '../src/gnm/AssetViewport';
import { checkGnmReadiness, gnmReady, requestBodyGlb, type GnmReadiness } from '../src/gnm/readiness';

function viewportMarkup(state: GnmReadiness): string {
  return renderToStaticMarkup(createElement(
    AssetViewport,
    { state, onRetry: () => {} },
    createElement('div', { 'data-test-viewport': 'true' }, 'Fixture viewport'),
  ));
}

describe('studio GNM availability', () => {
  it('hides the real viewport subtree until assets have loaded', () => {
    const loading = viewportMarkup({ phase: 'loading' });
    expect(loading).toContain('Loading GNM body assets');
    expect(loading).not.toContain('data-test-viewport');
    expect(loading).toContain('JSON import/export remain editable');
    expect(loading).not.toContain('Retry GNM load');

    const failure = viewportMarkup({ phase: 'error', detail: 'body.bin HTTP 404 <img src=x>' });
    expect(failure).toContain('GNM body assets unavailable');
    expect(failure).toContain('body.bin');
    expect(failure).toContain('parts.bin');
    expect(failure).toContain('tools/export_gnm.py');
    expect(failure).toContain('Retry GNM load');
    expect(failure).toContain('&lt;img');
    expect(failure).not.toContain('<img');
    expect(failure).not.toContain('data-test-viewport');

    const ready = viewportMarkup({ phase: 'ready' });
    expect(ready).toContain('data-test-viewport');
    expect(ready).not.toContain('GNM body assets unavailable');
  });

  it('turns load rejection into an actionable state and permits a later attempt', async () => {
    const loader = vi.fn()
      .mockRejectedValueOnce(new Error('parts.bin is missing'))
      .mockResolvedValueOnce({});
    const failed = await checkGnmReadiness(loader);
    expect(failed).toEqual({ phase: 'error', detail: 'parts.bin is missing' });
    expect(gnmReady(failed)).toBe(false);
    const ready = await checkGnmReadiness(loader);
    expect(ready).toEqual({ phase: 'ready' });
    expect(gnmReady(ready)).toBe(true);
    expect(loader).toHaveBeenCalledTimes(2);
  });

  it('does not create or request a body GLB while assets are loading or unavailable', async () => {
    const create = vi.fn(async () => new Blob(['fixture'], { type: 'model/gltf-binary' }));
    const download = vi.fn();
    for (const state of [{ phase: 'loading' }, { phase: 'error', detail: 'missing' }] as GnmReadiness[]) {
      expect(await requestBodyGlb(state, create, download)).toContain('unavailable');
    }
    expect(create).not.toHaveBeenCalled();
    expect(download).not.toHaveBeenCalled();
  });

  it('reports exporter or download failure without promising a GLB was saved', async () => {
    const ready: GnmReadiness = { phase: 'ready' };
    const download = vi.fn();
    expect(await requestBodyGlb(ready, async () => { throw new Error('decode failed'); }, download))
      .toBe('Body GLB export failed: decode failed');
    expect(download).not.toHaveBeenCalled();
    for (const invalid of [new Blob(['{}'], { type: 'model/gltf+json' }), new Blob([], { type: 'model/gltf-binary' })]) {
      expect(await requestBodyGlb(ready, async () => invalid, download)).toContain('did not return a nonempty binary GLB');
    }
    expect(download).not.toHaveBeenCalled();

    // This Blob is a transport sentinel, not an actual exported or generated human mesh.
    const fixture = new Blob(['fixture'], { type: 'model/gltf-binary' });
    expect(await requestBodyGlb(ready, async () => fixture, () => { throw new Error('download not available'); }))
      .toBe('Body GLB export failed: download not available');
    expect(await requestBodyGlb(ready, async () => fixture, download))
      .toBe('Static body GLB download requested (body mesh only)');
    expect(download).toHaveBeenCalledTimes(1);
    expect(download).toHaveBeenCalledWith(fixture, 'morphstage_character.glb');
  });
});
