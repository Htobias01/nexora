# Desenvolvimento local

## Requisitos

- Python 3.11+
- Node.js 24 LTS ou superior compatível
- npm incluído com Node

## API local com SQLite de desenvolvimento

No PowerShell, a partir da raiz do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
$env:NEXORA_DATABASE_URL = "sqlite:///./nexora-dev.sqlite3"
$env:NEXORA_AUTH_SECRET = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(48))
$env:NEXORA_ALLOW_SELF_SIGNUP = "true"
$env:NEXORA_AUTO_CREATE_SCHEMA = "true"
python -m uvicorn apps.backend.nexora.api:app --reload
```

`NEXORA_AUTO_CREATE_SCHEMA=true` existe para desenvolvimento local. Implantação deve aplicar migrations Alembic. O banco SQLite local é descartável e não valida concorrência real PostgreSQL.

## Frontend

Em outro terminal, na raiz:

```powershell
Set-Location apps/frontend
npm install
npm run dev
```

Abra `http://localhost:3000`. A configuração Next encaminha `/api/backend/*` ao backend em `http://127.0.0.1:8000`; use `NEXORA_API_URL` para escolher outro endereço de API.

Para criar o primeiro workspace local, o backend precisa estar com `NEXORA_ALLOW_SELF_SIGNUP=true`. Em ambientes compartilhados ou públicos, mantenha o cadastro desligado até implementar rate limiting e controles de abuso.

Scripts: `npm run typecheck`, `npm run lint` e `npm run build`. O primeiro build pode demorar enquanto pacotes são baixados.
