import { canonicalLook, MATERIAL_LOOKS, type LookId } from '../humanoid/morphs';

function luma(r: number, g: number, b: number): number {
  return r * 0.299 + g * 0.587 + b * 0.114;
}

function hex(value: string): [number, number, number] {
  const n = value.replace('#', '');
  return [parseInt(n.slice(0, 2), 16) / 255, parseInt(n.slice(2, 4), 16) / 255, parseInt(n.slice(4, 6), 16) / 255];
}

function ramp(t: number, stops: [number, string][]): [number, number, number] {
  const x = Math.min(1, Math.max(0, t));
  for (let i = 0; i < stops.length - 1; i += 1) {
    const [t0, c0] = stops[i];
    const [t1, c1] = stops[i + 1];
    if (x >= t0 && x <= t1) {
      const u = (x - t0) / Math.max(t1 - t0, 1e-5);
      const a = hex(c0);
      const b = hex(c1);
      return [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u];
    }
  }
  return hex(stops[stops.length - 1][1]);
}

function nearest(color: [number, number, number], palette: string[]): [number, number, number] {
  let best = hex(palette[0]);
  let bestD = Infinity;
  for (const item of palette) {
    const p = hex(item);
    const d = (p[0] - color[0]) ** 2 + (p[1] - color[1]) ** 2 + (p[2] - color[2]) ** 2;
    if (d < bestD) {
      bestD = d;
      best = p;
    }
  }
  return best;
}

function mix(a: [number, number, number], b: [number, number, number], t: number): [number, number, number] {
  return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
}

function clamp01(value: number): number {
  return Math.min(1, Math.max(0, value));
}

export function stylizeImage(src: ImageData, lookValue: string): ImageData {
  const look = canonicalLook(lookValue);
  if ((MATERIAL_LOOKS as readonly string[]).includes(look)) return src;
  const { width, height, data } = src;
  const out = new ImageData(width, height);
  const gray = new Float32Array(width * height);
  for (let i = 0, p = 0; i < data.length; i += 4, p += 1) {
    gray[p] = luma(data[i] / 255, data[i + 1] / 255, data[i + 2] / 255);
  }

  const corner = (x0: number, y0: number, x1: number, y1: number) => {
    let r = 0;
    let g = 0;
    let b = 0;
    let n = 0;
    for (let y = y0; y < y1; y += 1) {
      for (let x = x0; x < x1; x += 1) {
        const i = (y * width + x) * 4;
        r += data[i] / 255;
        g += data[i + 1] / 255;
        b += data[i + 2] / 255;
        n += 1;
      }
    }
    return [r / Math.max(n, 1), g / Math.max(n, 1), b / Math.max(n, 1)] as [number, number, number];
  };
  const inset = Math.max(4, Math.floor(Math.min(width, height) / 18));
  const wallA = corner(0, 0, inset, inset);
  const wallB = corner(width - inset, 0, width, inset);
  const floorA = corner(0, height - inset, inset, height);
  const floorB = corner(width - inset, height - inset, width, height);
  const wall: [number, number, number] = [(wallA[0] + wallB[0]) / 2, (wallA[1] + wallB[1]) / 2, (wallA[2] + wallB[2]) / 2];
  const floor: [number, number, number] = [(floorA[0] + floorB[0]) / 2, (floorA[1] + floorB[1]) / 2, (floorA[2] + floorB[2]) / 2];
  const figure = new Float32Array(width * height);
  const floorish = new Uint8Array(width * height);
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const i = (y * width + x) * 4;
      const r = data[i] / 255;
      const g = data[i + 1] / 255;
      const b = data[i + 2] / 255;
      const wallDelta = Math.hypot(r - wall[0], g - wall[1], b - wall[2]);
      const floorDelta = Math.hypot(r - floor[0], g - floor[1], b - floor[2]);
      const sat = Math.max(r, g, b) - Math.min(r, g, b);
      const cool = b - r;
      const luma = gray[y * width + x];
      const wallLuma = wall[0] * 0.299 + wall[1] * 0.587 + wall[2] * 0.114;
      const floorLuma = floor[0] * 0.299 + floor[1] * 0.587 + floor[2] * 0.114;
      const chromaGap = (ref: [number, number, number]) => {
        const mean = (r + g + b) / 3;
        const refMean = (ref[0] + ref[1] + ref[2]) / 3;
        return Math.hypot(r - mean - (ref[0] - refMean), g - mean - (ref[1] - refMean), b - mean - (ref[2] - refMean));
      };
      // Match the sampled wall and floor by color and chroma. A dark blue shirt stays figure
      // even when its luma sits near a black floor, and a brown icon wall stays background.
      const nearWall = wallDelta < 0.22 && chromaGap(wall) < 0.075;
      const chromatic = sat > 0.07 || Math.abs(cool) > 0.035;
      const nearFloor = !chromatic && floorDelta < 0.18 && chromaGap(floor) < 0.07;
      const studio = !chromatic && sat < 0.08 && luma < 0.5 && (wallDelta < 0.2 || floorDelta < 0.2);
      const grid = sat < 0.08 && (nearWall || nearFloor) && (Math.abs(luma - floorLuma) < 0.24 || Math.abs(luma - wallLuma) < 0.2);
      figure[y * width + x] = nearWall || nearFloor || studio || grid ? 0 : 1;
      floorish[y * width + x] = nearFloor || (studio && floorDelta < 0.2) ? 1 : 0;
    }
  }
  const passable = figure.slice();
  const ground = new Uint8Array(width * height);
  for (let x = 0; x < width; x += 1) {
    if (passable[x] === 0) ground[x] = 1;
    const bottom = (height - 1) * width + x;
    if (passable[bottom] === 0) ground[bottom] = 1;
  }
  for (let y = 0; y < height; y += 1) {
    if (passable[y * width] === 0) ground[y * width] = 1;
    if (passable[y * width + width - 1] === 0) ground[y * width + width - 1] = 1;
  }
  const stack: number[] = [];
  for (let i = 0; i < ground.length; i += 1) if (ground[i]) stack.push(i);
  while (stack.length) {
    const i = stack.pop() as number;
    const x = i % width;
    const y = (i - x) / width;
    const next = [i - 1, i + 1, i - width, i + width];
    for (const n of next) {
      if (n < 0 || n >= ground.length || ground[n] || passable[n] !== 0) continue;
      const nx = n % width;
      if (Math.abs(nx - x) + Math.abs((n - nx) / width - y) !== 1) continue;
      ground[n] = 1;
      stack.push(n);
    }
  }
  for (let i = 0; i < figure.length; i += 1) figure[i] = ground[i] ? 0 : 1;
  for (let pass = 0; pass < 4; pass += 1) {
    const grown = figure.slice();
    for (let y = 1; y < height - 1; y += 1) {
      for (let x = 1; x < width - 1; x += 1) {
        const i = y * width + x;
        if (figure[i] || figure[i - 1] || figure[i + 1] || figure[i - width] || figure[i + width]) grown[i] = 1;
      }
    }
    figure.set(grown);
  }
  for (let pass = 0; pass < 4; pass += 1) {
    const shrunk = figure.slice();
    for (let y = 1; y < height - 1; y += 1) {
      for (let x = 1; x < width - 1; x += 1) {
        const i = y * width + x;
        if (!(figure[i] && figure[i - 1] && figure[i + 1] && figure[i - width] && figure[i + width])) shrunk[i] = 0;
      }
    }
    figure.set(shrunk);
  }
  // Grid lines can enclose floor tiles. Those tiles are background even when the
  // edge flood cannot reach them, while shadowed cloth inside the silhouette stays figure.
  for (let i = 0; i < figure.length; i += 1) {
    const y = Math.floor(i / width);
    if (floorish[i] && y > height * 0.55) figure[i] = 0;
  }

  const edgeAt = (x: number, y: number) => {
    if (x <= 0 || y <= 0 || x >= width - 1 || y >= height - 1) return 0;
    const i = y * width + x;
    return Math.abs(gray[i] - gray[i - width]) + Math.abs(gray[i] - gray[i - 1]);
  };

  const mosaic = look === 'byzantine_mosaic' ? 7 : 0;
  const glass = look === 'stained_glass' ? 14 : 0;
  const mosaicPalette = ['#1c3f8a', '#2a5aa8', '#a83228', '#2f6b4f', '#efe6d2', '#2a2118', '#6a5840', '#c4a574', '#5a3a6a', '#8a7044', '#d8a090'];
  const painted = new Float32Array(width * height * 3);

  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const i = (y * width + x) * 4;
      const p = y * width + x;
      let r = data[i] / 255;
      let g = data[i + 1] / 255;
      let b = data[i + 2] / 255;
      const shade = 1 - gray[p];
      const edge = Math.min(1, edgeAt(x, y) * 3.4);
      const fig = figure[p];
      const warmth = clamp01((r - b) * 1.6);
      const blueW = clamp01((b - Math.max(r, g) + 0.02) * 8);
      const redW = clamp01((r - Math.max(g, b) - 0.01) * 5) * (1 - blueW);

      if (look === 'dessin_graphite' || look === 'dessin_charcoal' || look === 'renaissance_sanguine') {
        const paper = look === 'renaissance_sanguine' ? [0.86, 0.76, 0.62] : look === 'dessin_charcoal' ? [0.91, 0.89, 0.83] : [0.94, 0.92, 0.87];
        const ink = look === 'renaissance_sanguine' ? hex('#8a3324') : look === 'dessin_charcoal' ? hex('#141210') : hex('#2c2c30');
        const laid = 0.028 * Math.sin(y * 0.92) + 0.012 * Math.sin(x * 0.16);
        let hatch = 0;
        if ((x + y) % 5 === 0) hatch += Math.max(0, (shade - 0.14) / 0.5);
        if ((x - y + 800) % 6 === 0) hatch += Math.max(0, (shade - 0.34) / 0.45);
        if (x % 4 === 0) hatch += Math.max(0, (shade - 0.54) / 0.35);
        if (y % 4 === 0) hatch += Math.max(0, (shade - 0.72) / 0.26);
        const mark = Math.min(1, hatch * 0.72 + edge + (look === 'dessin_charcoal' ? shade * 0.22 : 0)) * fig;
        const light = Math.max(0, Math.min(1, (gray[p] - 0.78) / 0.18)) * fig;
        r = paper[0] + laid - mark * (paper[0] - ink[0]);
        g = paper[1] + laid - mark * (paper[1] - ink[1]);
        b = paper[2] + laid * 0.7 - mark * (paper[2] - ink[2]);
        r = r * (1 - 0.5 * light) + (paper[0] + laid) * 0.5 * light;
        g = g * (1 - 0.5 * light) + (paper[1] + laid) * 0.5 * light;
        b = b * (1 - 0.5 * light) + (paper[2] + laid * 0.7) * 0.5 * light;
      } else if (look === 'ukiyoe') {
        const mineral = ramp(gray[p], [
          [0, '#1a1614'],
          [0.18, '#1f4e79'],
          [0.4, '#c45c6a'],
          [0.62, '#d8b15a'],
          [0.82, '#e7d3a1'],
          [1, '#f3ead4'],
        ]);
        const fiber = 0.03 * Math.sin(x * 0.17 + y * 0.03);
        const washi: [number, number, number] = [0.93 + fiber, 0.89 + fiber * 0.8, 0.78 + fiber * 0.5];
        const band: [number, number, number] = [
          Math.floor(mineral[0] * 6) / 6,
          Math.floor(mineral[1] * 6) / 6,
          Math.floor(mineral[2] * 6) / 6,
        ];
        const printed = mix(band, washi, 0.14);
        const inked = mix(printed, hex('#1a1614'), edge);
        const composed = mix(washi, inked, fig);
        r = composed[0];
        g = composed[1];
        b = composed[2];
      } else if (look === 'pointillism') {
        const complement: [number, number, number] = [1 - r, 1 - g, 1 - b];
        const touch = (Math.floor(x / 3) + Math.floor(y / 3)) % 2 === 0;
        if (touch) {
          r = Math.min(1, r * 1.04);
          g = Math.min(1, g * 1.04);
          b = Math.min(1, b * 1.04);
        } else {
          r = r * 0.55 + complement[0] * 0.45;
          g = g * 0.55 + complement[1] * 0.45;
          b = b * 0.55 + complement[2] * 0.45;
        }
        if (x % 3 === 2 || y % 3 === 2) {
          r = r * 0.78 + 0.95 * 0.22;
          g = g * 0.78 + 0.93 * 0.22;
          b = b * 0.78 + 0.88 * 0.22;
        }
      } else if (look === 'impressionism') {
        const sx = Math.min(width - 1, x - (x % 5));
        const sy = Math.min(height - 1, y - (y % 3));
        const si = (sy * width + sx) * 4;
        r = Math.min(1, (data[si] / 255) * 1.1 + 0.035);
        g = Math.min(1, (data[si + 1] / 255) * 1.1 + 0.035);
        b = Math.min(1, (data[si + 2] / 255) * 1.1 + 0.035);
        if ((r + g + b) / 3 < 0.4) {
          r = r * 0.62 + 0.11;
          g = g * 0.62 + 0.08;
          b = b * 0.62 + 0.17;
        }
        const linen = 0.022 * Math.sin(x * 1.4) * Math.sin(y * 1.4);
        r += linen;
        g += linen;
        b += linen;
      } else if (look === 'watercolor') {
        const paper: [number, number, number] = [0.97, 0.96, 0.93];
        let wr = r * 0.58 + gray[p] * 0.14 + 0.14;
        let wg = g * 0.58 + gray[p] * 0.14 + 0.14;
        let wb = b * 0.6 + gray[p] * 0.14 + 0.15;
        wr *= 1 - edge * 0.34;
        wg *= 1 - edge * 0.34;
        wb *= 1 - edge * 0.34;
        const light = Math.max(0, Math.min(1, (gray[p] - 0.8) / 0.16));
        wr = wr * (1 - 0.4 * light) + paper[0] * 0.4 * light;
        wg = wg * (1 - 0.4 * light) + paper[1] * 0.4 * light;
        wb = wb * (1 - 0.4 * light) + paper[2] * 0.4 * light;
        r = paper[0] * (1 - fig) + wr * fig;
        g = paper[1] * (1 - fig) + wg * fig;
        b = paper[2] * (1 - fig) + wb * fig;
      } else if (look === 'baroque') {
        const lifted = Math.min(1, gray[p] * 1.65 + (fig > 0.2 ? 0.30 : 0.02));
        const lit = Math.max(fig > 0.2 ? 0.52 : 0.05, Math.min(1, (lifted - 0.02) / 0.72));
        const flesh = ramp(Math.max(lifted, fig > 0.2 ? 0.36 : 0.08), [
          [0, '#1a100c'],
          [0.18, '#3a2218'],
          [0.4, '#6e3a28'],
          [0.62, '#a85a3c'],
          [0.82, '#d4a078'],
          [1, '#f3e0c4'],
        ]);
        const key = Math.max(0.48, Math.min(1, 1.12 - (((x / width - 0.56) ** 2 + (y / height - 0.34) ** 2) * 1.8)));
        const body = fig > 0.2 ? 1 : 0.2;
        const keep = fig > 0.2 ? 0.58 : 0.28;
        r = (r * keep + flesh[0] * (1 - keep)) * (0.42 + 0.58 * lit) * key * body;
        g = (g * keep + flesh[1] * (1 - keep)) * (0.42 + 0.58 * lit) * key * body;
        b = (b * keep + flesh[2] * (1 - keep)) * (0.42 + 0.58 * lit) * key * body * 0.9;
        const canvas = 0.03 * Math.sin(x * 1.7) * Math.sin(y * 1.7) * lit;
        r += canvas;
        g += canvas;
        b += canvas;
      } else if (look === 'byzantine_icon' || look === 'byzantine_mosaic') {
        const seam = x % 47 === 0 || y % 61 === 0 ? 0.16 : 0;
        const gold = ramp(0.58 + 0.22 * Math.sin(x * 0.021), [
          [0, '#6e4a12'],
          [0.35, '#b8860b'],
          [0.62, '#d4af37'],
          [0.84, '#f0d78c'],
          [1, '#f7ecc0'],
        ]);
        const flesh = ramp(gray[p], [
          [0, '#3a3424'],
          [0.28, '#5c5336'],
          [0.52, '#8a7044'],
          [0.74, '#c4a05a'],
          [0.9, '#e2c888'],
          [1, '#f4ead0'],
        ]);
        const blue = ramp(gray[p], [
          [0, '#142044'],
          [0.45, '#243f7a'],
          [1, '#8aa0c8'],
        ]);
        const red = ramp(gray[p], [
          [0, '#4a1414'],
          [0.45, '#8b2a28'],
          [1, '#d8a090'],
        ]);
        const ochre = ramp(gray[p], [
          [0, '#5a4318'],
          [0.5, '#c4a05a'],
          [1, '#efe0b0'],
        ]);
        const cloth = mix(mix(ochre, red, redW), blue, blueW);
        const skin = clamp01(warmth * 1.3) * (1 - blueW);
        const body = mix(cloth, flesh, skin);
        const inked = mix(body, hex('#2a2118'), edge * 0.62);
        const lit = Math.max(0, Math.min(1, (gray[p] - 0.72) / 0.2)) * fig;
        const chryso = ((x - y + 800) % 9 === 0 ? 1 : 0) * Math.max(0, (gray[p] - 0.45) / 0.4) * (1 - warmth) * fig;
        const paintedBody = mix(mix(inked, hex('#f4ead0'), lit * 0.35), hex('#e6c65a'), chryso * 0.45);
        const ground = mix(gold, hex('#6e4a12'), seam);
        const composed = mix(ground, paintedBody, fig);
        r = composed[0];
        g = composed[1];
        b = composed[2];
      } else if (look === 'fresco') {
        const earth = ramp(gray[p], [
          [0, '#3d4a38'],
          [0.2, '#5e6a4c'],
          [0.4, '#8a4a32'],
          [0.58, '#c4a05a'],
          [0.78, '#d9c7a4'],
          [1, '#efe6d4'],
        ]);
        const verte = ramp(gray[p], [
          [0, '#2c382c'],
          [0.4, '#5e6a4c'],
          [0.75, '#8d9774'],
          [1, '#d5d2bc'],
        ]);
        const cool = clamp01((b - r + 0.01) * 8);
        const cloth = mix(earth, verte, cool);
        const modeled = mix(cloth, earth, warmth);
        const plasterNoise = 0.035 * Math.sin(x * 0.9 + y * 0.17);
        const seam = y % 118 < 2 ? 0.05 : 0;
        const plaster: [number, number, number] = [0.90 + plasterNoise - seam, 0.86 + plasterNoise - seam, 0.78 + plasterNoise * 0.7 - seam];
        const sinopia = hex('#a24b32');
        const paintedFresco = mix(modeled, plaster, 0.14);
        const inked = mix(paintedFresco, sinopia, edge * 0.32);
        const composed = mix(plaster, inked, fig);
        r = composed[0];
        g = composed[1];
        b = composed[2];
      } else if (look === 'stained_glass') {
        const cx = x - (x % glass) + Math.floor(glass / 2);
        const cy = y - (y % glass) + Math.floor(glass / 2);
        const ci = (Math.min(height - 1, cy) * width + Math.min(width - 1, cx)) * 4;
        const localWarm = data[ci] / 255 - data[ci + 2] / 255;
        const localCool = data[ci + 2] / 255 - data[ci] / 255;
        const localFigure = figure[Math.min(height - 1, cy) * width + Math.min(width - 1, cx)];
        let jewel: [number, number, number];
        if (localFigure < 0.35) {
          jewel = ((Math.floor(x / glass) + Math.floor(y / glass)) % 4 === 0) ? hex('#4a1f6b') : hex('#1a3f9a');
        } else if (localWarm > 0.12) {
          jewel = ramp(gray[p], [
            [0, '#2a2218'],
            [0.4, '#6a5844'],
            [0.75, '#c4b49a'],
            [1, '#efe4cc'],
          ]);
          if (gray[p] > 0.55) jewel = mix(jewel, hex('#e0b43a'), 0.45);
        } else if (localCool > 0.02) {
          jewel = hex('#1a3f9a');
        } else {
          jewel = nearest([data[ci] / 255, data[ci + 1] / 255, data[ci + 2] / 255], ['#1a3f9a', '#0e2a72', '#9b1b2e', '#c43a2a', '#e0b43a', '#2f7a4a', '#d9c2a0', '#4a1f6b', '#f2e6c4']);
        }
        const lead = x % glass < 2 || y % glass < 2 || edge > 0.14;
        const glow = 0.72 + 0.10 + 0.16 * gray[p];
        r = lead ? 0.08 : Math.min(1, (jewel[0] * 1.14 + 0.03) * glow);
        g = lead ? 0.07 : Math.min(1, (jewel[1] * 1.14 + 0.03) * glow);
        b = lead ? 0.06 : Math.min(1, (jewel[2] * 1.14 + 0.03) * glow);
      } else if (look === 'renaissance_sfumato') {
        const warm = ramp(gray[p], [
          [0, '#2a2118'],
          [0.32, '#5c4636'],
          [0.62, '#a88868'],
          [1, '#e4d2b6'],
        ]);
        r = r * 0.4 + warm[0] * 0.6;
        g = g * 0.4 + warm[1] * 0.6;
        b = b * 0.36 + warm[2] * 0.54;
      } else if (look === 'illustration') {
        r = Math.floor(r * 4) / 3;
        g = Math.floor(g * 4) / 3;
        b = Math.floor(b * 4) / 3;
        if (edge > 0.14) {
          r *= 0.1;
          g *= 0.1;
          b *= 0.1;
        }
        r = 0.96 * (1 - fig) + r * fig;
        g = 0.95 * (1 - fig) + g * fig;
        b = 0.93 * (1 - fig) + b * fig;
      }

      painted[p * 3] = r;
      painted[p * 3 + 1] = g;
      painted[p * 3 + 2] = b;
    }
  }

  if (mosaic) {
    for (let y = 0; y < height; y += 1) {
      const row = Math.floor(y / mosaic);
      const xShift = row % 2 === 0 ? 0 : Math.floor(mosaic / 2);
      for (let x = 0; x < width; x += 1) {
        const cx = x - ((x - xShift + mosaic) % mosaic) + Math.floor(mosaic / 2);
        const cy = y - (y % mosaic) + Math.floor(mosaic / 2);
        const cp = Math.min(height - 1, Math.max(0, cy)) * width + Math.min(width - 1, Math.max(0, cx));
        const grout = (x - xShift + mosaic) % mosaic === 0 || y % mosaic === 0;
        const tilt = 0.88 + 0.18 * (((Math.floor(x / mosaic) * 3 + row * 5) % 5) / 4);
        let tile: [number, number, number];
        if (figure[cp] < 0.35) {
          tile = ((Math.floor(x / mosaic) + row) % 3 === 0) ? hex('#f0d78c') : hex('#d4af37');
        } else {
          tile = nearest([painted[cp * 3], painted[cp * 3 + 1], painted[cp * 3 + 2]], mosaicPalette);
        }
        painted[(y * width + x) * 3] = grout ? 0.81 : Math.min(1, tile[0] * tilt);
        painted[(y * width + x) * 3 + 1] = grout ? 0.76 : Math.min(1, tile[1] * tilt);
        painted[(y * width + x) * 3 + 2] = grout ? 0.68 : Math.min(1, tile[2] * tilt);
      }
    }
  }

  for (let p = 0, i = 0; p < width * height; p += 1, i += 4) {
    out.data[i] = Math.max(0, Math.min(255, painted[p * 3] * 255));
    out.data[i + 1] = Math.max(0, Math.min(255, painted[p * 3 + 1] * 255));
    out.data[i + 2] = Math.max(0, Math.min(255, painted[p * 3 + 2] * 255));
    out.data[i + 3] = 255;
  }
  return out;
}

export function lookNeedsOverlay(look: LookId | string): boolean {
  const id = canonicalLook(look);
  return !(MATERIAL_LOOKS as readonly string[]).includes(id);
}

export function lookBackground(look: string): string {
  const id = canonicalLook(look);
  if (id === 'baroque') return '#070605';
  if (id === 'byzantine_icon' || id === 'byzantine_mosaic') return '#3a2a10';
  if (id === 'fresco') return '#cfc3ae';
  if (id === 'stained_glass') return '#0b1020';
  if (id === 'ukiyoe') return '#efe4cc';
  if (id === 'watercolor' || id.startsWith('dessin') || id === 'renaissance_sanguine') return '#efe8dc';
  if (id === 'renaissance_sfumato') return '#2a2118';
  return '#0c0e12';
}
