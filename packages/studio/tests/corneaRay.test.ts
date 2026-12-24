import { describe, expect, it } from 'vitest';
import { CorneaRayIndex } from '../src/gnm/corneaRay';

function fixture() {
  const center = [.1,-.2,.3];
  const triangles: number[] = [];
  for (const sx of [-1,1]) for (const sy of [-1,1]) for (const sz of [-1,1]) {
    triangles.push(center[0]+sx,center[1],center[2],center[0],center[1]+sy,center[2],center[0],center[1],center[2]+sz);
  }
  const dir: number[] = [];
  for (let k=0;k<256;k++) dir.push(Math.cos(k*.731),Math.sin(k*1.13),Math.cos(k*.37));
  dir.push(1,0,0,1,1,0,-1,-1,-1,0,0,-1,2,3,4);
  return {center,triangles,dir};
}

describe('exact spherical cap ray index', () => {
  it('matches dense rays and analytic octahedron radii', () => {
    const {center,triangles,dir} = fixture();
    const index = new CorneaRayIndex(center,triangles);
    const fast = index.radii(dir);
    const pairs = index.lastCandidatePairs;
    expect(index.lastFallbackRays).toBe(0);
    const dense = index.radii(dir,true);
    for (let i=0;i<fast.length;i++) {
      const [x,y,z] = dir.slice(i*3,i*3+3);
      expect(fast[i]).toBeCloseTo(dense[i],11);
      expect(fast[i]).toBeCloseTo(Math.hypot(x,y,z)/(Math.abs(x)+Math.abs(y)+Math.abs(z)),11);
    }
    expect(pairs).toBeLessThan(index.lastCandidatePairs);
  });

  it('preserves unbounded cap and no-hit fallback', () => {
    const {center,triangles,dir} = fixture();
    const c = center;
    triangles.push(...c,c[0]+.1,c[1]+.2,c[2],c[0]-.1,c[1]-.2,c[2]);
    const index = new CorneaRayIndex(center,triangles);
    const a = index.radii(dir), b = index.radii(dir,true);
    a.forEach((value,i)=>expect(value).toBeCloseTo(b[i],11));
    const single = new CorneaRayIndex(center,triangles.slice(0,9));
    expect(single.radii([1,1,1])[0]).toBe(Infinity);
    expect(single.lastFallbackRays).toBe(1);
    expect(()=>index.radii([0,0,0])).toThrow();
    expect(()=>index.radii([NaN,0,1])).toThrow();
  });
});
