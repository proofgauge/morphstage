import { expect, it } from 'vitest';
import type { GarmentLayer } from '../src/wardrobe/build';
import { linearBlendSkin } from '../src/gnm/lbs';
import { coupleShellWind } from '../src/wardrobe/collide';
import { materialReference, windOnMaterial } from '../src/wardrobe/sportWaistEase';
import { applyWindGarment } from '../src/weather/fx';

it('reconstructs old material before sampling even when the fit moves an envelope extremum', () => {
  const old = Float32Array.of(.08,.41,-.07, -.36,.89,.15, .12,.97,.1);
  const fitted = old.slice(); fitted[0] += .01; fitted[1] -= .014; fitted[2] += .003;
  const idx = Uint16Array.from([0,1,0,1,0,1,0,1,0,1,0,1]);
  const weight = Float32Array.from([.37,.63,0,0,.37,.63,0,0,.37,.63,0,0]);
  const bind = Float32Array.of(0,0,0,.11,.12,.03), joints = Float32Array.of(.12,.01,0,.04,.27,.03);
  const rots = [Float32Array.of(1,0,0,0,1,0,0,0,1), Float32Array.of(0,-1,0,1,0,0,0,0,1)];
  const skin = (p: Float32Array) => linearBlendSkin(p,bind,idx,weight,joints,rots);
  const ref = materialReference(old,fitted,idx,weight)!;
  expect(Array.from(ref.rows)).toEqual([0]);
  const source = skin(old), skinned = skin(fitted), copy = skinned.slice();
  const blow = (p: Float32Array) => applyWindGarment(p,[.8,.02,.45],.36,.3,1);
  const {posed,delta} = windOnMaterial(ref,skinned,bind,joints,rots,p => {expect(p).toEqual(source); return blow(p);});
  const expected = blow(source);
  expect(posed.slice(3)).toEqual(expected.slice(3));
  expect(delta).toEqual(Float64Array.from(expected,(v,i)=>v-source[i]));
  for (let i=0;i<3;i++) expect(posed[i]).toBe(Math.fround(skinned[i]+delta[i]));
  expect(skinned).toEqual(copy); expect(materialReference(old,old.slice(),idx,weight)).toBeUndefined();
});

it('carries the original double displacement, not the rounded fitted coordinate difference', () => {
  const make = (name: string) => ({name, sources:Int32Array.of(0)} as GarmentLayer);
  const inner = {layer:make('bottom'),skinned:Float32Array.of(.0001,0,0),posed:Float32Array.of(.0001,0,0)};
  const a = Math.fround(.014001), b = Math.fround(.014003001), exact = b-a;
  const fitted = Float32Array.of(.028,0,0), placed = Float32Array.of(fitted[0]+exact,0,0);
  const copy = (delta?: Float64Array) => coupleShellWind([
    {layer:make('top'),skinned:fitted,posed:placed,fitWindDelta:delta},
    {...inner,posed:inner.posed.slice()}
  ])[1].posed[0];
  expect(copy(Float64Array.of(exact,0,0))).toBe(Math.fround(inner.skinned[0]+exact));
  expect(copy()).not.toBe(copy(Float64Array.of(exact,0,0)));
});
