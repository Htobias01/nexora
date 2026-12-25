# Changelog

## 0.1.0 — 2026-12-24

- Fundação inicial criada após confirmar que o diretório de trabalho estava vazio.
- API FastAPI com liveness e readiness de banco.
- Domínio de pedidos com Decimal e estados explícitos.
- Modelos SQLAlchemy para tenants, produtos, pedidos e itens, com restrições tenant-scoped.
- Caso de uso transacional de pedido com snapshot de preço e idempotência.
- Migração Alembic inicial e Compose para API/PostgreSQL.
- Marca e design tokens iniciais, auditoria e roadmap documentados.
- Dez testes passam em SQLite; Ruff passa. Execução Docker/PostgreSQL e migração Alembic ainda pendentes.
