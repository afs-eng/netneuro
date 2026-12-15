# Cadastro e sessão — entrega inicial

## Escopo

`/conta` é a interface de paciente; `/profissional` é a interface profissional. Ambas usam cadastro, login e logout reais. A API Django controla validação, criação e sessão; o Next.js encaminha as chamadas. A demonstração foi isolada em `/demonstracao`, sem acesso aos dados da conta. Nenhum token de sessão ou dado da conta é gravado em localStorage.

O login usa e-mail único. A confirmação do endereço habilita recuperação e avisos, sem impedir o acesso de contas antigas. A aprovação profissional continua administrativa.

## E-mails da conta e de agendamentos

Com envio ativo, cadastro ou troca de e-mail gera um código. Para confirmar ou pedir outro, entre em Meus dados ou Meu perfil. `POST /api/v1/auth/verify-email/` exige sessão e e-mail do titular. Em Esqueci minha senha, `POST /api/v1/auth/reset/` recebe `email` e retorna 202 sem indicar se existe conta. Apenas contas ativas com e-mail confirmado e senha utilizável, sem privilégios administrativos, recebem recuperação. Ambos exigem CSRF. Repita o POST com `code` e, para recuperação, `password`. Código de uso único, 8 dígitos, 15 minutos e cinco tentativas. Quem perdeu a senha antes de verificar o endereço precisa de suporte.

1. Confirmar backup e aplicar `uv run python manage.py migrate` em `backend/` (inclui `accounts/0005_email_notifications`).
2. Validar o remetente na Brevo e gerar uma [chave de API](https://app.brevo.com/settings/keys/api). Em Environment do backend e do processador, definir `BREVO_API_KEY` e `DEFAULT_FROM_EMAIL` (apenas o endereço verificado). Com a chave configurada, o envio usa HTTPS; sem ela, exige SMTP STARTTLS. Usar somente caixas de teste controladas. Não expor a chave no frontend, nos logs ou no Git.
3. Após publicar, definir `NETNEURO_MAIL_ENABLED=true` nos processos envolvidos, com o mesmo banco e a mesma chave Django. Escolher um modo de processamento:
   - Homologação gratuita (`NETNEURO_HOMOLOGATION=true`): com o comando atual do Render executado em `backend/`, o Gunicorn carrega `gunicorn.conf.py` e inicia a fila. Conferir nos logs `Fila de e-mails ativa na API de homologação.` O intervalo entre lotes é de 15 segundos. A [suspensão do serviço gratuito](https://render.com/docs/free) pode atrasar ou impedir lembretes. Para usar um processador separado, definir `NETNEURO_MAIL_IN_WEB=false` em todos os processos.
   - Testes: em `backend/`, `uv run python manage.py process_mail` processa uma única vez até 50 mensagens vencidas sem Redis. Para envio automático, executar a cada minuto em ambiente autorizado. O [Cron Job do Render](https://render.com/docs/cronjobs) é cobrado à parte.
   - Celery com Redis privado: em `backend/`, executar `uv run celery -A config worker --loglevel=warning` e uma única instância de `uv run celery -A config beat --loglevel=warning`. Beat agenda o processamento a cada 15 segundos.
4. Validar cadastro, verificação, recuperação e novo login com contas fictícias. Confirmar os endereços antes do pagamento de teste. Conferir mensagens individuais de confirmação, remarcação, cancelamento ou pedido em análise e lembrete uma hora antes, se houver antecedência. Horários de Brasília. Sem envio retroativo de eventos anteriores à ativação.

A fila no banco registra o evento na mesma transação da mudança. O processamento descarta avisos obsoletos e faz até quatro tentativas em falhas transitórias (incluindo HTTP 429). Recusas definitivas como HTTP 401 exigem correção da configuração e nova solicitação. Uma interrupção após o aceite e antes da gravação pode duplicar uma mensagem. Testes simulados não comprovam entrega externa.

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
3. Implementar consentimentos versionados e políticas de retenção.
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
