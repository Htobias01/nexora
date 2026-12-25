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
- [x] Registro de tenant/administrador, login com bearer token e autorização por membership/role.
- [x] Rotas autenticadas de catálogo e pedido com testes negativos entre tenants.
- [x] Sessões conversacionais persistentes, histórico deduplicado e carrinho com mutações idempotentes.
- [x] Versionamento otimista e detecção de gravação concorrente no estado/carrinho.
- [ ] Rate limiting, revogação de sessão, gestão de equipe/convites e RLS.
- [ ] Expiração/retention de conversas; homologação de concorrência com PostgreSQL.

## Marcos posteriores

Interface e identidade visual; atendimento e simulador; adaptadores de IA; integrações oficiais Meta e Mercado Pago em sandbox; instalação local; cloud e HA somente após persistência e consistência homologadas. Provisionamento pago, ativação real de consumidores e alterações externas críticas exigem autorização explícita.
