# Arquitetura inicial

Versão 0.1.0: monólito modular Python. `domain` contém regras puras; `api` é a borda HTTP. O domínio recebe UUID de tenant, mas ainda não há autorização ou persistência, portanto esse campo não constitui isolamento multi-tenant.

O esquema SQLAlchemy atual persiste tenants, usuários/memberships, catálogo e pedidos, com chaves estrangeiras compostas para impedir referências de produto entre tenants e chave idempotente por tenant. A migration Alembic inicial cria as tabelas. SQLite serve para testes locais; Compose prepara PostgreSQL para execução. A API verifica bearer token e membership em cada rota comercial; ainda faltam gestão de equipe, rate limiting, revogação de token e RLS. IA e canais serão adaptadores e não terão autoridade para calcular ou confirmar operações.
