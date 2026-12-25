# Arquitetura inicial

Versão 0.1.0: monólito modular Python. `domain` contém regras puras; `api` é a borda HTTP. O domínio recebe UUID de tenant, mas ainda não há autorização ou persistência, portanto esse campo não constitui isolamento multi-tenant.

O esquema SQLAlchemy atual persiste tenants, usuários/memberships, catálogo, pedidos, sessões conversacionais, mensagens e carrinhos. Chaves estrangeiras compostas impedem referências de produto entre tenants. Mensagens de provedor e mutações de carrinho são deduplicadas; sessões e carrinhos usam versão otimista para detectar gravações concorrentes. SQLite serve para testes locais; Compose prepara PostgreSQL para execução. A API verifica bearer token e membership em cada rota comercial; ainda faltam gestão de equipe, rate limiting, revogação de token e RLS. IA e canais serão adaptadores e não terão autoridade para calcular ou confirmar operações.
