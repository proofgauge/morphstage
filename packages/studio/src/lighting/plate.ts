export interface PlateSample {
  sky: string;
  ground: string;
  temperature_k: number;
  exposure: number;
}

function hex(rgb: [number, number, number]): string {
  return `#${rgb.map((v) => Math.round(Math.min(1, Math.max(0, v)) * 255).toString(16).padStart(2, '0')).join('')}`;
}

function kelvin(rgb: [number, number, number]): number {
  const [r, g, b] = rgb.map((c) => Math.max(c, 1e-4)) as [number, number, number];
  const x = 0.4124 * r + 0.3576 * g + 0.1805 * b;
  const y = 0.2126 * r + 0.7152 * g + 0.0722 * b;
  const z = 0.0193 * r + 0.1192 * g + 0.9505 * b;
  const denom = x + y + z;
  const cx = x / denom;
  const cy = y / denom;
  const n = (cx - 0.332) / Math.max(0.1858 - cy, 1e-4);
  return Math.min(10000, Math.max(1800, 449 * n ** 3 + 3525 * n ** 2 + 6823.3 * n + 5520.33));
}

function medianBand(data: Uint8ClampedArray, width: number, y0: number, y1: number): [number, number, number] {
  const rs: number[] = [];
  const gs: number[] = [];
  const bs: number[] = [];
  for (let y = y0; y < y1; y += 2) {
    for (let x = 0; x < width; x += 3) {
      const i = (y * width + x) * 4;
      rs.push(data[i] / 255);
      gs.push(data[i + 1] / 255);
      bs.push(data[i + 2] / 255);
    }
  }
  const mid = (values: number[]) => values.sort((a, b) => a - b)[Math.floor(values.length / 2)] ?? 0.5;
  return [mid(rs), mid(gs), mid(bs)];
}

export async function samplePlate(url: string): Promise<PlateSample> {
  const image = new Image();
  image.crossOrigin = 'anonymous';
  image.src = url;
  await image.decode();
  const canvas = document.createElement('canvas');
  canvas.width = 96;
  canvas.height = 64;
  const ctx = canvas.getContext('2d');
  if (!ctx) return { sky: '#c5d4e4', ground: '#6a5a48', temperature_k: 5600, exposure: 0 };
  ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
  const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
  const sky = medianBand(pixels, canvas.width, 0, 12);
  const ground = medianBand(pixels, canvas.width, 52, 64);
  const luma = sky[0] * 0.299 + sky[1] * 0.587 + sky[2] * 0.114;
  return {
    sky: hex(sky),
    ground: hex(ground),
    temperature_k: kelvin(sky),
    exposure: Math.min(1.2, Math.max(-1.2, Math.log2(Math.max(luma, 0.04) / 0.28))),
  };
}
