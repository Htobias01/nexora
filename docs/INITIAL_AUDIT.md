# Auditoria inicial — 0.1.0

Data: 2026-12-24. Diretório examinado: `D:\Hertob`.

## Estado encontrado

- Diretório sem arquivos de projeto e sem `.git` no início da sessão.
- Nenhum arquivo Python, classe `Chatbot`, estado conversacional, carrinho, dependências ou configuração de banco disponível para leitura.
- Python e Git encontrados no PATH. Docker, Terraform, OCI CLI, Node e npm não encontrados no PATH.
- Consulta WMI de hardware retornou acesso negado; capacidade física não confirmada.
- Não foi possível verificar credenciais nem recursos OCI. Nenhum serviço foi chamado ou provisionado.

## Preservação e migração

Não havia conteúdo original para copiar ou criar backup. A fundação nova fica em `apps/backend/nexora`; quando o código legado for disponibilizado, deve ser copiado para `legacy/` antes da migração e revisado módulo a módulo. O Git é inicializado nesta fundação para registrar o estado rastreável.

## Limites deste marco

A API contém apenas health check. O domínio inicial modela itens, moeda Decimal e criação de total em memória; não há persistência, autenticação, isolamento implementado, catálogo, pagamento nem integração. Esses recursos não devem ser tratados como prontos para operação comercial.

## Continuação do trabalho

O esquema SQLAlchemy e o caso de uso de criação de pedido foram adicionados depois desta auditoria inicial. Os testes exercitam SQLite em memória, snapshots de preço, unicidade/idempotência e bloqueio de referências entre tenants. O ambiente virtual criado no workspace recebeu SQLAlchemy e Ruff, mas as tentativas de instalar o conjunto inteiro ficaram incompletas; Docker e Alembic seguem sem validação de execução neste computador.
