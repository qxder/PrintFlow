// Keep constants and tone behavior aligned with printflow/enhancement.py.
const clamp = (v: number) => Math.max(0, Math.min(1, v));

function darkBackground(gray: Uint8Array, width: number, height: number) {
  const bins = 96;
  const edge: number[] = [], sample: number[] = [];
  for (let y = 0; y < bins; y++) {
    const top = Math.min(height - 1, Math.round(y * height / bins));
    const bottom = Math.max(top + 1, Math.round((y + 1) * height / bins));
    for (let x = 0; x < bins; x++) {
      const left = Math.min(width - 1, Math.round(x * width / bins));
      const right = Math.max(left + 1, Math.round((x + 1) * width / bins));
      let sum = 0;
      for (let row = top; row < bottom; row++) {
        for (let column = left; column < right; column++) sum += gray[row * width + column];
      }
      const point = Math.round(sum / ((right - left) * (bottom - top)));
      sample.push(point);
      if (x === 0 || x === bins - 1 || y === 0 || y === bins - 1) edge.push(point);
    }
  }
  edge.sort((a, b) => a - b);
  const mid = edge.length / 2;
  const median = (edge[mid - 1] + edge[mid]) / 2;
  const near = (items: number[], tolerance: number) => items.filter(v => Math.abs(v - median) < tolerance).length / items.length;
  return median < 100 && near(edge, 18) > 0.85 && near(sample, 22) > 0.65 ? median : null;
}

function boxPass(input: Uint8Array, length: number, lines: number, stride: number, step: number, radius: number) {
  const result = new Uint8Array(input.length);
  const r = Math.floor(radius), fraction = radius - r, weight = 2 * radius + 1;
  for (let line = 0; line < lines; line++) {
    const start = line * step;
    const at = (pixel: number) => input[start + Math.min(length - 1, Math.max(0, pixel)) * stride];
    let sum = 0;
    for (let i = -r; i <= r; i++) sum += at(i);
    for (let i = 0; i < length; i++) {
      result[start + i * stride] = Math.round((sum + fraction * (at(i - r - 1) + at(i + r + 1))) / weight);
      sum += at(i + r + 1) - at(i - r);
    }
  }
  return result;
}

export function grayPixels(rgba: Uint8ClampedArray, width: number, height: number, dpi: number,
    contrast: number, emphasis: number, enhanced: boolean) {
  const gray = new Uint8Array(width * height);
  for (let i = 0; i < gray.length; i++) {
    const p = i * 4;
    gray[i] = Math.round((299 * rgba[p] + 587 * rgba[p + 1] + 114 * rgba[p + 2]) / 1000);
  }
  if (!enhanced) return gray;

  const dark = darkBackground(gray, width, height);
  if (dark !== null) {
    for (let i = 0; i < gray.length; i++) gray[i] = Math.min(255, Math.round((255 - gray[i]) * 255 / (255 - dark)));
  }
  if (contrast === 0 && emphasis === 0) return gray;

  const radius = Math.max(2, dpi / 25.4 * 0.85);
  const nearby = boxPass(boxPass(gray, width, height, 1, width, radius), height, width, width, 1, radius);
  for (let i = 0; i < gray.length; i++) {
    const tone = gray[i] / 255;
    const darker = Math.max(nearby[i] / 255 - tone, 0);
    const localGain = darker * tone * clamp((darker - 0.012) / 0.065);
    const p = i * 4, red = rgba[p] / 255, green = rgba[p + 1] / 255, blue = rgba[p + 2] / 255;
    const peak = Math.max(red, green, blue), chroma = peak - Math.min(red, green, blue);
    const color = chroma / Math.sqrt(Math.max(peak, 1 / 255));
    const foreground = clamp(darker / 0.18);
    const headroom = clamp((0.98 - tone) / 0.42);
    const hue = (red - blue) / Math.max(chroma, 1 / 255);
    const accent = color * headroom * tone *
      (0.19 * (0.25 + 0.75 * foreground) + 0.11 * hue * (1 - foreground));
    gray[i] = Math.round(clamp(tone - contrast * 1.35 * localGain - emphasis * accent) * 255);
  }
  return gray;
}
