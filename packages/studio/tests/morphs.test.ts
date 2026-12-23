import { describe, expect, it } from 'vitest';

class TestImageData {
  data: Uint8ClampedArray;
  width: number;
  height: number;
  constructor(width: number, height: number) {
    this.width = width;
    this.height = height;
    this.data = new Uint8ClampedArray(width * height * 4);
  }
}

if (typeof ImageData === 'undefined') {
  (globalThis as { ImageData: typeof TestImageData }).ImageData = TestImageData;
}
import { parseScene } from '../src/contract/scene';
import { LOOKS, MORPH_NAMES, OUTFITS, zeroMorphs } from '../src/humanoid/morphs';
import { applyPosture, evaluateAnimation, evaluateClip } from '../src/motion/engine';
import { lookNeedsOverlay, stylizeImage } from '../src/looks/stylize';
import studioTurntable from '../../../presets/studio_turntable.json';
import moonlitNight from '../../../presets/moonlit_night.json';
import sleepSupine from '../../../presets/sleep_supine.json';
import shadowOnly from '../../../presets/shadow_only.json';
import silhouette from '../../../presets/backlit_silhouette.json';
import { resolveWardrobe } from '../src/wardrobe/build';
import anatomicalFigure from '../../../presets/anatomical_figure.json';
import venusDrape from '../../../presets/venus_drape.json';
import { lookHeight } from '../src/motion/orient';
import { locomotionTravel } from '../src/motion/engine';
import { lightingForPreset, sunPosition } from '../src/lighting/rig';
import { applyLife, blinkAmount } from '../src/motion/life';
import elderlyCane from '../../../presets/elderly_cane_walk.json';
import limpGait from '../../../presets/limp_gait.json';
import churchFresco from '../../../presets/church_fresco.json';
import byzantineIcon from '../../../presets/byzantine_icon.json';
import stainedGlass from '../../../presets/stained_glass.json';

describe('morphstage studio contract', () => {
  it('parses the studio turntable preset', () => {
    const scene = parseScene(studioTurntable);
    expect(scene.schema).toBe('morphstage.scene.v1');
    expect(scene.character.outfit).toBe('casual_tee_jeans');
    expect(zeroMorphs().weight).toBe(0);
    expect(MORPH_NAMES).toHaveLength(20);
    expect(MORPH_NAMES).toContain('face_depth');
    expect(MORPH_NAMES).toContain('chest_volume');
    expect(MORPH_NAMES).toContain('bust_size');
    expect(MORPH_NAMES).toContain('pectoral_definition');
    expect(MORPH_NAMES).toContain('ribcage_width');
    expect(MORPH_NAMES).toContain('waist_hip_ratio');
    expect(zeroMorphs().chest_volume).toBe(0.5);
    expect(zeroMorphs().waist_hip_ratio).toBe(0.5);
    expect(scene.lighting.preset).toBe('three_point');
    expect(scene.lighting.shadow_lift).toBeGreaterThan(0);
    expect(OUTFITS).toContain('egyptian_shendyt');
    expect(OUTFITS).toContain('none');
    expect(OUTFITS).toContain('anatomical_figure');
    expect(OUTFITS).toContain('venus_drape');
    expect(OUTFITS).toContain('deity_drape');
    expect(parseScene(anatomicalFigure).character.outfit).toBe('anatomical_figure');
    const venus = parseScene(venusDrape);
    expect(venus.character.outfit).toBe('venus_drape');
    expect(resolveWardrobe(venus.character.outfit, venus.character.outfit_color, venus.character.wardrobe).modesty_mode).toBe('classical');
    expect(resolveWardrobe('venus_drape', '#efe6d4', { safe_mode: 'youtube_safe', fold_depth: 0.91 }).modesty_mode).toBe('youtube_safe');
    expect(resolveWardrobe('none', '#e6e1d6', { accessories: ['belt'] }).accessories).toEqual([]);
  });

  it('parses posture, cane gait, and church looks', () => {
    const cane = parseScene(elderlyCane);
    expect(cane.animation.clip).toBe('walk_cane');
    expect(cane.character.posture?.lumbar_bend).toBeGreaterThan(0.3);
    expect(cane.character.gait?.cane_hand).toBe('left');
    const limp = parseScene(limpGait);
    expect(limp.animation.clip).toBe('limp');
    expect(limp.character.gait?.limp_side).toBe('right');
    const fresco = parseScene(churchFresco);
    expect(fresco.look).toBe('fresco');
    expect(parseScene(byzantineIcon).look).toBe('byzantine_icon');
    expect(parseScene(stainedGlass).look).toBe('stained_glass');
    expect(LOOKS).toContain('byzantine_icon');
    expect(LOOKS).toContain('stained_glass');
    const moon = parseScene(moonlitNight);
    expect(moon.lighting.preset).toBe('moonlit_night');
    expect(moon.lighting.sun.temperature_k).toBeGreaterThan(7000);
    expect(moon.lighting.shadow_lift).toBeGreaterThan(0.24);
    expect(lightingForPreset('moonlit_night').contrast_ratio).toBe(6.5);
    const pos = sunPosition({ azimuth_deg: 0, elevation_deg: 0, intensity: 1, temperature_k: 5600 });
    expect(pos[2]).toBeGreaterThan(5);
  });

  it('keeps blink and breath alive without a hard step', () => {
    expect(blinkAmount(0)).toBe(0);
    expect(blinkAmount(3.3)).toBeGreaterThan(0.4);
    const posed = applyLife(evaluateClip('idle', 0.4), 0.4, { blink: true, saccade: true, breath: true }, 0.6);
    expect(posed.expression.jaw_open).toBe(0.6);
    expect(posed.joints.left_eye).toBeTruthy();
  });

  it('applies lumbar bend and asymmetric limp', () => {
    const bent = applyPosture(evaluateClip('idle', 0), { lumbar_bend: 0.8, knee_flex_l: 0.4, knee_flex_r: 0.1 });
    expect(bent.joints.spine_1.flex).toBeGreaterThan(10);
    expect(bent.joints.left_knee.flex).toBeGreaterThan(bent.joints.right_knee.flex);
    const limp = evaluateAnimation('limp', 0.2, undefined, undefined, {
      limp_side: 'right',
      limp_bias: 0.7,
      hip_drop: 0.6,
      stride_compensation: 0.6,
    });
    expect(Math.abs(limp.joints.left_leg.flex - limp.joints.right_leg.flex)).toBeGreaterThan(1);
    expect(Math.abs(limp.joints.left_knee.flex - limp.joints.right_knee.flex)).toBeGreaterThan(1);
    const cane = evaluateAnimation('walk_cane', 0.2, undefined, undefined, { cane_hand: 'left' });
    expect(cane.joints.left_arm.flex).toBeGreaterThan(10);
  });

  it('lies down, wakes, and stages shadow-only or silhouette', () => {
    const sleep = evaluateClip('sleep_supine', 0.4);
    expect(sleep.support).toBe('lie');
    expect(sleep.orient[0]).toBeLessThan(-80);
    const risen = evaluateClip('wake_up', 8);
    expect(risen.support).toBe('stand');
    expect(Math.abs(risen.orient[0])).toBeLessThan(8);
    expect(evaluateClip('pray_orans', 0.2).joints.left_arm.roll).toBeGreaterThan(70);
    const strike = evaluateClip('walk', 0);
    expect(strike.support).toBe('walk');
    expect(strike.joints.left_foot.flex).toBeLessThan(-8);
    expect(evaluateClip('walk', 1.08 * 0.62).joints.left_foot.flex).toBeGreaterThan(10);
    expect(locomotionTravel('walk', 1)[1]).toBeGreaterThan(0.8);
    expect(parseScene(sleepSupine).animation.clip).toBe('sleep_supine');
    expect(parseScene(shadowOnly).stage?.presentation).toBe('shadow_only');
    expect(parseScene(silhouette).stage?.presentation).toBe('silhouette');
    expect(lookHeight('sleep_supine', 0)).toBeLessThan(lookHeight('idle', 0));
  });

  it('stylizes church and art-history looks', () => {
    const src = new ImageData(24, 24);
    for (let i = 0; i < src.data.length; i += 4) {
      src.data[i] = 160;
      src.data[i + 1] = 120;
      src.data[i + 2] = 90;
      src.data[i + 3] = 255;
    }
    expect(lookNeedsOverlay('photoreal')).toBe(false);
    for (const look of ['byzantine_icon', 'byzantine_mosaic', 'fresco', 'stained_glass', 'baroque', 'ukiyoe'] as const) {
      const out = stylizeImage(src, look);
      expect(out.data[0] + out.data[1] + out.data[2]).not.toBe(src.data[0] + src.data[1] + src.data[2]);
    }
  });

  it('keeps a studio figure readable in mosaic and fresco', () => {
    const src = new ImageData(64, 64);
    for (let y = 0; y < 64; y += 1) {
      for (let x = 0; x < 64; x += 1) {
        const i = (y * 64 + x) * 4;
        const floor = y > 42;
        src.data[i] = floor ? 28 : 22;
        src.data[i + 1] = floor ? 32 : 26;
        src.data[i + 2] = floor ? 40 : 34;
        src.data[i + 3] = 255;
      }
    }
    for (let y = 14; y < 52; y += 1) {
      for (let x = 24; x < 40; x += 1) {
        const i = (y * 64 + x) * 4;
        const shirt = y > 24 && y < 38;
        src.data[i] = shirt ? 36 : 168;
        src.data[i + 1] = shirt ? 62 : 112;
        src.data[i + 2] = shirt ? 118 : 78;
      }
    }
    const mosaic = stylizeImage(src, 'byzantine_mosaic');
    const corner = (3 * 64 + 3) * 4;
    const center = (32 * 64 + 32) * 4;
    expect(mosaic.data[corner]).toBeGreaterThan(mosaic.data[corner + 2] + 40);
    expect(Math.abs(mosaic.data[center] - mosaic.data[corner]) + Math.abs(mosaic.data[center + 2] - mosaic.data[corner + 2])).toBeGreaterThan(30);
    const fresco = stylizeImage(src, 'fresco');
    const floor = (56 * 64 + 4) * 4;
    const shirt = (30 * 64 + 32) * 4;
    expect(fresco.data[floor] + fresco.data[floor + 1] + fresco.data[floor + 2]).toBeGreaterThan(480);
    expect(fresco.data[shirt] + fresco.data[shirt + 1] + fresco.data[shirt + 2]).toBeLessThan(fresco.data[floor] + fresco.data[floor + 1] + fresco.data[floor + 2] - 40);
    expect(Math.abs(mosaic.data[shirt] - mosaic.data[corner])).toBeGreaterThan(20);
    const baroque = stylizeImage(src, 'baroque');
    expect(baroque.data[center] + baroque.data[center + 1] + baroque.data[center + 2]).toBeGreaterThan(70);
  });

  it('keeps a dark shirt in front of a pale fresco wall', () => {
    const src = new ImageData(64, 64);
    for (let y = 0; y < 64; y += 1) {
      for (let x = 0; x < 64; x += 1) {
        const i = (y * 64 + x) * 4;
        const floor = y > 46;
        src.data[i] = floor ? 8 : 207;
        src.data[i + 1] = floor ? 8 : 195;
        src.data[i + 2] = floor ? 10 : 174;
        src.data[i + 3] = 255;
      }
    }
    for (let y = 16; y < 40; y += 1) {
      for (let x = 24; x < 40; x += 1) {
        const i = (y * 64 + x) * 4;
        src.data[i] = 13;
        src.data[i + 1] = 26;
        src.data[i + 2] = 41;
      }
    }
    const fresco = stylizeImage(src, 'fresco');
    const shirt = (28 * 64 + 32) * 4;
    const wall = (8 * 64 + 8) * 4;
    expect(fresco.data[shirt] + fresco.data[shirt + 1] + fresco.data[shirt + 2]).toBeLessThan(
      fresco.data[wall] + fresco.data[wall + 1] + fresco.data[wall + 2] - 40,
    );
  });
});
