# NEXORA Frontend

Next.js App Router, React e TypeScript. O frontend encaminha chamadas `/api/backend/*` à API configurada em `NEXORA_API_URL` (padrão `http://127.0.0.1:8000`).

```powershell
npm install
npm run dev
```

Abra `http://localhost:3000`. Para cadastro local, o backend precisa usar SQLite de desenvolvimento, configurar `NEXORA_AUTH_SECRET` e permitir `NEXORA_ALLOW_SELF_SIGNUP=true`. O token de acesso fica em `sessionStorage` no navegador e é apagado ao sair ou ao receber 401.

Scripts: `npm run typecheck`, `npm run lint`, `npm run format` e `npm run build`.
