/// <reference types="vitest/config" />
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { fileURLToPath } from 'node:url';

const here = fileURLToPath(new URL('.', import.meta.url));
const demoTexts = fileURLToPath(new URL('../demo/texts', import.meta.url));
const demoAnalysis = fileURLToPath(new URL('../demo/analysis', import.meta.url));
const demoStyle = fileURLToPath(new URL('../demo/style', import.meta.url));
const demoPage = fileURLToPath(new URL('../demo/legislative-red-team.html', import.meta.url));

export default defineConfig({
  plugins: [react()],
  server: {
    // The development fixtures (src/fixture/) read demo analyses, their texts and their styled
    // lines from demo/, and the built demo page for the pattern library's cue phrases. Only
    // those are opened.
    fs: { allow: [here, demoTexts, demoAnalysis, demoStyle, demoPage] },
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    include: ['src/**/*.test.ts', 'src/**/*.test.tsx'],
  },
});
