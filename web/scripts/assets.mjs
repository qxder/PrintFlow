import { cp, mkdir, readFile, writeFile, readdir } from 'node:fs/promises';

const root = new URL('../', import.meta.url);
const assets = new URL('public/pdf-assets/', root);
await mkdir(assets, { recursive: true });
for (const name of ['cmaps', 'standard_fonts', 'wasm', 'iccs']) {
  await cp(new URL(`node_modules/pdfjs-dist/${name}/`, root), new URL(`${name}/`, assets), { recursive: true });
}
const noticeNames = ['pdfjs-dist', 'pdf-lib', '@pdf-lib/standard-fonts', '@pdf-lib/upng', 'pako', 'tslib',
  'react', 'react-dom', 'scheduler'];
const licenses = await Promise.all(noticeNames.map(async (name) => {
  const directory = new URL(`node_modules/${name}/`, root);
  const license = (await readdir(directory)).find((entry) => /^(license|copying)(\.|$)/i.test(entry));
  if (!license) throw new Error(`Missing license for ${name}`);
  return `=== ${name} ===\n${await readFile(new URL(license, directory), 'utf8')}`;
}));
await writeFile(new URL('THIRD-PARTY.txt', assets), licenses.join('\n\n'));
await cp(new URL('../LICENSE', root), new URL('PRINTFLOW-LICENSE.txt', assets));
await cp(new URL('../examples/lecture-demo.pdf', root), new URL('demo.pdf', assets));
