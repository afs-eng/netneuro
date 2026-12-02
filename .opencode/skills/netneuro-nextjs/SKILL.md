---
name: NetNeuro Next.js
description: Use em rotas Next.js App Router, React, TypeScript, renderização, metadados, integração com Django e tratamento de estados de interface.
---

# Next.js / React

1. Leia `frontend/package.json`, `frontend/next.config.ts` e os componentes envolvidos. Consulte as versões resolvidas em `package-lock.json`.
2. Consulte Context7 para APIs de Next.js 16/React 19 que dependam de versão, especialmente cache, cookies e parâmetros de rotas.
3. Use Server Components por padrão; limite `'use client'` a interações e APIs do navegador. Nunca acesse `window`/localStorage durante renderização no servidor.
4. Renderize páginas públicas reais no servidor quando forem implementadas. Preserve `noindex` enquanto houver perfis fictícios; não prometa SEO a partir de uma tela de carregamento.
5. Consuma a API Django sem duplicar regras comerciais. Segredos nunca recebem prefixo `NEXT_PUBLIC_`.
6. Não compartilhe cache de dados pessoais entre usuários. Revise cache/revalidação conscientemente; trate indisponibilidade e respostas não autorizadas.
7. Tipifique contratos sem `any`, trate erros de validação, carregamento e estado vazio. Cancele buscas obsoletas quando necessário.
8. Mantenha determinismo entre servidor e hidratação: datas, locale, IDs e storage exigem tratamento explícito.
9. Não trate o seletor demonstrativo de áreas como autenticação. Migração para API real exige sessão e autorização reais antes de remover as advertências.
10. Execute lint, typecheck e build na raiz. Teste navegação, recarga e interação em desktop e celular.

Para componentes visuais, carregue `netneuro-ui`; para login e conteúdo restrito, `netneuro-security`.

Referências: https://nextjs.org/docs e https://react.dev/.
