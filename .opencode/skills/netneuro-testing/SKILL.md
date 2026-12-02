---
name: NetNeuro Testes
description: Use ao planejar testes, executar verificações, investigar regressões, testar API DRF ou explorar fluxos de interface usando Playwright.
---

# Testes e verificação

## Preparação

- Diferencie comportamento esperado, hipótese e evidência observada. Reproduza antes de corrigir.
- Utilize apenas fixtures sintéticas; nunca transcreva dados do vídeo em `aux/`.
- Não execute testes contra produção. Não exponha `.env`, cookies, corpos clínicos ou headers de autorização em logs.

## Backend

- No diretório `backend/`: execute `uv run ruff check .`, `uv run python manage.py test --settings=config.test_settings` e a verificação de migrações.
- Teste usuário anônimo, próprio usuário, outro usuário, paciente, profissional pendente/inativa/suspensa e administração conforme a operação.
- Teste campos administrativos indevidos, acesso por ID, validação, conflitos e métodos HTTP não permitidos.
- SQLite isolado agiliza testes; constraints e concorrência devem ser exercitadas também com PostgreSQL de desenvolvimento.
- Para pagamentos, teste eventos duplicados e fora de ordem, assinatura inválida, retry e ausência de efeitos colaterais duplicados.

## Navegador

- Use o MCP Playwright configurado no projeto com perfil isolado e endpoints `http://localhost:*` ou `http://127.0.0.1:*`.
- Nunca use extensão conectada ao navegador pessoal, cookies reais ou o modo de código arbitrário inseguro.
- Priorize snapshots de acessibilidade, seletores por papel/label e esperas por condições. Não use sleeps arbitrários.
- Teste busca, filtros, modal, escolha de horário, confirmação, recarga, cancelamento e estados vazios, de acordo com o escopo.
- A conclusão e o fechamento atuais são simulações, não evidências de atendimento ou pagamento real.
- Teste pelo menos desktop (1440 px) e celular (390 px), teclado e ausência de overflow horizontal. Examine erros de console.
- Capturas e traces podem conter dados sensíveis: somente dados fictícios, artefatos locais ignorados pelo Git e sem publicação automática.
- Se faltar navegador ou bibliotecas do sistema, relate a dependência. Não execute `sudo` nem desabilite sandbox silenciosamente.

## Conclusão

Informe comandos executados, resultados e limitações. Um MCP conectado não significa que o navegador conseguiu iniciar. Não declare cobertura completa ou ausência de falhas com base em um smoke test.

Referências: https://playwright.dev/docs/intro e https://www.django-rest-framework.org/api-guide/testing/.
