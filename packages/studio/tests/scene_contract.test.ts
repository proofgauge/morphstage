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
  it.each([12, 0, 180, null, NaN, Infinity, '12'])('explicitly rejects Blender-only finite sun angle in Studio preview: %s', (value) => {
    const input = fresh();
    const original = structuredClone(input);
    expect(() => parseScene({ ...input, lighting: { ...input.lighting, preset: 'soft_daylight',
      sun: { ...input.lighting.sun, angular_diameter_deg: value } } })).toThrow('Studio preview does not support it');
    expect(input).toEqual(original);
  });

  it('retains the existing daylight scene without a false preview angle', () => {
    const input = fresh();
    const parsed = parseScene({ ...input, lighting: { ...input.lighting, preset: 'soft_daylight' } });
    expect(parsed.lighting.sun).not.toHaveProperty('angular_diameter_deg');
  });
});
