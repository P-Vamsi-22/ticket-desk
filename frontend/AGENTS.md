# AGENTS.md – ticket-ui

Rules for any AI assistant (Claude, Cursor, Windsurf, OpenCode) working in this repo.

## Stack
- React 19 + Vite + TypeScript (strict)
- Backend: Day 10 ticket-api (FastAPI), base URL from `VITE_API_URL`

## Commands
- Install: `npm install`
- Run: `npm run dev` (port 5174; backend on 8001)
- Type-check + build: `npm run build`
- Lint: `npm run lint`

## Folder structure (must follow)
```
src/
  api/         all HTTP calls – the ONLY place that uses fetch (client.ts + one file per resource)
  types/       shared TypeScript types matching the API schemas
  hooks/       reusable hooks (routing, data helpers)
  components/  small reusable UI pieces (badges, messages, form fields) – no API calls
  pages/       one component per screen – composes components, hooks and api
  utils/       small pure helpers (formatting, a11y ids)
  App.tsx      layout + routing only
```

## Conventions
- One component per file, PascalCase file names; split a component that grows past ~150 lines.
- No direct DOM manipulation; every list item has a stable `key`.
- Every form field has a visible `<label>`; errors use `aria-invalid` + `aria-describedby`.
- Every screen that loads data shows loading, empty and error states.
- API base URL only from `import.meta.env.VITE_API_URL` – never hardcoded in components.
- Validate forms on the client for UX, and show server errors (404, 409, 422) – the server is the final check.
- Text contrast must pass WCAG AA (Lighthouse accessibility ≥ 90).
- No new dependencies without asking.
