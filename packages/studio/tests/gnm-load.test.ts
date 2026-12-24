import { afterEach, describe, expect, it, vi } from 'vitest';
import manifest from '../public/gnm/body.json';
import rig from '../public/gnm/rig.json';
import { loadGnmAsset } from '../src/gnm/load';

function response(path: string, bodyStatus = 200, bodyHTML = false, badChunk = false): Response {
  if (path === '/gnm/body.json') {
    const data = structuredClone(manifest);
    if (badChunk) data.chunks.positions.offset = -4;
    return new Response(JSON.stringify(data), { headers: { 'Content-Type': 'application/json' } });
  }
  if (path === '/gnm/rig.json') {
    return new Response(JSON.stringify(rig), { headers: { 'Content-Type': 'application/json' } });
  }
  if (path === '/gnm/body.bin' && bodyHTML) {
    return new Response('<html>development-server fallback</html>', {
      headers: { 'Content-Type': 'text/html' },
    });
  }
  // Deliberately truncated parser input, never a replacement GNM mesh.
  return new Response(new Uint8Array(1), { status: path === '/gnm/body.bin' ? bodyStatus : 200 });
}

afterEach(() => vi.unstubAllGlobals());

describe('GNM runtime asset loading', () => {
  it('reports missing binaries, rejects redirects, and retries failed cached loads', async () => {
    let status = 404;
    const fetchMock = vi.fn(async (path: string, options: RequestInit) => {
      expect(path).toMatch(/^\/gnm\/(body\.json|body\.bin|parts\.bin|rig\.json)$/);
      expect(options.redirect).toBe('error');
      return response(path, status);
    });
    vi.stubGlobal('fetch', fetchMock);
    const first = loadGnmAsset();
    expect(loadGnmAsset()).toBe(first);
    await expect(first).rejects.toThrow(/GNM runtime file unavailable: \/gnm\/body.bin/);
    expect(fetchMock).toHaveBeenCalledTimes(4);

    status = 200;
    const second = loadGnmAsset();
    expect(second).not.toBe(first);
    await expect(second).rejects.toThrow(/Invalid or incomplete GNM runtime pack/);
    expect(fetchMock).toHaveBeenCalledTimes(8);
  });

  it('rejects a development server HTML response for a binary file', async () => {
    vi.stubGlobal('fetch', vi.fn(async (path: string) => response(path, 200, true)));
    await expect(loadGnmAsset()).rejects.toThrow(/GNM runtime file unavailable: \/gnm\/body.bin/);
  });

  it('rejects invalid chunk offsets instead of slicing silently', async () => {
    vi.stubGlobal('fetch', vi.fn(async (path: string) => response(path, 200, false, true)));
    await expect(loadGnmAsset()).rejects.toThrow(/Invalid or incomplete GNM runtime pack/);
  });
});
