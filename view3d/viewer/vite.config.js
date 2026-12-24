import { defineConfig } from 'vite';
import { readFileSync } from 'node:fs';

// Gives the worker the WebAssembly file as text, so the built page is one file that also works offline.
const wasm = () => ({
  name: 'wasm-as-text',
  resolveId: (id) => (id == 'virtual:wasm' ? '\0wasm' : null),
  load: (id) =>
    id == '\0wasm'
      ? `export default ${JSON.stringify(readFileSync('src/gds_processor.wasm').toString('base64'))}`
      : null,
});
export default defineConfig({
  base: '',
  plugins: [wasm()],
  worker: { format: 'iife', plugins: () => [wasm()] },
});
