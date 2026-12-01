export type Orientation = 'portrait' | 'landscape';
export type Mode = 'original' | 'grayscale' | 'enhanced';
export type Nup = 1 | 2 | 4 | 8;
export interface Size { width: number; height: number }
export interface Rect extends Size { x: number; y: number }
export interface Settings {
  nup: Nup;
  orientation: Orientation | 'auto';
  margin: number;
  gap: number;
  border: boolean;
  mode: Mode;
  dpi: 150 | 300 | 600;
  contrast: number;
  emphasis: number;
}
export const DEFAULTS: Settings = {
  nup: 4, orientation: 'auto', mode: 'enhanced', dpi: 300,
  margin: 10, gap: 4, border: false, contrast: 1, emphasis: 1,
};
const PT_PER_MM = 72 / 25.4;
const GRIDS = {
  portrait: { 1: [1, 1], 2: [1, 2], 4: [2, 2], 8: [2, 4] },
  landscape: { 1: [1, 1], 2: [2, 1], 4: [2, 2], 8: [4, 2] },
};

export class Layout {
  readonly nup: Nup;
  readonly orientation: Orientation;
  readonly size: Size;
  readonly cell: Size;
  private readonly columns: number;
  private readonly margin: number;
  private readonly gap: number;

  constructor(nup: Nup, orientation: Orientation, margin: number, gap: number) {
    const [columns, rows] = GRIDS[orientation][nup];
    const [width, height] = orientation === 'portrait' ? [210, 297] : [297, 210];
    this.size = { width: width * PT_PER_MM, height: height * PT_PER_MM };
    this.nup = nup;
    this.orientation = orientation;
    this.margin = margin * PT_PER_MM;
    this.gap = gap * PT_PER_MM;
    this.columns = columns;
    this.cell = {
      width: (this.size.width - 2 * this.margin - (columns - 1) * this.gap) / columns,
      height: (this.size.height - 2 * this.margin - (rows - 1) * this.gap) / rows,
    };
    if (![margin, gap].every(v => Number.isFinite(v) && v >= 0)
        || this.cell.width <= 0 || this.cell.height <= 0) throw new Error('spacing');
  }

  place(slot: number, source: Size): Rect {
    const row = Math.floor(slot / this.columns);
    const column = slot % this.columns;
    const scale = Math.min(this.cell.width / source.width, this.cell.height / source.height);
    const width = source.width * scale, height = source.height * scale;
    return {
      width, height,
      x: this.margin + column * (this.cell.width + this.gap) + (this.cell.width - width) / 2,
      y: this.size.height - this.margin - row * (this.cell.height + this.gap) - (this.cell.height + height) / 2,
    };
  }
}

export function makeLayout(settings: Settings, sizes: Size[]): Layout {
  const layout = (direction: Orientation) => new Layout(settings.nup, direction, settings.margin, settings.gap);
  if (settings.orientation !== 'auto') return layout(settings.orientation);
  const candidates: Layout[] = [];
  for (const direction of ['portrait', 'landscape'] as const) {
    try { candidates.push(layout(direction)); } catch { /* excessive spacing can rule out one direction */ }
  }
  if (!candidates.length) throw new Error('spacing');
  if (candidates.length === 1) return candidates[0];
  const [portrait, landscape] = candidates;
  let readable = 0, area = 0, available = 0;
  for (const size of sizes) {
    const p = portrait.place(0, size), l = landscape.place(0, size);
    const pa = p.width * p.height, la = l.width * l.height;
    const best = Math.max(pa, la);
    readable += Math.sqrt(la / best) - Math.sqrt(pa / best);
    area += la - pa;
    available += best;
  }
  const score = sizes.length ? 0.75 * readable / sizes.length + 0.25 * area / available : 0;
  return score > 1e-9 ? landscape : portrait;
}
