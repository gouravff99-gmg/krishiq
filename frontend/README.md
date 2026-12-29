# KRISHIK frontend

React 19 + TypeScript (strict) + Vite 6 + Tailwind CSS v4 + React Router 7. zod validates every API
response; there is no mock or simulated prediction anywhere in the app code.

```
src/
  pages/        DiagnosePage (upload → result), ModelPage (classes, metrics, limitations)
  layouts/      AppLayout (header, nav, server status, footer)
  components/   UploadPanel, ResultPanel, ServerStatus, Logo
  hooks/        usePrediction (request state, stale-response guard), useApi (GET on mount)
  services/     api.ts - the only network layer (timeouts, error mapping, schema validation)
  types/        api.ts - zod schemas mirroring backend/app/schemas/prediction.py
  utils/        format.ts - percentages, client-side file pre-check
  styles/       index.css - design tokens (@theme)
  test/         Vitest + Testing Library tests and fixtures (test-only)
```

## Commands
```bash
npm install
npm run dev        # http://localhost:5173 (expects the API at VITE_API_BASE_URL)
npm run build      # typecheck + production build
npm run lint
npm test
```
Configuration: copy `.env.example` to `.env` and set `VITE_API_BASE_URL` (default `http://localhost:8000`).
