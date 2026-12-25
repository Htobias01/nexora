# Design system — fundação 0.1.0

Tokens CSS em `assets/brand/tokens.css` centralizam cores, tipografia, espaçamento e raios básicos nos temas escuro e claro. Os nomes e códigos seguem a paleta inicial solicitada; acessibilidade ainda não foi auditada formalmente.

## Regras iniciais

- Usar `--nx-*` em componentes, sem repetir valores de paleta localmente.
- Reservar cor de estado para significado consistente: sucesso, atenção, erro e informação.
- Foco de teclado deve ser visível; controles precisam de rótulo acessível.
- Preferir espaçamento da escala de tokens e transições curtas que respeitem `prefers-reduced-motion`.
- Inter é a fonte preferida; a pilha local oferece fallback e não depende de CDN.

Ainda não existem componentes React, breakpoints de produto, navegação, tabelas, modais ou documentação visual interativa. Dependem do marco de frontend; Node não está instalado no ambiente detectado.
