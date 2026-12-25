# Segurança — estado do marco local

## Implementado

- Senhas armazenadas como PBKDF2-HMAC-SHA256, salt individual aleatório e 600 mil iterações.
- Tokens bearer assinados com HMAC-SHA256, segredo configurado por ambiente, expiração de 30 minutos e validação de assinatura.
- `NEXORA_AUTH_SECRET` precisa ter ao menos 32 bytes. Não há segredo padrão no código.
- Cadastro público desativado por padrão (`NEXORA_ALLOW_SELF_SIGNUP=false`).
- Login responde com mensagem genérica para e-mail/senha incorretos.
- Memberships associam usuário, estabelecimento e papel; handlers comerciais verificam membership a cada solicitação.
- Pedidos consultam apenas tenant autorizado; relações e restrições de banco também impedem linhas cruzadas.
- Sessões e mensagens são escopadas pelo tenant; o identificador de mensagem externa e a chave de mutação do carrinho são deduplicados.
- Sessões/carrinhos usam versionamento otimista para detectar atualizações simultâneas.
- Papéis: admin, manager, attendant, order_operator e auditor. Escrita de catálogo é restrita a admin/manager; leitura de pedidos inclui auditor.

## Limitações pendentes antes de exposição pública

- Não há rate limiting distribuído, proteção contra credential stuffing, MFA, recuperação de senha, revogação/logout, rotação automatizada de segredo nem gestão de convites/equipe.
- Sessões são tokens assinados stateless; um token comprometido continua válido até expirar.
- O painel web guarda o bearer token em `sessionStorage`, encerrando-o ao fechar a aba/sair; uma vulnerabilidade XSS ainda poderia ler o token. Migrar para cookie `HttpOnly` com CSRF adequado antes de operação pública.
- O cadastro público só deve ser ligado atrás de controles de abuso. O flag é apenas uma chave de ativação, não substitui rate limiting ou verificação de e-mail.
- Não há middleware de tenant nem Row-Level Security PostgreSQL; cada handler precisa manter filtro e autorização explícitos.
- `consumer_ref` e o conteúdo das mensagens podem conter dados pessoais. A tabela tem controle por tenant, mas criptografia de campos e política automatizada de retenção ainda não foram implementadas.
- Ainda faltam teste de vulnerabilidades, CSRF para eventual autenticação via cookie, TLS/gateway e revisão especializada.
- PostgreSQL, Alembic e Docker não foram homologados localmente neste ambiente.

Não publicar esta API para consumidores reais até fechar e validar esses controles.
