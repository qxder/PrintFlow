import type { Orientation, Settings, Size } from './layout.ts';

export type Request =
  | { type: 'inspect'; file: File }
  | { type: 'preview'; file: File; sizes: Size[]; settings: Settings; sheet: number; compare: boolean; scale: number }
  | { type: 'export'; file: File; sizes: Size[]; settings: Settings };

export type Reply =
  | { type: 'inspected'; sizes: Size[] }
  | { type: 'previewed'; before?: Blob; after: Blob; orientation: Orientation }
  | { type: 'exported'; pdf: Blob }
  | { type: 'progress'; done: number; total: number }
  | { type: 'error'; code: string };
