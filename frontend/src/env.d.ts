/// <reference types="vite/client" />

// Environment variables the browser code reads. Only names starting with VITE_
// are exposed to the browser; see .env.example.
interface ImportMetaEnv {
  readonly VITE_API_BASE_URL?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
