# NEXORA

Plataforma de automação comercial conversacional. Codinome provisório, substituível pela configuração `NEXORA_BRAND_NAME`; disponibilidade de marca/domínio não verificada.

## Estado atual

Versão inicial `0.1.0`. O diretório entregue para esta sessão estava vazio: sem histórico Git, aplicação, banco, dependências, arquivos de ambiente ou infraestrutura. A primeira entrega estabelece a estrutura e o núcleo comercial local. Nenhuma integração externa ou infraestrutura foi provisionada.

## Desenvolvimento local

- Python 3.11 ou superior
- `python -m venv .venv`
- Windows: `.venv\Scripts\Activate.ps1`
- `python -m pip install -e ".[dev]"`
- `pytest`
- `uvicorn apps.backend.nexora.api:app --reload`
- Com Docker Compose disponível: copie `.env.example` para `.env`, troque a senha e rode `docker compose up --build`.

`GET /health` verifica o processo; `GET /health/ready` também consulta o banco. O esquema inicial está em SQLAlchemy e a migração em Alembic. Ainda não há rotas comerciais expostas: autenticação e autorização serão implementadas antes delas. Configurações locais ficam no `.env`, ignorado pelo Git.

## Marcos

Consulte [ROADMAP.md](docs/ROADMAP.md), [auditoria inicial](docs/INITIAL_AUDIT.md) e [arquitetura](docs/ARCHITECTURE.md). O legado será preservado em `legacy/` assim que for fornecido ou localizado.
