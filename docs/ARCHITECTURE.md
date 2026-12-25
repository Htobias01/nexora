# Arquitetura inicial

Versão 0.1.0: monólito modular Python. `domain` contém regras puras; `api` é a borda HTTP. O domínio recebe UUID de tenant, mas ainda não há autorização ou persistência, portanto esse campo não constitui isolamento multi-tenant.

Próximo passo: configurar SQLAlchemy e Alembic, persistir tenants, catálogo, sessões e pedidos com restrições e transações; em seguida, acrescentar autenticação/RBAC antes de expor operações comerciais. PostgreSQL é a persistência pretendida. IA e canais serão adaptadores e não terão autoridade para calcular ou confirmar operações.
