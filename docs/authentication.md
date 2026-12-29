# Cadastro e sessão — entrega inicial

## Escopo

### Aceites versionados — preparação documental de 28/12/2026

O operador escolheu rascunhos para revisão e aviso **sem bloquear** contas sem
manifestação, quando houver documentos aprovados. Os [rascunhos e critérios](legal/README.md)
separam concordância com termos, ciência de privacidade e consentimentos específicos.
Não há textos aprovados/publicados, histórico de aceite, endpoints ou avisos de
interface implementados por esta etapa. Não marcar contas antigas como aceitas,
não usar `policy_version` das reservas como aceite geral e não exigir rascunhos no
cadastro. A implementação técnica permanece pendente de aprovação dos documentos
aplicáveis, públicos e condições profissionais.

`/conta` é a interface de paciente; `/profissional` é a interface profissional. Ambas usam cadastro, login e logout reais. A API Django controla validação, criação e sessão; o Next.js encaminha as chamadas. A demonstração foi isolada em `/demonstracao`, sem acesso aos dados da conta. Nenhum token de sessão ou dado da conta é gravado em localStorage.

O login usa e-mail único. A confirmação do endereço habilita recuperação e avisos, sem impedir o acesso de contas antigas. A aprovação profissional continua administrativa.

## E-mails da conta e de agendamentos

### Confirmação: solicitação não significa entrega

Na confirmação autenticada, um POST sem `code` retorna HTTP 202 com `status`,
`retry_after` (segundos a partir da resposta) e `detail`:

- `queued`: novo código gravado na fila; não comprova envio ou entrega.
- `minute_limit`: nenhum novo código gerado; respeitar o intervalo informado.
- `hour_limit`: cinco códigos na janela móvel de uma hora, incluindo tentativas de envio
  malsucedidas. A resposta informa quando o mais antigo sai da janela.

Pedidos limitados não invalidam o código anterior. Conta já confirmada ou endereço diferente
do titular retorna 409, pedindo recarga, sem revelar dados de outra conta. O throttle geral
do endpoint continua podendo retornar 429 antes dessas verificações.
Recuperação de senha mantém HTTP 202 sem corpo ou indicação da existência/elegibilidade da
conta, inclusive em limites internos. Não expõe o prazo individual nem o estado da fila.

O operador comprovou recebimento e confirmação na hospedagem pela Brevo nesta sessão.
Isso valida o percurso observado, não recuperação de senha, lembretes ou entrega de todo
e-mail. Aceite do provedor (`MailJob.sent`) não significa entrega ao destinatário; uma
rejeição posterior ainda deve ser consultada no painel da Brevo. O monitor administrativo
local está descrito abaixo; integração de eventos de entrega permanece pendente.
Nunca exibir códigos na gestão ou nos logs.

Verificação deste incremento: 232 testes PostgreSQL local aprovados; SQLite 232 encontrados,
15 pulados; Ruff, migrações sem alterações, lint, typecheck, build e 19 testes públicos
aprovados. Navegador local com API fictícia: mensagens de fila, limite por minuto e por hora,
em 1440/390 px, sem overflow horizontal. Não houve envio externo novo, teste hospedado
da recuperação de senha ou deploy pelo agente.

### Monitor operacional — implementação local

`/gestao/emails` compartilha o acesso da gestão, mas consulta somente
`GET /api/v1/management/mail/`. Exige sessão ativa, `is_staff` e a permissão própria
`accounts.view_mail_monitor`; permissão de revisar profissionais não concede esse acesso.
Superusuário ativo com `is_staff` mantém as permissões nativas. Nenhuma conta existente
recebeu uma nova permissão pelo agente. A concessão deve ser revisada pelo operador.

Filtros: `status`, `account_id` (ID técnico positivo) e `page`. Página de 20 registros,
mais recentes primeiro. Contagens respeitam a conta filtrada, antes do filtro de situação.
Resposta sem cache, com ID da mensagem/conta, tipo, datas operacionais e tentativas iniciadas.
Não retorna destinatário, nome, fingerprint, código, texto, dados clínicos, IDs de consultas,
credenciais ou resposta bruta do provedor. Escritas/reenvios não são suportados (405).

| Situação | Evidência disponível |
| --- | --- |
| `queued` | Processamento agendado, sem tentativa iniciada |
| `working` | Uma tentativa foi iniciada; pode estar em andamento, em lease ou aguardando retry |
| `accepted` | `sent` registrado após aceite pelo transporte; **não comprova entrega** |
| `rejected` | Recusa definitiva capturada pelo adaptador, sem armazenar resposta externa |
| `exhausted` | Limite de tentativas transitórias esgotado |
| `discarded` | Mensagem obsoleta/inelegível ou código pendente substituído |
| `stopped` | Encerrada sem motivo registrado, inclusive registros legados |

O painel não executa fila, não garante que o processador esteja ativo e não integra webhooks
da Brevo. Datas futuras de processamento também podem ser leases técnicos. Não reclassifica
um aceite como falha pela ausência de confirmação de entrega. Códigos consumidos continuam
sendo removidos pelo fluxo de confirmação/recuperação existente: o monitor consulta registros
ainda presentes em `MailJob`, não é um histórico completo de comunicação ou auditoria.
Nova solicitação preserva a classificação de recusas antigas e descarta apenas códigos pendentes.

Migração aditiva `accounts/0006_mail_monitor`, gerada pelo Django: novo campo interno
`processing_result` e metadados da permissão. Valor vazio para registros sem evidência de motivo,
sem backfill inventado. Default também no banco para permitir INSERTs de workers anteriores.
A adição da coluna exige lock de esquema; não foi medida em volume de produção.
Aplicada somente em bancos efêmeros de teste. Antes de publicar, revisar backup/migração e
atualizar backend/processador antes do frontend. Não reverter a coluna como rollback;
se necessário, retirar a permissão de acesso ao painel e preservar os registros.

Verificação: 240 testes PostgreSQL local aprovados, incluindo autorização separada, leitura
sem efeito colateral, projeção mínima, filtros/paginação, motivos de encerramento e INSERT de
writer antigo. SQLite: 240 encontrados/15 pulados. Ruff, migrações sem alterações,
lint/typecheck/build e 33 testes frontend aprovados. Navegador com API fictícia local:
login/logout, paginação, filtro, vazio, indisponibilidade sem dados antigos e acesso negado;
1440/390 px sem overflow, foco da paginação no conteúdo e navegação por teclado. Console com
403/503 deliberados, sem exceções JavaScript observadas. Sem teste externo de envio ou deploy.

Autoavaliação deste incremento (1–5): precisão 4 (estados comprovados nos testes, sem
eventos reais de entrega); completude 4 (escopo somente leitura completo, aceite hospedado
pendente); clareza 4 (aceite/entrega e legado separados, identificação por ID exige contexto
operacional); acionabilidade 4 (rota, permissão e migração documentadas, concessão ainda
depende do operador); concisão 4 (reutiliza login/layout, painel tem avisos operacionais
extensos). Média 4,0. Melhorias prioritárias: aceite humano após publicação autorizada e
definição de integração de eventos de entrega, sem confundir esse próximo escopo com o atual.
O operador deve avaliar esta entrega como monitor interno local, não prova de entrega externa.

### Configuração operacional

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

## Endurecimento inicial — login e entrada JSON

Primeiro incremento de segurança local, sem deploy, novas dependências ou migração.
Não equivale a auditoria integral, integração de scanner ou liberação para dados reais.

### Controles implementados

- **Login:** além do limite por origem, até 10 solicitações com formulário válido por
  minuto e identificador informado, mesmo alternando IPs. E-mails usam a mesma chave
  após remoção de espaços externos e normalização de caixa; username legado mantém
  sua semântica sensível à caixa. Identificadores inexistentes recebem o mesmo limite,
  sem consulta de existência no throttle. HTTP 429 inclui `Retry-After` e `no-store`.
- O identificador vira um HMAC-SHA256 com separação de domínio antes de compor a chave
  do cache. Não se grava e-mail, username ou senha nessas chaves. Os limites existentes
  por origem e o CSRF foram preservados; não se passou a confiar em cabeçalhos do cliente.
- **JSON:** `config.parsers.BoundedJSONParser` lê no máximo 512 KiB + 1 byte antes
  de decodificar, inclusive sem `Content-Length`. Acima de 512 KiB retorna HTTP 413;
  no limite, mantém validação normal. Conta bytes de entrada, não caracteres.
  É o parser JSON padrão da API e também o parser explícito de revisão profissional.
  Três campos clínicos de 20.000 caracteres cada cabem em UTF-8; representações com
  escapes que excedam o limite em bytes continuam sendo rejeitadas.

### Limitações e impacto

O limite por identificador é **básico e não atômico**, usa o cache configurado e pode
aceitar solicitações adicionais sob concorrência. Com o cache local atual, processos
não compartilham orçamento. Rotação de identidades, aliases e ataques de volume
precisam de controles adicionais; e-mail e username legado têm orçamentos separados.
Todas as tentativas com formulário válido contam, inclusive logins corretos. O limite
temporário pode afetar o titular, mas não bloqueia permanentemente a conta nem muda
permissões. Cache compartilhado sozinho não resolve a falta de atomicidade.

O limite JSON atua ao acessar `request.data`, não antes de o servidor HTTP receber o
corpo. Não substitui limites de transporte, memória e tempo na borda/servidor. Formulários
e multipart foram preservados para compatibilidade e não recebem este novo limite;
não foi implementado upload. O webhook PayPal mantém seu processamento de bytes brutos
e o limite próprio de 128 KiB, sem alteração de assinatura ou contrato financeiro.

Impacto: consumidor de JSON acima de 512 KiB passa a receber 413; o frontend existente
envia JSON e os fluxos usuais continuam cobertos pela suíte. Não há alteração de banco,
sessões, papéis ou contratos clínicos. Nenhuma permissão administrativa foi ampliada.
Para publicar futuramente, atualizar backend e revisar os limites HTTP da infraestrutura;
não precisa coordenar migração ou atualização do frontend por causa deste incremento.
Uma eventual retirada desses controles pode ser feita por alteração pontual de código,
sem apagar cache inteiro, dados ou reverter migrações de outros incrementos. Essa retirada
reabre as lacunas e exige revisão própria; não foi executada.

### Evidência de testes

Casos em `backend/apps/accounts/test_security_hardening.py`, somente dados sintéticos:

| Garantia | Evidência |
| --- | --- |
| Alternar IP/caixa do e-mail não reinicia o orçamento; username legado e conta inexistente também têm limite | Testes de login com origens distintas, 429 antes de `authenticate` |
| Outro identificador continua utilizável e orçamento expira | Login válido com cookie HttpOnly e relógio controlado |
| Chaves do cache não contêm credenciais | Inspeção das escritas: chaves HMAC de 64 dígitos hexadecimais |
| Corpo JSON maior retorna 413, limite exato mantém validação e erro não ecoa o conteúdo | Integração com CSRF ativo |
| Leitura é limitada sem cabeçalho de tamanho; limite conta bytes e preserva textos clínicos UTF-8 | Testes diretos do parser com streams sintéticos |

RED: comando focado encontrou 8 testes, com 5 falhas esperadas antes da implementação
(400 onde os novos contratos exigiam 429/413). GREEN: os mesmos 8 testes passaram
após a correção; acrescentados mais 4 casos de privacidade e leitura limitada.

Verificação final executada em `backend/`:

```sh
uv run ruff check .
uv run python manage.py test --settings=config.test_settings
uv run python manage.py makemigrations --check --dry-run --settings=config.test_settings
```

Ruff aprovado; 258 testes encontrados, 243 executados com sucesso e 15 pulados no
SQLite; nenhuma nova migração detectada. Sem mudanças em consultas, constraints ou
transações neste incremento; PostgreSQL não foi reexecutado. Sem alterações de UI,
novo QA de navegador, medição percentual de cobertura, checkpoint Git ou deploy.
Alterações anteriores de monitor/fila/e-mails foram preservadas.

Autoavaliação (1–5): precisão 4 (testes locais, sem validação hospedada); completude 3
(primeiro incremento, não toda a segurança solicitada); clareza 4 (limites documentados,
sem avaliação do texto por usuários); ação 4 (código e regressões prontos, infraestrutura
pendente); concisão 4 (implementação curta, contrato de limitações extenso). Média 3,8.
Prioridades de melhoria: controles atômicos/distribuídos e de borda, depois revisão
dirigida dos demais fluxos sensíveis. Essas etapas não estão implementadas aqui;
o aceite do operador e uma revisão independente seguem pendentes.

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
