# Cadastro e sessão — entrega inicial

## Escopo

`/conta` é a interface de paciente; `/profissional` é a interface profissional. Ambas usam cadastro, login e logout reais. A API Django controla validação, criação e sessão; o Next.js encaminha as chamadas. A demonstração foi isolada em `/demonstracao`, sem acesso aos dados da conta. Nenhum token de sessão ou dado da conta é gravado em localStorage.

O login utiliza o nome de usuário já suportado pelo modelo existente. E-mail não é identificador único nem endereço confirmado nesta etapa. Cadastro profissional exige CRP, especialidade e abordagem, mas não publica o perfil nem verifica o CRP no conselho. A aprovação continua administrativa no Django Admin.

Os endpoints e as instruções de origem CSRF estão no README. Não use dados pessoais ou clínicos reais neste ambiente de desenvolvimento.

## Verificações da entrega (02/12/2026)

- Backend: 24 testes com SQLite isolado, incluindo criação, senha com hash, validação, campos administrativos rejeitados, perfil profissional pendente, conflito de CRP sem usuário órfão, sessão, logout, CSRF anônimo, origem não confiável, rotação CSRF, cache e limitação de tentativas.
- Frontend: lint, TypeScript e build de produção executados.
- Integração HTTP local: página `/conta`, cadastro, login, leitura da própria conta e logout através do Next.js, com cookie HttpOnly e rotação CSRF. API temporária em SQLite, exclusivamente com dados sintéticos; não se utilizou o banco de desenvolvimento.
- A integração detectou e corrigiu um loop entre a normalização de barra final do Next.js e `APPEND_SLASH` do Django. O proxy preserva a barra final tanto na origem como no destino.
- PostgreSQL: tentativa de executar a suíte bloqueada pela conexão local em `127.0.0.1:5432` encerrada pelo serviço. A configuração foi confirmada como desenvolvimento antes da tentativa, sem exibir credenciais. O comportamento transacional ainda precisa ser validado no PostgreSQL.
- Navegador: Playwright tentou iniciar, mas o Chromium falhou por ausência de `libnspr4.so`. Layout responsivo, teclado e interações React ainda não foram validados no navegador. O smoke HTTP não substitui esses testes.

### Atualização: separação das áreas

Na entrega seguinte, os 29 testes passaram tanto com SQLite quanto com PostgreSQL local de desenvolvimento, em banco de testes separado. Isso removeu o bloqueio de PostgreSQL registrado acima. Também passaram 6 testes HTTP/SSR isolados do site público, com API fictícia, além de Ruff, lint, TypeScript, build e verificação de migrações. A limitação de Chromium permanece. Detalhes e contrato visual em `docs/public-professional-separation.md`.

## Pendências antes de produção

1. Manter a execução de `uv run python manage.py test` em PostgreSQL de desenvolvimento nas próximas alterações de dados e transações; a suíte já passou após a inicialização correta do serviço.
2. Resolver as dependências do Chromium com autorização do operador; testar desktop (1440 px), celular (390 px), teclado, erros, cadastro profissional e persistência da sessão após recarga.
3. Implementar recuperação de senha, confirmação de e-mail, consentimentos versionados e políticas de retenção. Não há envio de e-mail nesta entrega.
4. Configurar limites distribuídos e cache compartilhado, além de proteção na borda. O throttle atual é básico, por processo/IP; o proxy local pode fazer clientes distintos compartilharem limite. Cabeçalhos `X-Forwarded-For` do cliente não são aceitos como identidade.
5. Validar HTTPS, domínios, cookies, CSRF, expiração e confiança no proxy do ambiente final. Não há deploy nesta entrega.
6. Construir agenda e vínculos antes de conceder acesso a dados de atendimento. Papel de profissional não concede acesso clínico por si só.

## Autoavaliação da entrega

| Eixo | Nota | Evidência / melhoria |
| --- | --- | --- |
| Precisão | 4/5 | Testes da API e smoke HTTP passaram; falta confirmação no PostgreSQL. |
| Completude | 3/5 | Fluxo inicial implementado; validação visual bloqueada no ambiente. |
| Clareza | 4/5 | Interface distingue conta real de demonstração; mensagens precisam de avaliação com usuários. |
| Acionabilidade | 4/5 | README documenta origem CSRF e comandos; ambiente depende dos bloqueios acima. |
| Concisão | 4/5 | Mudança limitada ao acesso e proxy, sem reescrever o protótipo; formulário ainda pode ser simplificado após testes de usabilidade. |

Média: 3,8/5. Prioridades: PostgreSQL, navegador e controles pendentes de autenticação antes de operação real. A avaliação não é certificação de segurança; as limitações acima são verificáveis pelo operador.
