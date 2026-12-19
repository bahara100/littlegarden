import { defineConfig } from 'vite';

/** 설화천 is its own game. It only borrows the park's character drawings, imported from apps/client/public (never changed here). */
export default defineConfig({ base: './', build: { chunkSizeWarningLimit: 1600, assetsInlineLimit: 0 } });
