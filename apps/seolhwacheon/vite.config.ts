import { defineConfig } from 'vite';

/** 설화천 is its own game. It only borrows the park's character drawings, imported from apps/client/public (never changed here). */
const previewMark = { name: 'preview-mark', transformIndexHtml: (html: string) => process.env.VITE_PREVIEW ? html.replace('<title>', '<title>[미리보기] ') : html };
export default defineConfig({ base: './', plugins: [previewMark], build: { chunkSizeWarningLimit: 1600, assetsInlineLimit: 0 } });
