import vue from '@vitejs/plugin-vue';
import { defineConfig } from 'vitest/config';

const BACKEND_ORIGIN = 'http://127.0.0.1:8000';
const PREVIEW_HOST = '127.0.0.1';
const PREVIEW_PORT = 4173;
const CONTENT_SECURITY_POLICY =
  "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'";

const API_PROXY = {
  '/api': {
    target: BACKEND_ORIGIN,
    changeOrigin: false,
  },
};

export default defineConfig({
  plugins: [vue()],
  build: {
    // Never inline assets as data: URIs: the CSP allows fonts only from 'self'.
    assetsInlineLimit: 0,
  },
  server: {
    proxy: API_PROXY,
  },
  preview: {
    host: PREVIEW_HOST,
    port: PREVIEW_PORT,
    strictPort: true,
    proxy: API_PROXY,
    headers: {
      'Content-Security-Policy': CONTENT_SECURITY_POLICY,
      'Referrer-Policy': 'no-referrer',
    },
  },
  test: {
    environment: 'jsdom',
    include: ['tests/component/**/*.spec.ts'],
  },
});
