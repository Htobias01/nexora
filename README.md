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
- Com Docker Compose disponível: copie `.env.example` para `.env`, gere segredos aleatórios para `POSTGRES_PASSWORD` e `NEXORA_AUTH_SECRET`, e rode `docker compose up --build`.
- Para API local + frontend Next.js, siga [Desenvolvimento local](docs/DEVELOPMENT.md).

`GET /health` verifica o processo; `GET /health/ready` também consulta o banco. Para login, defina `NEXORA_AUTH_SECRET` com ao menos 32 bytes aleatórios. Cadastro público fica desligado por padrão; ative `NEXORA_ALLOW_SELF_SIGNUP=true` somente em ambiente controlado. Configurações locais ficam no `.env`, ignorado pelo Git.

Com um usuário autenticado, a API permite criar/listar produtos, registrar pedidos idempotentes, abrir/retomar sessões, anexar mensagens simuladas e alterar carrinhos persistentes. O contrato HTTP fica disponível em `/docs` quando a API estiver em execução.

## Marcos

Consulte [ROADMAP.md](docs/ROADMAP.md), [auditoria inicial](docs/INITIAL_AUDIT.md) e [arquitetura](docs/ARCHITECTURE.md). O legado será preservado em `legacy/` assim que for fornecido ou localizado.
