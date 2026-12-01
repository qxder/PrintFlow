import { AnnotationMode, getDocument, PasswordResponses, PDFWorker } from 'pdfjs-dist';
import type { PDFDocumentProxy, PDFPageProxy } from 'pdfjs-dist';
import pdfWorkerUrl from 'pdfjs-dist/build/pdf.worker.min.mjs?url';
import { PDFArray, PDFDocument, degrees, grayscale } from 'pdf-lib';
import { grayPixels } from './enhance.ts';
import { makeLayout } from './layout.ts';
import type { Layout, Rect, Settings, Size } from './layout.ts';
import type { Reply, Request } from './protocol.ts';
import { MAX_OUTPUT, RasterPdf } from './raster-pdf.ts';

const workerUrl = new URL(pdfWorkerUrl, self.location.href).href;
const assets = new URL(import.meta.env.BASE_URL + 'pdf-assets/', self.location.origin).href;
const reply = (value: Reply) => self.postMessage(value);
const MAX_INPUT = 128 * 1024 ** 2;
const MAX_PIXELS = 36_000_000;

type Surface = { canvas: OffscreenCanvas; context: OffscreenCanvasRenderingContext2D };

class CanvasFactory {
  create(width: number, height: number): Surface {
    const canvas = new OffscreenCanvas(width, height);
    const context = canvas.getContext('2d', { willReadFrequently: true });
    if (!context) throw new Error('browser');
    return { canvas, context };
  }
  reset(surface: Surface, width: number, height: number) {
    surface.canvas.width = width;
    surface.canvas.height = height;
  }
  destroy(surface: Surface) { this.reset(surface, 0, 0); }
}

async function usingPdf<T>(blob: Blob, action: (pdf: PDFDocumentProxy) => Promise<T>): Promise<T> {
  const data = new Uint8Array(await blob.arrayBuffer());
  const port = new Worker(workerUrl, { type: 'module' });
  const worker = PDFWorker.create({ port });
  let portFailed = false;
  const failed = new Promise<never>((_, reject) => {
    port.addEventListener('error', () => {
      portFailed = true;
      reject(new Error('browser'));
    }, { once: true });
  });
  const loading = getDocument({
    data, worker, stopAtErrors: true,
    disableFontFace: true, useSystemFonts: false, useWorkerFetch: true, CanvasFactory,
    cMapUrl: assets + 'cmaps/', cMapPacked: true,
    standardFontDataUrl: assets + 'standard_fonts/', wasmUrl: assets + 'wasm/', iccUrl: assets + 'iccs/',
  });
  // An empty user password can still open encrypted PDFs, so check permission flags too.
  try {
    return await Promise.race([failed, (async () => {
      const document = await loading.promise;
      if (await document.getPermissions() !== null) throw new Error('encrypted');
      if (!document.numPages) throw new Error('empty');
      return action(document);
    })()]);
  } catch (error) {
    if (error instanceof Error && (error.name === 'PasswordException' ||
        (error as Error & { code?: number }).code === PasswordResponses.NEED_PASSWORD)) throw new Error('encrypted');
    if (error instanceof Error && error.name === 'InvalidPDFException') throw new Error('damaged');
    throw error;
  } finally {
    try {
      if (!portFailed) await loading.destroy();
    } finally {
      worker.destroy();
      port.terminate();
    }
  }
}

async function inspect(file: File) {
  if (file.size > MAX_INPUT) throw new Error('inputLimit');
  if (!/%PDF-[0-9]\.[0-9]/.test(await file.slice(0, 1024).text())) throw new Error('damaged');
  return usingPdf(file, async pdf => {
    const sizes: Size[] = [];
    for (let n = 1; n <= pdf.numPages; n++) {
      const page = await pdf.getPage(n);
      const { width, height } = page.getViewport({ scale: 1 });
      if (![width, height].every(v => Number.isFinite(v) && v > 0)) throw new Error('damaged');
      sizes.push({ width, height });
      page.cleanup();
      if (n % 20 === 0) reply({ type: 'progress', done: n, total: pdf.numPages });
    }
    return sizes;
  });
}

async function render(page: PDFPageProxy, scale: number) {
  const viewport = page.getViewport({ scale });
  const width = Math.max(1, Math.ceil(viewport.width)), height = Math.max(1, Math.ceil(viewport.height));
  if (width * height > MAX_PIXELS || Math.max(width, height) > 8192) throw new Error('canvasLimit');
  const surface = new CanvasFactory().create(width, height);
  await page.render({
    canvas: null, canvasContext: surface.context as unknown as CanvasRenderingContext2D,
    transform: [width / viewport.width, 0, 0, height / viewport.height, 0, 0],
    viewport, intent: 'print', annotationMode: AnnotationMode.DISABLE, background: '#fff',
  }).promise;
  return surface;
}

function borderOptions({ x, y, width, height }: Rect) {
  return { x: x + 0.25, y: y + 0.25, width: width - 0.5, height: height - 0.5,
    borderWidth: 0.5, borderColor: grayscale(0.55) };
}

async function vectorExport(file: File, sizes: Size[], layout: Layout, settings: Settings,
    start: number, end: number, progress: (done: number) => void) {
  const source = await PDFDocument.load(await file.arrayBuffer(), { updateMetadata: false });
  const target = await PDFDocument.create();
  if (source.getPageCount() !== sizes.length) throw new Error('damaged');
  for (let first = start; first < end; first += layout.nup) {
    const sheet = target.addPage([layout.size.width, layout.size.height]);
    for (let n = first; n < Math.min(first + layout.nup, end); n++) {
      const original = source.getPage(n);
      const rect = layout.place(n - first, sizes[n]);
      const media = original.getMediaBox(), crop = original.getCropBox();
      const left = Math.max(media.x, crop.x), bottom = Math.max(media.y, crop.y);
      const right = Math.min(media.x + media.width, crop.x + crop.width);
      const top = Math.min(media.y + media.height, crop.y + crop.height);
      const contents = original.node.Contents();
      if (contents && (!(contents instanceof PDFArray) || contents.size() > 0)) {
        const rotation = (original.getRotation().angle % 360 + 360) % 360;
        const embed = await target.embedPage(original, { left, bottom, right, top });
        const rotated = rotation === 90 || rotation === 270;
        // Rotation is clockwise in PDF page metadata and counterclockwise in drawing coordinates.
        sheet.drawPage(embed, {
          x: rect.x + (rotation === 180 || rotation === 270 ? rect.width : 0),
          y: rect.y + (rotation === 90 || rotation === 180 ? rect.height : 0),
          width: rotated ? rect.height : rect.width, height: rotated ? rect.width : rect.height,
          rotate: degrees(-rotation),
        });
      }
      if (settings.border && Math.min(rect.width, rect.height) > 0.5) sheet.drawRectangle(borderOptions(rect));
      progress(n - start + 1);
    }
  }
  const result = await target.save();
  if (result.byteLength > MAX_OUTPUT) throw new Error('outputLimit');
  return new Blob([result as Uint8Array<ArrayBuffer>], { type: 'application/pdf' });
}

async function rasterExport(file: File, sizes: Size[], layout: Layout, settings: Settings,
    start: number, end: number, progress: (done: number) => void) {
  return usingPdf(file, async source => {
    const writer = new RasterPdf();
    for (let first = start; first < end; first += layout.nup) {
      const images: { id: number; rect: Rect }[] = [];
      for (let n = first; n < Math.min(first + layout.nup, end); n++) {
        const page = await source.getPage(n + 1);
        const rect = layout.place(n - first, sizes[n]);
        const { canvas, context } = await render(page, rect.width / sizes[n].width * settings.dpi / 72);
        const size = { width: canvas.width, height: canvas.height };
        const rgba = context.getImageData(0, 0, size.width, size.height).data;
        canvas.width = canvas.height = 0;
        page.cleanup();
        const gray = grayPixels(rgba, size.width, size.height, settings.dpi, settings.contrast,
          settings.emphasis, settings.mode === 'enhanced');
        images.push({ id: await writer.image(gray, size), rect });
        progress(n - start + 1);
      }
      writer.sheet(layout.size, images, settings.border);
    }
    return writer.finish();
  });
}

async function proof(pdf: Blob, scale: number) {
  return usingPdf(pdf, async doc => {
    const page = await doc.getPage(1);
    const { canvas } = await render(page, scale);
    const png = await canvas.convertToBlob({ type: 'image/png' });
    canvas.width = canvas.height = 0;
    return png;
  });
}

self.addEventListener('message', async (event: MessageEvent<Request>) => {
  const request = event.data;
  try {
    if (typeof OffscreenCanvas === 'undefined' || typeof CompressionStream === 'undefined') throw new Error('browser');
    if (request.type === 'inspect') {
      reply({ type: 'inspected', sizes: await inspect(request.file) });
      return;
    }
    const { file, sizes, settings } = request;
    const layout = makeLayout(settings, sizes);
    const start = request.type === 'preview' ? request.sheet * layout.nup : 0;
    const end = request.type === 'preview' ? Math.min(start + layout.nup, sizes.length) : sizes.length;
    const progress = (done: number) => reply({ type: 'progress', done, total: end - start });
    const exporter = settings.mode === 'original' ? vectorExport : rasterExport;
    const pdf = await exporter(file, sizes, layout, settings, start, end, progress);
    if (request.type === 'export') {
      reply({ type: 'exported', pdf });
    } else {
      const after = await proof(pdf, request.scale);
      const before = request.compare && settings.mode !== 'original'
        ? await proof(await vectorExport(file, sizes, layout, settings, start, end, () => {}), request.scale)
        : undefined;
      reply({ type: 'previewed', after, before, orientation: layout.orientation });
    }
  } catch (error) {
    const code = error instanceof Error ? error.message : '';
    const known = ['spacing', 'encrypted', 'damaged', 'empty', 'browser', 'inputLimit', 'outputLimit', 'canvasLimit'];
    reply({ type: 'error', code: known.includes(code) ? code : 'processing' });
    if (!known.includes(code)) console.error(error);
  }
});
