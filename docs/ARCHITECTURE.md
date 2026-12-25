# Arquitetura inicial

Versão 0.1.0: monólito modular Python. `domain` contém regras puras; `api` é a borda HTTP. O domínio recebe UUID de tenant, mas ainda não há autorização ou persistência, portanto esse campo não constitui isolamento multi-tenant.

O esquema SQLAlchemy atual persiste tenants, catálogo e pedidos, com chaves estrangeiras compostas para impedir referências de produto entre tenants e chave idempotente por tenant. A migration Alembic inicial cria essas tabelas. SQLite serve para testes locais; Compose prepara PostgreSQL para execução. Não há autenticação/RBAC nem rotas de negócio expostas ainda, então o modelo não equivale a isolamento completo da API. IA e canais serão adaptadores e não terão autoridade para calcular ou confirmar operações.
