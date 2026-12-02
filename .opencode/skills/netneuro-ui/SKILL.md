---
name: NetNeuro Interface
description: Use ao criar ou revisar interfaces com Tailwind CSS 4, shadcn/ui, Radix, formulários, tabelas, modais, acessibilidade e layout responsivo.
---

# Tailwind / shadcn/ui

1. Examine `frontend/components.json`, os tokens em `src/app/globals.css` e componentes existentes em `src/components/ui/`.
2. Consulte o shadcn MCP para componentes e exemplos oficiais. Os componentes atuais usam Radix: não migre para outra base silenciosamente ao copiar exemplos recentes.
3. Antes de instalar um componente, revise o comando, os arquivos afetados e as dependências. Rode a CLI em `frontend/`, não na raiz. Não use sobrescrita automática.
4. Reutilize `cn` de `@/lib/utils`, variantes de componentes e tokens semânticos. Tailwind é versão 4; não introduza configuração legada da versão 3 sem necessidade.
5. Preserve o estilo acolhedor verde/sálvia e a interface em português. Não reescreva todas as telas para uma mudança pequena. Migre o CSS legado gradualmente.
6. Use elementos semânticos, labels visíveis, mensagens de erro associadas e nomes acessíveis. Não comunique estado somente por cor.
7. Modais devem ter título, foco inicial, contenção de foco, fechamento por Escape e retorno do foco ao gatilho. Prefira primitivas acessíveis a implementações manuais.
8. Teste teclado, foco visível, contraste, zoom e `prefers-reduced-motion`. Não esconda conteúdo essencial para caber na tela.
9. Verifique desktop e celular, tabelas com rolagem adequada, campos longos e ausência de overflow horizontal. Use dados fictícios.
10. Execute lint/typecheck/build e registre o que realmente foi testado. Use a checklist do shadcn MCP quando disponível; ela complementa, não substitui, testes.

Referências: https://ui.shadcn.com/docs e https://tailwindcss.com/docs.
