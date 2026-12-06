import type { ServerResponse } from 'node:http'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv, type ProxyOptions } from 'vite'

/**
 * Header the proxy adds when FastAPI can't be reached, so the frontend can tell
 * "backend is down" apart from a real error returned by the backend.
 * Keep in sync with PROXY_ERROR_HEADER in src/api/client.ts.
 */
const PROXY_ERROR_HEADER = 'x-document-proxy-error'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const apiBase = (env.VITE_API_BASE_URL ?? '/api').replace(/\/+$/, '')
  const proxyTarget = env.VITE_PROXY_TARGET || 'http://127.0.0.1:8000'

  // The browser calls same-origin paths such as /api/documents. Vite forwards
  // them to FastAPI as /documents, so the backend needs no CORS changes.
  // When VITE_API_BASE_URL is a full URL (https://...), no proxy is set up.
  const proxy: Record<string, ProxyOptions> | undefined =
    apiBase.startsWith('/') && apiBase.length > 1
      ? {
          [`${apiBase}/`]: {
            target: proxyTarget,
            changeOrigin: true,
            rewrite: (path) => path.slice(apiBase.length),
            configure: (server) => {
              server.on('error', (_error, _request, response) => {
                // `response` is an HTTP response for normal requests (a socket for WebSockets).
                if (!('writeHead' in response)) return
                const httpResponse = response as ServerResponse
                if (httpResponse.headersSent) return
                httpResponse.writeHead(502, {
                  'Content-Type': 'application/json',
                  [PROXY_ERROR_HEADER]: 'backend-unreachable',
                })
                httpResponse.end(
                  JSON.stringify({ detail: `Could not reach the backend at ${proxyTarget}.` }),
                )
              })
            },
          },
        }
      : undefined

  return {
    plugins: [react()],
    server: { port: 5173, proxy },
    preview: { port: 4173, proxy },
  }
})
