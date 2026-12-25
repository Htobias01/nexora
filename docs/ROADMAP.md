# Roadmap

## 0 — Descoberta (em andamento)

- [x] Inspecionar diretório e ferramentas locais disponíveis.
- [x] Registrar limitações e iniciar estrutura versionável 0.1.0.
- [ ] Receber/localizar código original para auditoria e preservação.
- [ ] Verificar Docker, Node e acesso OCI em ambiente autorizado.

## 1 — Fundação

- [x] Esqueleto API e regras monetárias iniciais.
- [x] Modelos SQLAlchemy, migração Alembic inicial e Compose para PostgreSQL (execução pendente neste computador).
- [x] Prontidão HTTP verifica conectividade ao banco.
- [x] Catálogo e criação transacional de pedidos com snapshot, tenant-scoping e idempotência no núcleo.
- [ ] Autenticação, RBAC e autorização HTTP multi-tenant.
- [ ] Sessões e carrinho duráveis; endpoints comerciais autenticados.

## Marcos posteriores

Interface e identidade visual; atendimento e simulador; adaptadores de IA; integrações oficiais Meta e Mercado Pago em sandbox; instalação local; cloud e HA somente após persistência e consistência homologadas. Provisionamento pago, ativação real de consumidores e alterações externas críticas exigem autorização explícita.
