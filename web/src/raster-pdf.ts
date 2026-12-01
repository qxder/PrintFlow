import type { Rect, Size } from './layout.ts';

const encoder = new TextEncoder();
export const MAX_OUTPUT = 384 * 1024 ** 2;
const fmt = (value: number) => value.toFixed(6);

export class RasterPdf {
  private chunks: BlobPart[] = [];
  private offsets = [0, 0, 0];
  private pages: number[] = [];
  private length = 0;

  constructor() {
    this.push('%PDF-1.4\n%PrintFlow\n');
  }

  private push(value: string | Blob) {
    const chunk = typeof value === 'string' ? encoder.encode(value) : value;
    this.length += chunk instanceof Blob ? chunk.size : chunk.byteLength;
    if (this.length > MAX_OUTPUT) throw new Error('outputLimit');
    this.chunks.push(chunk);
  }

  private object(body: string, data?: Blob, id = this.offsets.length) {
    this.offsets[id] = this.length;
    this.push(`${id} 0 obj\n${body}`);
    if (data) {
      this.push('\nstream\n');
      this.push(data);
      this.push('\nendstream');
    }
    this.push('\nendobj\n');
    return id;
  }

  async image(pixels: Uint8Array<ArrayBuffer>, size: Size) {
    const source = new ReadableStream<BufferSource>({
      start(controller) { controller.enqueue(pixels); controller.close(); },
    });
    const data = await new Response(source.pipeThrough(new CompressionStream('deflate'))).blob();
    return this.object(`<< /Type /XObject /Subtype /Image /Width ${size.width} /Height ${size.height} ` +
      `/ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode /Length ${data.size} >>`, data);
  }

  sheet(size: Size, images: { id: number; rect: Rect }[], border: boolean) {
    const resources: string[] = [], paint: string[] = [];
    images.forEach(({ id, rect: { x, y, width, height } }, i) => {
      const name = `/Im${i}`;
      resources.push(`${name} ${id} 0 R`);
      paint.push(`q ${fmt(width)} 0 0 ${fmt(height)} ${fmt(x)} ${fmt(y)} cm ${name} Do Q\n`);
      if (border && Math.min(width, height) > 0.5) {
        paint.push(`q 0.55 G 0.5 w ${fmt(x + 0.25)} ${fmt(y + 0.25)} ${fmt(width - 0.5)} ${fmt(height - 0.5)} re S Q\n`);
      }
    });
    const data = new Blob(paint);
    const contents = this.object(`<< /Length ${data.size} >>`, data);
    this.pages.push(this.object(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${fmt(size.width)} ${fmt(size.height)}] ` +
      `/Resources << /XObject << ${resources.join(' ')} >> >> /Contents ${contents} 0 R >>`));
  }

  finish() {
    this.object('<< /Type /Catalog /Pages 2 0 R >>', undefined, 1);
    this.object(`<< /Type /Pages /Count ${this.pages.length} /Kids [${this.pages.map(page => `${page} 0 R`).join(' ')}] >>`, undefined, 2);
    const start = this.length;
    this.push(`xref\n0 ${this.offsets.length}\n0000000000 65535 f \n`);
    for (const offset of this.offsets.slice(1)) this.push(`${String(offset).padStart(10, '0')} 00000 n \n`);
    this.push(`trailer\n<< /Size ${this.offsets.length} /Root 1 0 R >>\nstartxref\n${start}\n%%EOF\n`);
    return new Blob(this.chunks, { type: 'application/pdf' });
  }
}
