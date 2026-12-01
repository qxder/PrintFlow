import type { Orientation, Settings, Size } from './layout.ts';

export const errorCodes = ['spacing', 'encrypted', 'damaged', 'empty', 'browser',
  'inputLimit', 'outputLimit', 'canvasLimit', 'processing'] as const;
export type ErrorCode = typeof errorCodes[number];

export function isErrorCode(code: string): code is ErrorCode {
  return errorCodes.some(known => code === known);
}

export type Request =
  | { type: 'inspect'; file: File }
  | { type: 'preview'; file: File; sizes: Size[]; settings: Settings; sheet: number; compare: boolean; scale: number }
  | { type: 'export'; file: File; sizes: Size[]; settings: Settings };

export type Reply =
  | { type: 'inspected'; sizes: Size[] }
  | { type: 'previewed'; before?: Blob; after: Blob; orientation: Orientation }
  | { type: 'exported'; pdf: Blob }
  | { type: 'progress'; done: number; total: number }
  | { type: 'error'; code: ErrorCode };
