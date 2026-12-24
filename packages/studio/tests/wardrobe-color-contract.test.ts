import { describe, expect, it } from 'vitest';
import cases from '../../../tests/fixtures/wardrobe_color_contract.json';
import schema from '../../../schema/scene.schema.json';
import { DEFAULT_SCENE, parseScene } from '../src/contract/scene';
import { textileMaterialParameters } from '../src/wardrobe/fabricReflectance';

const fields = Object.entries(schema.$defs.wardrobe.properties)
  .filter(([, def]) => '$ref' in def && def.$ref === '#/$defs/hexColor')
  .map(([key]) => key);
const textile = (color: string) => textileMaterialParameters('cotton', { roughness: .5, sheen: .3 }, .5, color, true).color;
describe('authored wardrobe palette', () => {
  it.each(cases.valid)('preserves accepted %s and renders finite channels', (color) => {
    const wardrobe = Object.fromEntries(fields.map(k => [k, color]));
    const scene = parseScene({ ...DEFAULT_SCENE, character: { ...DEFAULT_SCENE.character, wardrobe, outfit_color: color },
      characters: [{ wardrobe: { primary: color } }] });
    expect(scene.character.wardrobe).toEqual(wardrobe);
    expect(scene.characters?.[0].wardrobe?.primary).toBe(color);
    const rgb = textile(color);
    expect([rgb.r, rgb.g, rgb.b].every(Number.isFinite)).toBe(true);
  });
  it('three-digit notation expands to the same channels', () => {
    expect(textile('#aBc').toArray()).toEqual(textile('#AABBCC').toArray());
  });
  for (const color of cases.invalid) it('rejects ' + JSON.stringify(color) + ' at every palette entry', () => {
    for (const field of ['outfit_color', ...fields]) {
      const patch = field === 'outfit_color' ? { outfit_color: color } : { wardrobe: { [field]: color } };
      const key = field === 'outfit_color' ? field : 'wardrobe.' + field;
      expect(() => parseScene({ ...DEFAULT_SCENE, character: { ...DEFAULT_SCENE.character, ...patch } })).toThrow('character.' + key);
      expect(() => parseScene({ ...DEFAULT_SCENE, characters: [patch] })).toThrow('characters[0].' + key);
    }
    expect(() => textile(color as string)).toThrow('authoredColor');
  });
});
