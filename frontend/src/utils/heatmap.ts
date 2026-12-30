import type { Heatmap } from "../types/api";

// One hue from pale to deep violet: no colour of a leaf or a lesion, so heat cannot be mistaken for rust, yellowing or red rot.
const RAMP = [[245, 243, 255], [167, 139, 250], [76, 29, 149]];
export const LEGEND = `linear-gradient(to right, ${RAMP.map((c) => `rgb(${c.join(" ")})`).join(", ")})`;

/** Smooth value of the coarse grid at u, v in 0..1 over the photo. Cell centres, like the server's own picture; edges are held. */
export function sample({ rows, columns, values }: Heatmap, u: number, v: number): number {
  const at = (r: number, c: number) => values[Math.min(rows - 1, Math.max(0, r)) * columns + Math.min(columns - 1, Math.max(0, c))];
  // Catmull-Rom through four neighbours
  const mix = (p: number[], t: number) => p[1] + 0.5 * t * (p[2] - p[0] + t * (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3] + t * (3 * (p[1] - p[2]) + p[3] - p[0])));
  const x = u * columns - 0.5, y = v * rows - 0.5;
  const c = Math.floor(x), r = Math.floor(y);
  const row = (i: number) => mix([-1, 0, 1, 2].map((k) => at(r + i, c + k)), x - c);
  return Math.min(1, Math.max(0, mix([-1, 0, 1, 2].map(row), y - r)));
}

/** RGBA pixels. Over a photo the colour is as strong as the influence, so the rest of the leaf keeps its natural colours. */
export function paint(heat: Heatmap, size: number, over: boolean): Uint8ClampedArray {
  const px = new Uint8ClampedArray(size * size * 4);
  for (let y = 0; y < size; y++)
    for (let x = 0; x < size; x++) {
      const v = sample(heat, (x + 0.5) / size, (y + 0.5) / size);
      const [a, b] = v < 0.5 ? [RAMP[0], RAMP[1]] : [RAMP[1], RAMP[2]];
      const t = v < 0.5 ? v * 2 : v * 2 - 1;
      px.set([0, 1, 2].map((i) => a[i] + (b[i] - a[i]) * t).concat(over ? 255 * v : 255), (y * size + x) * 4);
    }
  return px;
}

/** Smallest share of the photo that holds half of the influence: tells a focused map from a spread-out one. */
export function halfArea({ values }: Heatmap): number {
  const sorted = [...values].sort((a, b) => b - a);
  const half = sorted.reduce((a, b) => a + b, 0) / 2;
  let sum = 0;
  return (sorted.findIndex((v) => (sum += v) >= half) + 1) / values.length;
}
