import { defineConfig } from 'vite';

export default defineConfig({
  base: '/PrintFlow/',
  optimizeDeps: { include: ['pdfjs-dist', 'pdf-lib'] },
  worker: { format: 'es' },
});
