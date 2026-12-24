import { describe, expect, it } from 'vitest';

import { DEFAULT_SCENE, parseScene, type SceneDocument } from '../src/contract/scene';

const fresh = (): SceneDocument => structuredClone(DEFAULT_SCENE);

describe('scene import round-trip', () => {
  it('preserves schema-supported primary placement, id and pose keys for export', () => {
    const input = fresh();
    input.character.id = 'figure-1';
    input.character.placement = { x: 1.25, z: -0.5, yaw_deg: 30 };
    input.animation.pose_keys = [
      { t: 0, root: [0, 0, 0], support: 'both', joints: { left_knee: { flex: 0 } } },
      { t: 1.5, root: [0.1, 0, 0], support: 'left', joints: { left_knee: { flex: 35 } } },
    ];
    const parsed = parseScene(input);
    const roundTrip = parseScene(JSON.parse(JSON.stringify(parsed)));
    expect(roundTrip.character.id).toBe(input.character.id);
    expect(roundTrip.character.placement).toEqual(input.character.placement);
    expect(roundTrip.animation.pose_keys).toEqual(input.animation.pose_keys);
    expect(roundTrip.camera.move).toEqual(input.camera.move);
    expect(roundTrip.animation.clip).toBe(input.animation.clip);
  });

  it('keeps valid authored camera keys and default duration/FPS', () => {
    const input = fresh();
    input.camera.move = [{ t: 0, orbit_deg: 378, elevation_deg: -20, distance: 1.2 }];
    const parsed = parseScene(input);
    expect(parsed.camera.move).toEqual(input.camera.move);
    expect(parsed.animation.duration).toBe(4);
    expect(parsed.animation.fps).toBe(24);
  });

  it.each([0, 121, 24.5, Infinity, NaN, '24'])('rejects invalid FPS %s', (value) => {
    const input = fresh();
    expect(() => parseScene({ ...input, animation: { ...input.animation, fps: value } })).toThrow('animation.fps');
  });

  it.each([0, 120.01, Infinity, NaN])('rejects invalid duration %s', (value) => {
    const input = fresh();
    expect(() => parseScene({ ...input, animation: { ...input.animation, duration: value } })).toThrow('animation.duration');
  });

  it.each([Infinity, NaN, 0, 7681, 1080.5])('rejects invalid render width %s', (value) => {
    const input = fresh();
    expect(() => parseScene({ ...input, render: { ...input.render, width: value } })).toThrow('render.width');
  });

  it.each([
    ['t', -0.1], ['t', Infinity], ['orbit_deg', NaN], ['elevation_deg', 81],
    ['distance', 0.1], ['distance', Infinity],
  ])('rejects invalid camera key field %s', (field, value) => {
    const input = fresh();
    const key = { ...input.camera.move[0], [field]: value };
    expect(() => parseScene({ ...input, camera: { ...input.camera, move: [key] } })).toThrow('camera.move[0]');
  });

  it('rejects overflowed JSON numbers before constructing a scene', () => {
    const raw = JSON.stringify(fresh()).replace('"fps":24', '"fps":1e999');
    expect(() => parseScene(JSON.parse(raw))).toThrow('animation.fps');
  });

  it('rejects a non-finite morph-key timestamp', () => {
    const input = fresh();
    input.animation.morph_keys = [{ t: Infinity, morphs: input.character.morphs }];
    expect(() => parseScene(input)).toThrow('animation.morph_keys[0].t');
  });
});


describe('experimental scalp grooming controls',()=>{
  it('preserves legacy defaults and round-trips explicit native lengths, density and cast overrides',()=>{
    const d=fresh();
    d.render.engine='cycles';d.render.format='png_seq';
    d.character={...d.character,hair_detail:'native_strands',hair_present:true,hair_length_m:.10,hair_density:.5};
    d.characters=[{...d.character,id:'native'},{...d.character,id:'legacy',hair_detail:'legacy',hair_length_m:undefined},{...d.character,id:'off',hair_present:false}];
    const parsed=parseScene(JSON.parse(JSON.stringify(d)));
    expect(parsed.character.hair_length_m).toBe(.10);
    expect(parsed.characters?.[0].hair_density).toBe(.5);
    expect(parsed.characters?.[1].hair_length_m).toBeUndefined();
    expect(parsed.characters?.[2].hair_present).toBe(false);
    expect(parseScene(fresh()).character.hair_detail).toBeUndefined();
  });
  it('does not silently accept length without native detail or unsupported native formats',()=>{
    const d=fresh();d.character.hair_length_m=.1;
    expect(()=>parseScene(d)).toThrow('requires native_strands');
    d.character.hair_detail='native_strands';d.render.engine='eevee';
    expect(()=>parseScene(d)).toThrow('offline Cycles');
    d.render.engine='cycles';d.render.format='glb';
    expect(()=>parseScene(d)).toThrow('offline Cycles');
    d.character.hair_present=false;
    expect(parseScene(d).character.hair_present).toBe(false);
  });
});
