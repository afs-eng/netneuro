# Asaas — integração incremental

## Decisão e limites

O usuário escolheu o Asaas nesta conversa para o recebimento pela plataforma e
repasse mensal às profissionais por Pix, condicionado à nota fiscal aprovada.
Isso não autoriza contratação, criação de conta, movimentação real, deploy ou
substituição imediata do PayPal Sandbox existente.

**Estado: Pix e confirmação server-side implementados para sandbox local e
homologação hospedada explícita, com DEBUG desligado na hospedagem.**
Webhook autenticado e conciliação por comando implementados, ainda sem validação
externa do webhook. Não há cadastro de chaves Pix, extrato profissional, aprovação
fiscal, agendador de repasses ou transferência integrada ao produto.

## Cliente individual por paciente — incremento local

Usuário autorizou o cadastro individual aproveitando o CPF informado no cadastro
da NetNeuro, sem pedi-lo novamente no fluxo normal. **Implementado para Sandbox;
não habilita dinheiro real.** Migração aditiva
`patients/0013_asaassandboxcustomer`, gerada pelo Django, sem backfill, alterações
em pacientes ou atualização de cobranças antigas. Aplicação no Render confirmada
pelo trecho de log fornecido pelo operador.

**Atualização de 27/12/2026:** após a entrega local, o operador forneceu o log de
aplicação da migração `0013` no Render, com build bem-sucedido.
Isso não comprova o fluxo funcional com o provedor;
o registro atual e o roteiro de aceite estão na seção seguinte.

### Aceite hospedado — registro em 27/12/2026

**Situação: parcial, aguardando execução autenticada pelo operador.**
O agente não acessou o banco, Render ou painel Asaas, não recebeu credenciais e
não criou contas/clientes/cobranças remotos. As regras locais limitam Playwright
a serviços locais e dados fictícios; não usar sessão pessoal ou ler `.env` para
contornar essa fronteira. A autorização desta etapa permite preparar/registrar
evidências, não transforma teste pendente em teste executado.

| Item | Situação | Evidência / limite |
| --- | --- | --- |
| Migração `0013` | Confirmada por log fornecido pelo operador | `Applying patients.0013_asaassandboxcustomer... OK` |
| Build do backend | Confirmado por log fornecido pelo operador | `Build successful` no mesmo trecho |
| Nova versão em execução | Pendente de confirmação | O trecho da `0013` termina no build; não comprova inicialização nem commit servido |
| Cliente individual novo | Pendente | Falta relato/observação do cadastro fictício no painel Sandbox |
| Cobrança no cliente correto | Pendente | Falta comparar cobrança e cliente privadamente no painel |
| Reutilização do cliente | Pendente | Falta segunda cobrança elegível no mesmo cliente, sem duplicação |
| Regularização de conta antiga | Pendente | Falta concluir o vínculo em Meus dados e conferir cobrança posterior |
| Confirmação automática/webhook neste fluxo | Falhou na tentativa relatada; correção local testada, aceite remoto pendente | Operador apresentou HTTP 400 e “Notificação inválida”; consulta confirmada por verificação manual |

`Pendente` significa ausência de evidência externa, não reprovação. A falha do
webhook relatada posteriormente está detalhada abaixo. Os testes locais anteriores permanecem
registrados separadamente e não são repetidos ou contados como aceite hospedado.

#### Incidente: ID de evento com ampersand — correção local em 27/12/2026

Operador informou cadastro do webhook Sandbox e configuração privada do token no
Render. Captura dos logs mostrou entregas `PAYMENT_RECEIVED` rejeitadas com HTTP
400, resposta “Notificação inválida” e penalização da fila. A verificação manual
confirmou a consulta e sua exibição para a profissional, segundo relato/capturas.
Nenhum acesso remoto foi feito pelo agente e nenhum identificador ou corpo do
evento fornecido pelo operador foi copiado para fixtures ou documentação.

Causa reproduzida localmente: `asaas_views.py` reutilizava a validação de IDs de
cobrança para o ID opaco do evento, rejeitando o caractere `&` presente no formato
recebido. Correção separa `EVENT_IDENTIFIER`, aceitando esse caractere sem remover
ou transformar o ID. Mantém limite de 128 caracteres, rejeição de whitespace,
controles, Unicode e separadores de caminho; IDs de cobrança/cliente seguem
inalterados. Autenticação, consulta server-side e deduplicação não foram relaxadas.
Não requer migração ou nova dependência da aplicação.

Evidência TDD em `apps.patients.test_asaas_updates` (dados sintéticos): antes da
correção, 17 testes executados, com três falhas esperadas por HTTP 400 nos cenários
com `&`; após a correção, os mesmos 17 passaram. Acrescentado também cenário de
reentrega após verificação manual, sem duplicação de recibo/evento de confirmação.
Os cinco testes novos cobrem ID com `&`, preservação/deduplicação, retry após falha,
limites/entradas inválidas, ID de cobrança ainda restrito e recuperação após o
botão manual. Validação final:

- `uv run python manage.py test --settings=config.test_settings`: 355 testes,
  335 aprovados e 20 pulados (SQLite isolado; transporte Asaas simulado).
- `uv run ruff check .`: aprovado.
- `uv run python manage.py makemigrations --check --dry-run --settings=config.test_settings`:
  nenhuma mudança detectada.
- `git diff --check`: aprovado.

Sem alteração em SQL, constraints ou transações; PostgreSQL não foi executado
nesta correção. Cobertura percentual não medida. Sem commit/push/deploy ou chamada
ao provedor pelo agente. Mudanças documentais anteriores foram preservadas.

**Próximo passo, somente após publicação autorizada da correção:** confirmar versão
ativa, verificar estado da fila e reentrega no painel Sandbox. Não remover eventos
da fila nem desativar autenticação para contornar o erro. Reentrega da cobrança já
confirmada manualmente valida aceitação/deduplicação, mas não comprova confirmação
automática: para esse aceite ainda será necessário um novo cenário fictício dentro
do prazo, sem usar Verificar Pix ou conciliação, com confirmação na interface e
entrega HTTP 200. Nenhum desses passos remotos foi executado nesta correção local.

#### Roteiro do operador — somente dados fictícios

1. Confirmar no deploy correspondente a esta entrega a versão/commit servido e a
   mensagem de serviço ativo. Na interface publicada, conferir que a seção
   **Meus dados → Cadastro para Pix · Sandbox** está disponível para paciente com
   cadastro completo. Não reenviar migração ou disparar novo deploy só para testar.
2. Criar **uma nova conta adulta fictícia**, com CPF de teste válido e não utilizado
   por outra conta da NetNeuro. Não criar o cliente manualmente no painel Asaas.
   Conferir se aparece **Cadastro individual vinculado** sem nova pergunta de CPF.
   No painel **Sandbox**, confirmar cliente com o nome fictício informado; só o
   nome não serve como prova de que a cobrança foi associada corretamente.
3. Reservar um horário futuro elegível e gerar o Pix de R$ 100. Comparar privadamente
   o identificador da cobrança mostrado na NetNeuro com a cobrança no painel,
   confirmando que pertence ao cliente novo, e não ao cliente compartilhado legado.
   Repetir a preparação na mesma reserva deve manter a cobrança, não criar outra.
4. Usar a simulação de pagamento do **Sandbox**, antes da expiração da reserva
   (no máximo 15 minutos e limitada ao início da sessão). Não usar aplicativo de
   banco ou dinheiro real. Atualizar a lista na NetNeuro **sem Verificar Pix e sem
   comando de conciliação**. Conferir consulta confirmada e, no painel, a entrega
   correspondente do webhook com resposta de sucesso. Não compartilhar o corpo
   ou headers dessa entrega. Se expirar, interromper o cenário: pagamento tardio
   pode ir para análise, não deve ser apresentado como falha do cadastro.
5. Na mesma conta, reservar outro horário permitido, sem sobreposição, e gerar
   outra cobrança. Comparar privadamente se usa o **mesmo cliente** da primeira,
   sem novo pedido de CPF ou cliente duplicado. Esse cenário verifica reutilização;
   não é necessário simular o pagamento da segunda cobrança para este critério.
6. Em conta antiga **fictícia** completa sem vínculo individual, abrir **Meus dados**
   e regularizar uma vez com o mesmo CPF do cadastro. Conferir vínculo pronto,
   recarregar e verificar que não pede CPF novamente. Nova cobrança deve usar esse
   cliente; cobrança anterior deve manter o cliente histórico. Não editar CPF em
   banco/admin nem excluir clientes, intenções, pacientes ou reservas para forçar
   resultado. Se já houver vínculo incerto, usar **Verificar vínculo Pix** e relatar
   o estado; não criar cliente manualmente para tentar recuperá-lo.

Se houver erro ou resultado divergente, parar o cenário e relatar somente etapa,
código técnico de erro (se disponível), horário UTC e resultado esperado/observado
sem dados pessoais. Não repetir cadastros nem recriar cobranças às cegas.

#### Retorno mínimo para registrar as evidências

Enviar somente resultados e horário UTC aproximado, sem CPF, e-mail, nome real,
QR/copia-e-cola, URL com identificadores, IDs externos, segredos, cookies, headers
ou corpos de webhook. Capturas são opcionais e precisam estar sanitizadas.

```text
Horário UTC aproximado:
Nova versão ativa / commit conferido:
Cadastro novo → vínculo individual pronto sem repetir CPF: sim / não / não testado
Cobrança ligada ao cliente novo correto: sim / não / não testado
Repetir preparação mantém a mesma cobrança: sim / não / não testado
Consulta confirmada sem Verificar Pix ou conciliação: sim / não / não testado
Entrega correspondente do webhook com sucesso: sim / não / não testado
Segunda cobrança usa o mesmo cliente: sim / não / não testado
Conta antiga regularizada e vínculo preservado após recarga: sim / não / não testado
Nova cobrança da conta antiga usa o cliente individual: sim / não / não testado
Cobrança anterior preservou o cliente histórico: sim / não / não testado
Falha observada (somente etapa e código técnico):
```

Atualizar cada item com sua fonte (relato do operador ou evidência observada), sem
generalizar um caso aprovado para todo o sistema. Enquanto houver item pendente,
não declarar aceite integral nem liberar Live. Backup/restauração continuam sem
comprovação; o sucesso da migração não comprova capacidade de recuperação.

### Contrato e proteção dos dados

- No autocadastro adulto completo e na conclusão de um cadastro incompleto,
  `PatientContactInput` valida o CPF, conserva seu digest como antes e mantém os
  dígitos apenas em memória pelo tempo da requisição. Após o commit da conta/perfil,
  um callback tenta vincular o cliente ao Sandbox, sem manter locks durante a rede.
  Rollback/duplicidade do cadastro local não envia cliente ao provedor.
- Saída para `POST /v3/customers`: somente `name`, `cpfCnpj`, referência UUID aleatória
  e `notificationDisabled=true`. Não envia e-mail, telefone, data de nascimento,
  profissional, diagnóstico, observações ou dados clínicos. A tela de cadastro
  informa essa finalidade e exige dados fictícios neste ambiente.
- `AsaasSandboxCustomer` associa um paciente a uma referência e, após validação,
  a um `cus_...` único. A tabela é exclusiva de Sandbox: não será reutilizada em
  Live. Não persiste CPF em claro, corpos de resposta ou mensagens do provedor.
  A resposta deve corresponder à referência e ao digest do CPF do próprio paciente,
  com ID de cliente válido e sem exclusão. Não escolhe cliente por nome.
- Consulta prévia e recuperação usam `GET /v3/customers?externalReference=...&limit=2`.
  CPF não vai na URL. Exige resultado único e completo (`hasMore=false`), nunca
  escolhe o primeiro de vários resultados nem adota automaticamente cliente manual.
  A referência não é uma chave de idempotência garantida pelo Asaas; a proteção
  depende também da intenção durável e do lock local.
- Estados: `new`, `creating`, `uncertain`, `rejected`, `ready`. Antes de enviar POST,
  grava `creating` sob lock. Depois de timeout, interrupção ou resposta divergente,
  repetições fazem somente GET. Lista vazia não autoriza reenviar um POST incerto.
  Somente `new` ou rejeição estruturada explícita podem iniciar criação após
  confirmar busca vazia e possuir o CPF validado na requisição corrente.
- A conta local permanece criada se o PSP falhar; o callback registra somente uma
  categoria técnica sanitizada. Não há CPF em Celery, cache ou armazenamento do
  navegador e não há retry automático com documento persistido. Se falhar antes
  de enviar ou for recusado, a regularização excepcional pode exigir o mesmo CPF
  uma vez. Se a tentativa ficar incerta e nenhuma correspondência aparecer, requer
  análise do suporte; não há botão para apagar intenção e criar outra às cegas.
- Não sincroniza alterações posteriores de nome/documento com o provedor, não
  permite editar CPF já cadastrado e não comprova identidade/titularidade real.

### Contas antigas e cobrança

`GET/POST /api/v1/me/payments/asaas/sandbox/customer/` é exclusivo do próprio paciente
ativo, sem aceitar IDs de paciente, cliente ou ambiente pelo navegador. GET é
somente leitura local, não chama o Asaas; retorna `environment`, `enabled` e
`status` (incluindo `missing` se não há intenção). POST exige sessão/CSRF, aplica o
limite `profile_edit` existente e aceita apenas `{}` para recuperar ou `{"cpf": ...}`
para regularizar. Não devolve documento, referência ou ID externo; respostas sem cache.
Administração, profissional e responsável não ganham acesso em nome de terceiros.

Em `/conta/dados`, **Cadastro para Pix · Sandbox** mostra o estado. Para contas
antigas completas, informar o mesmo CPF uma vez cria o vínculo; o hash antigo
sozinho não permite transmitir o documento. Contas sem CPF primeiro concluem o
autocadastro já existente. Informar um CPF diferente não substitui o anterior.
Resultado incerto oferece **Verificar vínculo Pix**, sem campo CPF. Vínculo pronto
não volta a pedir CPF e permanece após recarga. O campo é limpo após envio,
inclusive em erro, e o foco vai para o resultado. Sem modo Sandbox, não há envio.

Novas intenções Pix exigem vínculo individual `ready`. Não fazem fallback para
`ASAAS_SANDBOX_CUSTOMER_ID`, que virou configuração legada opcional e não controla
mais a disponibilidade geral. Intenções/cobranças já existentes preservam seu
`customer_id`: podem continuar sendo preparadas, verificadas e conciliadas mesmo
sem vínculo individual, sem reescrever histórico ou emitir outra cobrança.
PayPal, preço, reserva, webhook, estorno/análise e repasse mensal não foram alterados.

### Critérios de aceite

| Critério | Dado / Quando / Então | Verificação |
| --- | --- | --- |
| CI-01 | Cadastro adulto válido / commit / usa CPF original para criar cliente sem nova pergunta | Teste de cadastro e callback pós-commit |
| CI-02 | Dois pacientes, inclusive homônimos / vincular / IDs e referências distintos | Teste de isolamento e constraints |
| CI-03 | Duas solicitações ou timeout / repetir / no máximo um POST incerto, recuperação por GET único | Concorrência PostgreSQL e testes de recuperação |
| CI-04 | CPF divergente, ambiente Live, outro ator ou sem CSRF / solicitar / bloqueia sem rede | Testes negativos da API/transporte |
| CI-05 | Conta antiga completa / regularizar próprio CPF / reaproveita vínculo; cobrança antiga preservada | API, checkout e QA desktop/celular |
| CI-06 | Falha do PSP ou rollback local / registrar / conta não se perde; rollback não envia | Testes de falha e transação |

### Cuidados de operação e aceite

1. A aplicação da `0013` já foi relatada pelo operador com log. Não reaplicá-la ou
   fazer novo deploy por inferência. Alterações futuras exigem revisão/autorização
   específica de commit/push/deploy/migração e confirmação de backup/recuperação.
2. Coordenar os processos de cadastro/checkout: não manter escritores antigos
   criando cobranças com cliente compartilhado durante a ativação. Migração somente
   cria tabela nova; não altera CPFs nem cobranças existentes. Reverter aplicação
   ao código antigo faria novas cobranças voltarem ao cliente compartilhado; isso
   exige decisão operacional, não rollback automático do banco ou exclusão da tabela.
3. Manter chave Sandbox, DEBUG falso, homologação/HTTPS/CSRF e bloqueio clínico
   anteriores. A chave precisa de permissões para ler/criar clientes além das
   permissões já usadas em cobranças. Não trocar conta Sandbox nem reutilizar seus
   IDs em produção. Nenhum valor de configuração foi lido ou alterado pelo agente.
4. Em conta nova fictícia, confirmar o cliente com o nome informado, gerar duas
   cobranças em reservas elegíveis distintas e comprovar o mesmo `cus_...` no painel
   privado. Não fornecer CPF, chave ou corpo de resposta no chat. Testar também conta
   antiga regularizada e confirmar pagamento por webhook sem **Verificar Pix**.
5. Não enviar pacientes reais ao Sandbox. Produção ainda exige desenho de Live
   separado, revisão de privacidade/retenção, segurança operacional, recuperação,
   observabilidade e regras financeiras pendentes; não basta trocar a chave.

Referências técnicas: [cadastro](https://docs.asaas.com/docs/criando-um-cliente),
[listagem](https://docs.asaas.com/reference/listar-clientes),
[notificações](https://docs.asaas.com/docs/notificacoes).

### Evidências locais

Testes escritos antes da implementação falharam por ausência do modelo de vínculo
e do parser frontend. Suítes finais e QA registrados em `docs/retomada.md`.
Transporte simulado, dados sintéticos e PostgreSQL descartável local; nenhum envio
ao Asaas, acesso ao banco remoto ou consulta de pacientes existentes. Revisão pelo
mesmo agente, não revisão independente. Não foi medida cobertura percentual.

## Rastreabilidade e retomada da conciliação — 26/12/2026

**Atualização relatada pelo operador após esta entrega:** o push de `2def129`
disparou deploy no Render e o log compartilhado confirmou
`Applying patients.0012_asaas_verification_tracking... OK`. O operador também
relatou uma consulta confirmada após simulação Sandbox; não ficou comprovado se
esse caso ocorreu sem verificação manual. As evidências históricas abaixo refletem
o momento da entrega local, não o estado atual da hospedagem.

**Implementação local, sem publicação ou acesso ao provedor.** Migração aditiva
`patients/0012_asaas_verification_tracking` gerada pelo Django e aplicada somente
em bancos descartáveis de testes. Implantação futura exige backup/restauração,
revisão e coordenação da migração com os processos da nova versão; não manter
escritores antigos durante essa mudança. Nenhum banco persistente foi migrado.

### Contrato operacional

- `check_attempts`: número de verificações iniciadas de uma cobrança conhecida,
  depois do gate Sandbox. Preparar/recuperar código Pix não incrementa este contador.
- `last_checked_at`, `last_check_result` e `last_check_source`: resultado técnico
  da tentativa mais nova iniciada, quando concluída, nas origens `manual`, `webhook`
  ou `reconciliation`. Uma resposta antiga não sobrescreve uma tentativa mais nova.
  Se a tentativa nova ainda está em andamento, conserva-se a última informação
  concluída disponível; a conclusão antiga concorrente é ignorada. Não é uma tabela
  de auditoria de todas as tentativas. Interrupção do processo pode aumentar o
  contador sem novo resultado; não há watchdog ou recuperação automática instalada.
- Resultados: `pending` (provedor ainda não informa recebimento), `received`,
  `review`, `refunded`, `uncertain` (criação sem confirmação única), `divergent`
  (dados incompatíveis) e `unavailable` (indisponibilidade/configuração/sincronização).
  São categorias internas, nunca texto bruto, corpo ou credencial do provedor.
- O resultado de uma consulta ao provedor é separado do histórico financeiro:
  observar `PENDING` depois de um recebimento não cria novo recibo nem apaga o
  anterior. Estorno/análise persistente continua bloqueado conforme o contrato.
- Webhook inválido, desconhecido ou duplicado já processado não é uma nova
  verificação da cobrança. Eventos aceitos continuam deduplicados como antes.

Na gestão, a listagem e o detalhe acrescentam os campos
`asaas_last_checked_at`, `asaas_last_check_result`, `asaas_last_check_source`,
`asaas_check_attempts` e `asaas_pending_reason`. São exclusivos do endpoint
administrativo existente; não expõem cliente, identificador externo ou respostas
do Asaas. A permissão `patients.view_consultation_queue` não foi ampliada.

Criação com intenção persistida mas sem `payment_id` e sem rejeição explícita entra
como `uncertain`, mesmo antes da primeira verificação; pode aparecer brevemente
durante a criação em curso. Falhas `unavailable`, `divergent` e `uncertain` também
entram em `payment_review`, sem alterar `needs_review` ou o pagamento histórico.
Criação rejeitada explicitamente, ou simples espera de pagamento, não entra por si
só. Ao desaparecer a falha técnica em nova verificação, o item sai se não houver
outra pendência. Alertas financeiros e solicitações existentes não são liberados.

### Execução manual autorizada

Em `backend/`, **somente no ambiente Sandbox explicitamente autorizado**:

```sh
# Varredura normal, incluindo cobranças já recebidas para identificar estornos:
uv run python manage.py reconcile_asaas_sandbox --limit 100 --after-id 0

# Recuperar falhas anteriores, independentemente do cursor avançado da varredura:
uv run python manage.py reconcile_asaas_sandbox --retry-failures --limit 100 --after-id 0
```

Saída: `verificados`, `aguardando`, `recebidos`, `em_analise`, `estornados`,
`falhas` e `after_id`. `verificados` conta consultas concluídas sem erro técnico;
`recebidos` não é quantidade de novos recibos nem prova de confirmação da consulta.
Recebimentos tardios inelegíveis são classificados como análise. Espera normal
não causa saída não zero; falha técnica causa erro e a mensagem de retomada.

O cursor usa o ID interno da intenção Asaas, não o ID da consulta, e avança até
o último item examinado, inclusive se houve falha. Continue os lotes pelo cursor
retornado; uma página vazia termina a passagem. **Em toda nova passagem de
recuperação comece `--retry-failures --after-id 0`**: apenas continuar o cursor
normal não revisita falhas anteriores. O filtro de retomada inclui falhas técnicas
e criações incertas, não os alertas financeiros já classificados. Estes continuam
na fila para procedimento específico ainda não implementado.

As duas formas consultam cobranças existentes e podem atualizar o estado local;
nunca criam cobrança, captura, devolução ou transferência. Não executar como
simples diagnóstico. Não foi instalado scheduler/Celery Beat, job remoto ou botão
administrativo que acione a conciliação.

### Critérios e evidências locais

| Critério | Cenário Dado/Quando/Então | Verificação |
|---|---|---|
| CA-01 | Dada cobrança pendente, quando conciliada, então registra espera sem recibo nem análise financeira automática. | `test_pending_is_tracked_without_becoming_financial_review` |
| CA-02 | Dado lote com falha no primeiro item, quando avançado e retomado do zero no modo de falhas, então os demais são processados e o primeiro recuperado sem novo POST. | `test_failure_is_retried_independently_of_advanced_scan_cursor` |
| CA-03 | Dadas criação incerta/falha técnica, quando a equipe autorizada lê a fila, então vê motivo/última verificação; outras contas não acessam nem há dados externos. | `PixQueueTests` |
| CA-04 | Dadas três fontes concorrentes, quando verificam o mesmo pagamento, então há um recibo e uma confirmação, com três tentativas contabilizadas. | `test_webhook_manual_and_reconciliation_share_one_receipt_and_track_attempts` (PostgreSQL) |
| CA-05 | Dado resultado antigo atrasado, quando termina, então não sobrescreve a verificação mais nova ou apaga recebimento. | `test_old_attempt_cannot_replace_newer_result_or_financial_state` |

Testes escritos antes do código falharam pela ausência dos campos, categorias e
inclusão da criação incerta na fila. Após implementação: **330 testes PostgreSQL
aprovados** em contêiner local descartável, sem `.env` e com integrações simuladas;
SQLite: 330 encontrados, 311 aprovados/19 pulados, sem equivalência de locks.
Ruff e checagem de migrações aprovados. Comandos de verificação: os de `AGENTS.md`,
com `--settings=config.test_settings` para SQLite e configuração PostgreSQL
explicitamente isolada para a suíte completa.

Frontend: `npm run lint`, `npm run typecheck`, `npm run build` aprovados;
`npm run test:public` (21 testes) e
`node --test frontend/tests/asaas-pix.test.mjs frontend/tests/professional-calendar.test.mjs frontend/tests/deployment-config.test.mjs frontend/tests/session-api.test.mjs`
(19 testes) aprovados. Aviso existente do Node sobre detecção de módulo TypeScript,
sem falha; não foram alteradas dependências ou configurações para ocultá-lo.

Playwright local, API inteiramente fictícia: 1440×900 e 390×844, lista/detalhe,
criação incerta sem verificação, indisponibilidade, divergência e estorno, filtro por
ID, retorno à fila, atualização, vazio e acesso negado. Foco no conteúdo após
navegação e foco visível por teclado; sem overflow horizontal. Build final de QA
sem erros de console; 403/503 dos cenários negativos foram esperados. O primeiro
servidor de QA usava rewrite do build para API local inativa; refeito o build com
origem da API fictícia, sem alterar configuração versionada. Ao concluir, build
normal regenerado e processos próprios/contêiner descartável encerrados.
O teste visual não é um E2E autônomo versionado nem mede cobertura percentual.

Autorrevisão (não independente): comparados os arquivos alterados com a base Git
e examinados os consumidores `booking_views.py`, `asaas_views.py`, comando de
conciliação, fila administrativa e seus testes. O retorno de `verify_payment`
continua sendo a consulta para o serializer; os campos administrativos não foram
acrescentados às respostas assistenciais. Não foram removidos controles de
titularidade, CSRF, gate Sandbox ou validação de valores. A seleção SQL da fila
continua limitada e paginada; teste anterior de três consultas SQL aprovado.
Sem achado bloqueante neste diff; omitidos segredos, `aux/`, dados e serviços reais.

Autoavaliação da entrega local, não certificação:

| Eixo | Nota / 5 | Evidência e limite |
|---|---|---|
| Precisão | 4 | 330 testes PostgreSQL; revisão do próprio autor, não independente. |
| Completude | 4 | CA-01 a CA-05 cobertos; interação visual ainda sem E2E autônomo versionado. |
| Clareza | 4 | Estados técnicos separados do financeiro; histórico antigo dos documentos ainda exige atenção. |
| Ação | 4 | Retomada e migração descritas; ativação exige procedimento autorizado, não instalação automática. |
| Concisão | 4 | Reutiliza fila/contratos atuais; ressalvas operacionais tornam esta seção extensa. |

Média 4,0/5. Melhoria prioritária: regressão autônoma da interface em incremento
próprio; revisão independente antes de operação real. Aceite do usuário pendente,
sem presumir concordância com a autoavaliação ou autorizar trabalho adicional.

Não prova webhook remoto, operação financeira real, monitoramento contínuo ou
revisão independente. Aceite hospedado continua sendo o roteiro abaixo, mediante
autorização específica; não foi feito commit, push, deploy ou chamada externa.

## Incremento — webhook, conciliação e estornos (20/12/2026)

O usuário validou o checkout hospedado com pagamento simulado e consulta confirmada.
Isso não valida o webhook novo nem pagamentos reais. Este incremento não foi publicado.

- Migração aditiva `patients/0011`: classificação financeira, rejeição explícita de
  criação e IDs únicos de notificações. Sem payload, CPF ou credencial persistidos.
- Endpoint direto da API: `POST /api/v1/payments/asaas/sandbox/webhook/`.
  O token exclusivo `ASAAS_SANDBOX_WEBHOOK_TOKEN` (32–128 caracteres ASCII)
  deve ser igual ao `authToken` configurado privadamente no Asaas Sandbox.
  **Nunca reutilize a chave da API como token de webhook.** Sem token válido,
  apenas o webhook fica desabilitado; checkout e verificação manual continuam.
- Autenticação pelo header `asaas-access-token`, sem sessão/cookie; o endpoint
  consulta a cobrança no host Sandbox fixo antes de qualquer confirmação. Valor,
  cliente, referência, moeda, tipo e vencimento precisam coincidir.
- IDs de evento deduplicados; recibos continuam únicos por provedor/cobrança.
  Falhas não são marcadas como processadas. Divergência entre notificação de
  recebimento/estorno e consulta ao provedor solicita reentrega, sem presumir sucesso.
- Estorno integral preserva consulta/recibo e marca `financial_status=refunded`;
  parcial, em andamento ou histórico de devoluções entram em `review`. O bloqueio
  é conservador e persistente, inclusive se outra consulta retornar `RECEIVED`.
  Liberação após revisão ainda não foi implementada. Não decide falta/cancelamento
  clínico nem executa devoluções. Contato e sala ficam bloqueados pela pendência.
- `Consultation.payment_status` conserva o pagamento histórico para preservar a
  constraint de confirmação; serializers do paciente/profissional e da gestão
  mostram `review` quando existe alerta financeiro. A gestão inclui esses eventos
  e classifica-os em conciliação. O campo `asaas_financial_status` detalha o alerta.
- Apenas `400` com todos os erros estruturados `invalid_object` permite preparar
  novamente na mesma reserva válida, após consulta sem cobrança e claim exclusivo.
  **Timeout, erro desconhecido, resposta inválida e falha de rede nunca liberam POST.**
  Tentativas antigas já incertas continuam exigindo conciliação.
- Recebimento observado depois do prazo continua em análise, sem assumir horário
  bancário a partir da data do provedor. Confirmação por webhook não atualiza uma
  página já aberta em tempo real: recarregue consultas ou use Verificar Pix.

### Ativação no ambiente existente — somente após publicação autorizada

1. Confirmar backup/restauração e aplicação de `0011` no banco Render existente.
2. Configurar privadamente `ASAAS_SANDBOX_WEBHOOK_TOKEN` na API, preservando os
   demais guardrails. Não é uma variável `NEXT_PUBLIC_`.
3. No painel Asaas **Sandbox**, cadastrar webhook apontando diretamente para
   `https://netneuro-api-homolog.onrender.com/api/v1/payments/asaas/sandbox/webhook/`
   com o mesmo token. Selecionar eventos de cobrança, especialmente recebimento,
   estorno integral/parcial/em andamento e chargeback. Nenhum webhook é criado
   automaticamente por este código.
4. Com dados fictícios, criar nova reserva, simular recebimento antes da expiração
   e recarregar consultas **sem usar Verificar Pix**, para comprovar o webhook.
   Depois testar estorno separado, repetição e reentrega. Conferir logs sem headers
   nem corpos de cobrança. Não usar aplicativo de banco.
5. Para recuperar eventos perdidos, há conciliação operacional limitada e paginada:

   ```sh
   uv run python manage.py reconcile_asaas_sandbox --limit 100 --after-id 0
   ```

   Executar somente em ambiente explicitamente configurado/autorizado. O comando
   lê o provedor e atualiza o estado local; não cria cobranças nem transferências.
   Examina também consultas já confirmadas para detectar estornos. Retorna contagens
   e cursor numérico, sem dados cadastrais. Erros deixam saída não-zero e pendências
   para revisão. Não foi instalado agendamento nem job no Render Free.

### Evidências locais deste incremento

Suíte completa: 316 testes aprovados no PostgreSQL local isolado; SQLite com 298
aprovados/18 pulados. Inclui webhook paralelo, deduplicação, autenticação, estorno
persistente, indisponibilidade e retry conservador. Frontend: lint/typecheck/build,
3 testes Pix. Navegador com API inteiramente fictícia em desktop 1440×900 e celular
390×844: título correto, aviso de análise, código removido, estorno explícito, contato
oculto, sem overflow ou erros de console no build local. Nenhuma chamada externa
ao Asaas nem execução de migração no Render por este incremento.

Autoavaliação do incremento (1–5):

| Eixo | Nota | Evidência/limite |
|---|---|---|
| Precisão | 4 | 316 testes PostgreSQL; webhook externo ainda não observado. |
| Completude | 4 | UI/webhook/estornos/retry prontos; conciliação não agendada. |
| Clareza | 4 | Limites de Sandbox e alertas explícitos; histórico documental extenso. |
| Ação | 4 | Roteiro e comando disponíveis; token/publicação dependem do operador. |
| Concisão | 4 | Reutiliza locks/recibos existentes; documentação preserva histórico longo. |

Média 4,0. Prioridades: validar webhook hospedado; depois decidir agendamento e
procedimento autorizado de resolução financeira. Aceite final é do usuário.

## Render — habilitar nos serviços existentes

O usuário autorizou adaptar o Pix ao ambiente hospedado. A alteração de código
não comprova deploy, migração no Render nem comunicação externa com o Asaas.
Não criar outro banco/Blueprint nem substituir o banco existente. A conferência
anterior de duplicidades foi no banco **local**, não no Render; nenhuma conta foi excluída.

1. Revisar o backup e as migrações pendentes antes de publicar: o build existente
   executa `migrate --noinput`. Esta alteração não gera nova migração; a tabela
   `patients/0010_asaas_sandbox_payment` do incremento anterior precisa estar aplicada.
2. Publicar a versão revisada de backend e frontend somente com autorização do
   operador e conferir o commit efetivamente implantado. O agente não fez push/deploy.
3. No ambiente privado da **API existente** do Render, configurar:

   | Variável | Configuração |
   | --- | --- |
   | `DJANGO_DEBUG` | `false` (não habilitar DEBUG) |
   | `NETNEURO_HOMOLOGATION` | `true` |
   | `DJANGO_TRUST_PROXY_SSL_HEADER` | `true`, preservando proxy HTTPS revisado |
   | `DJANGO_CSRF_TRUSTED_ORIGINS` | preservar origem HTTPS exata do frontend |
   | `ASAAS_SANDBOX_ENABLED` | `true`, após preencher chave e cliente |
   | `ASAAS_SANDBOX_API_KEY` | chave Sandbox privada, prefixo `$aact_hmlg_` |
   | `ASAAS_SANDBOX_CUSTOMER_ID` | ID `cus_...` de cliente exclusivamente fictício |

   Não enviar valores no chat/Git/frontend. No painel inserir a chave literalmente,
   incluindo `$`, sem acrescentar aspas como parte do valor. Não copiar o `.env`
   local inteiro: manter a conexão atual do banco Render e os segredos existentes.
   As exigências atuais de credenciais/origem/webhook **PayPal permanecem**;
   adicionar Asaas não desativa nem substitui o PayPal existente.
4. Salvar variáveis/publicar apenas quando desejar implantar. Asaas habilitado com
   chave/cliente inválido impede inicialização em homologação, sem imprimir valores.
   Cookies seguros, HTTPS, CSRF e bloqueio do módulo clínico permanecem exigidos.
5. No frontend hospedado, usar paciente adulto fictício com cadastro completo e
   profissional fictícia aprovada com agenda. Reservar horário e escolher
   **Pix · Asaas Sandbox → Preparar Pix de teste**. No painel Asaas Sandbox,
   localizar o ID mostrado e simular o pagamento. Voltar e clicar **Verificar Pix**
   antes do fim da reserva. Não usar banco/aplicativo financeiro real.

Desativar novas chamadas Asaas com `ASAAS_SANDBOX_ENABLED=false` e publicação
revisada; isso bloqueia também verificação de cobranças iniciadas. Preservar
intenções/recibos para conciliação e não trocar para PayPal na mesma reserva.

O teste manual hospedado foi validado pelo usuário. Webhook e conciliação estão
implementados no incremento descrito acima, mas dependem de publicação e ativação.
Não há transferência ou uso de dinheiro real.

### Histórico — verificação da adaptação hospedada anterior

Seis testes novos, RED observado antes da adaptação do gate/configuração e GREEN
depois. PostgreSQL **local descartável**: 300 aprovados, inclusive concorrência;
SQLite: 283 aprovados e 17 pulados. Nenhuma conexão ao banco Render. Testes com
DEBUG falso cobrem POST autenticado com CSRF válido, bloqueio de outra origem/
titular, criação/confirmação idempotentes, chave Live e desativação sem rede.
Ruff, migrações sem mudanças, lint, typecheck, build e testes frontend Pix (2) e
deploy (5) aprovados. Avisos Node de detecção ESM já existentes, sem falhas.
Playwright local com API fictícia em desktop 1440×900 e celular 390×844:
mensagem do ambiente, código, confirmação e remoção do código, sem overflow ou
erros de console. Isso não valida infraestrutura hospedada nem cobrança externa.

Autoavaliação desta adaptação (1–5): precisão 4 (gate/testes, falta aceite remoto);
completude 4 (suporte hospedado pronto, implantação e credenciais pendentes);
clareza 4 (passos explícitos, histórico longo); ação 4 (configuração reproduzível,
depende do operador); concisão 4 (reutiliza opt-in existente, docs extensas).
Média 4,0. Próximas melhorias: validar cobrança fictícia no serviço publicado e
implementar webhook/conciliação em incremento separado. Aceite final é do usuário.

## Histórico — segundo incremento local: cobrança Pix de teste

O usuário relatou consulta externa de saldo bem-sucedida (`Conexão Asaas Sandbox OK`).
É evidência relatada pelo operador, não chamada observada pelo agente. O novo checkout
ainda não foi validado com cobrança externa; os testes desta entrega são simulados.

### Preparação e teste pelo operador

1. Aplicar a migração `0010_asaas_sandbox_payment` no banco de desenvolvimento,
   após conferir o destino: dentro de `backend/`, `uv run python manage.py migrate`.
   Nesta entrega somente bancos descartáveis de teste receberam a migração.
2. Criar ou escolher **cliente fictício** no painel Asaas Sandbox, sem dados reais.
   Configurar privadamente `ASAAS_SANDBOX_CUSTOMER_ID` com seu ID `cus_...`, além
   da chave sandbox e opt-in já existentes. Não compartilhar os valores.
3. Reiniciar o backend local. Em uma conta fictícia adulta com cadastro completo,
   reservar horário disponível com profissional fictícia aprovada e escolher
   **Pix · Asaas Sandbox**. O PayPal continua sendo uma opção alternativa.
4. Clicar em **Preparar Pix de teste**. A interface mostra o código copia e cola
   e o identificador para localizar a cobrança; não renderiza imagem QR nesta etapa.
   Simular o pagamento **no painel Sandbox**, nunca em aplicativo de banco.
5. Clicar em **Verificar Pix**: o backend consulta o Asaas e só confirma após
   validar ID, cliente, referência, tipo Pix, valor, moeda local, vencimento,
   ausência de exclusão/estorno/split e estado `RECEIVED`.

Rotas autenticadas, apenas paciente titular, corpo vazio e proteção CSRF:

- `POST /api/v1/me/consultations/{id}/asaas-checkout/`
- `POST /api/v1/me/consultations/{id}/asaas-verify-payment/`

A listagem informa `asaas_pix_available`; não expõe chave ou cliente configurado.
O envio ao provedor contém somente cliente sintético, referência opaca, valor e
vencimento; não envia identidade, contato ou informação clínica do paciente.

### Duplicidade, prazo e limites

- Intenção `AsaasSandboxPayment` persistida antes do POST, com lock compartilhado
  com o checkout PayPal. Uma reserva não inicia ambos os provedores.
- Apenas o criador da intenção envia POST. Timeout/falha não libera novo envio:
  a retomada consulta `externalReference`, exigindo exatamente uma correspondência
  válida. Zero/duas cobranças ou divergência bloqueiam e exigem conciliação.
  `externalReference` não é tratado como chave de idempotência do provedor.
- Código Pix do provedor pode sobreviver à reserva. A interface oculta o código
  vencido, e recuperar não estende os 15 minutos. Não há cancelamento remoto automático.
- `first_received_at` é a primeira observação local de `RECEIVED`, **não** hora
  bancária. Observação após expiração/cancelamento vai para revisão, mesmo se o
  operador tiver simulado pagamento antes. Nenhuma confirmação retroativa por suposição.
- Verificações repetidas/concorrentes não duplicam recibo nem evento financeiro.
  Não há webhook Asaas, polling automático, reembolso ou repasse nesta etapa.
- Neste incremento histórico DEBUG era obrigatório; o modo hospedado acima supera
  esse limite, sem habilitar DEBUG na hospedagem.
- Avisos de configuração local relatados pelo operador continuam sem diagnóstico;
  não foi lido `.env` nem solicitada sua impressão.

### Verificação da entrega

- SQLite: 294 testes, 277 aprovados e 17 pulados.
- PostgreSQL exclusivamente local, banco descartável: 294 aprovados, incluindo
  criação/verificação concorrentes. Sem consulta ao banco de produção ou `.env`.
- Ruff, verificação de migrações, lint, typecheck e build aprovados.
- `npm run test:asaas`: dois testes de contrato aprovados; Node avisa sobre
  detecção automática de ESM, sem falha (não se mudou o tipo do pacote).
- Playwright local com API inteiramente fictícia: preparação exibe código e
  remove PayPal da escolha; confirmação atualiza listagem e remove código.
  Desktop e celular 390×844 sem overflow horizontal; campo rotulado e feedback
  recebe foco. Sem erros no console. Não é aceite contra o Asaas externo.
- Sem dependências novas, chamada externa Asaas pelo agente, dinheiro real,
  migração no banco habitual, commit, push ou deploy.

Autoavaliação (1–5): precisão 4 (testes locais, falta cobrança externa); completude
3 (Pix manual pronto, webhook e demais módulos pendentes); clareza 4 (limites e
histórico separados); ação 4 (passos de teste, dependem do cliente fictício);
concisão 4 (documentação mantém histórico extenso). Média 3,8. Melhorias prioritárias:
aceite externo fictício pelo operador; webhook e conciliação antes da operação real.
Esta avaliação é técnica, não substitui o aceite do usuário.

## Histórico — primeiro incremento somente leitura

`backend/apps/patients/asaas.py` contém `AsaasSandboxClient`, usado apenas no backend:

- `get_balance()`: consulta pontual ao saldo do sandbox.
- `get_payment(id)`: consulta uma cobrança do sandbox.
- `get_transfer(id)`: consulta uma transferência do sandbox.

Todas as requisições são GET sem corpo, com destino fixo
`https://api-sandbox.asaas.com`, timeout de 12 segundos e resposta limitada a 1 MiB.
IDs são limitados a letras ASCII, números, `_` e `-`, até 128 caracteres. Respostas
de cobrança/transferência com ID diferente do solicitado são rejeitadas.
Redirecionamentos e respostas HTTP diferentes de 200 não são seguidos nem aceitos.
Números fracionários são lidos como `Decimal`, sem passar por float binário.

Erros são sanitizados: logs incluem somente operação e categoria/status numérico.
Não imprimir a resposta, chave, identificadores, dados bancários ou CPF/CNPJ.
O retorno é interno e não deve ser repassado integralmente a usuários ou logs;
consulta ao provedor não representa confirmação financeira nem autorização por objeto.
Os adaptadores de negócio futuros deverão validar valor, referência, recebedor e estado.

### Configuração local, ainda desativada por padrão

Variáveis documentadas em `backend/.env.example`:

- `ASAAS_SANDBOX_ENABLED`: `false` por padrão; opt-in para testes locais.
- `ASAAS_SANDBOX_API_KEY`: vazia por padrão, somente no ambiente privado do backend.

O cliente exige `DJANGO_DEBUG=true`, opt-in e chave com prefixo `$aact_hmlg_`.
Chaves de produção (`$aact_prod_`), vazias ou com espaços/controles são recusadas
antes de abrir conexão. A configuração é revalidada em cada consulta, inclusive
se o cliente foi criado antes de desativar a integração. **Não habilitar DEBUG na
hospedagem para usar este incremento.** Homologação hospedada Asaas é etapa posterior.

A chave é lida literalmente do ambiente: o `$` inicial não pode virar referência
a outra variável. No `.env` privado, usar aspas simples para preservar o valor;
nunca enviar a chave no chat, frontend, `NEXT_PUBLIC_`, logs ou commits. Não foi
lido nem alterado nenhum `.env`. Os testes substituem toda a comunicação HTTPS
e usam chave explicitamente sintética; a configuração de testes zera a chave e o opt-in.

## Contrato financeiro e decisões pendentes

- Já acordado: consulta de R$ 100, remuneração de R$ 40 por atendimento concluído,
  recebimento pela plataforma e repasse mensal no dia 5 mediante nota aprovada.
- Nesta conversa, o usuário aceitou a proposta inicial de remuneração sem descontar
  taxas do provedor e de não remunerar automaticamente faltas/cancelamentos.
- Calendário anterior substituído pela decisão explícita de 27/12/2026: ciclo de
  após as 17h do dia 20 anterior até as 17h do dia 20 do fechamento, em Brasília;
  concluídos após esse corte entram no fechamento seguinte → nota antes das 00h
  do dia 21 → repasse
  previsto no dia 5 do mês seguinte, mediante nota aprovada. Primeiro ciclo:
  01–20/01/2027 → nota até 20/01 → pagamento em 05/02. Regras, procedimento e decisões
  de corte/exceções em [fechamento e repasses](repasses.md). Não é mês-calendário completo.
- Nota atrasada/rejeitada mantém repasse pendente. O próximo dia 5 após aprovação
  foi uma proposta posterior, ainda sem confirmação específica: não programar por suposição.
- O usuário confirmou repasse automático por Pix, não baixa manual como substituto
  permanente nem split imediato.
- Não descontar valores arbitrários: tipos de ajustes, estornos após pagamento,
  disputas e compensações precisam de contrato e trilha, sem reescrita de liquidados.

O Asaas documenta que a transferência sai do saldo da própria conta Asaas; não é
movimentação automática de um banco externo. Antes de operar, confirmar com o provedor
o enquadramento comercial da plataforma, titularidade da conta, habilitação de envio
por API, limites, autorização das transferências, saldo disponível e taxas vigentes.
Não presumir que uma credencial permite executar repasses desassistidos.

Taxas de recebimento, disponibilidade de saldo e cobrança de transferências são
separadas. A página pública de preços não substitui as condições aplicáveis à conta.
A escolha do provedor não confirma contrato, custos finais ou aprovação cadastral.

## Próximos incrementos

1. Cadastro privado da chave Pix e verificação de titularidade, alteração protegida
   e histórico; financeiro separado do conteúdo clínico.
2. Lançamentos e extrato individual, preservando valores históricos e separando
   sandbox de dinheiro real; 21 consultas elegíveis de R$ 40 totalizam R$ 840.
3. Fechamento e notas fiscais com armazenamento privado, revisão, rejeição motivada
   e autorização própria, sem tratar documento fiscal como transferência concluída.
4. Transferência com intenção persistida, controle de concorrência, recuperação
   após timeout, idempotência documentada e conciliação antes de repetir envio.
   `externalReference` por si só não será presumido garantia de idempotência.
5. Webhook autenticado Asaas, eventos duplicados e fora de ordem e conciliação;
   cobrança/confirmação manual sandbox já implementadas no segundo incremento.
6. Sandbox externo com conta fictícia autorizada e aceite integrado. Uso real,
   contratação e publicação dependem de aprovação específica e prontidão operacional.

Documentos clínicos/assinatura, vídeo e autorização de menores continuam no escopo
solicitado, mas não são implementados ou liberados pela escolha do provedor financeiro.

## Histórico — testes e evidências do primeiro incremento

Testes: `backend/apps/patients/test_asaas.py` e cenário Asaas de
`backend/apps/accounts/test_security_settings.py`. Critérios:

| Garantia | Evidência automatizada |
| --- | --- |
| Sandbox fixo, GET sem corpo, headers e timeout | Testes do transporte com HTTPS substituído |
| Sem conexão com opt-in desligado, DEBUG falso ou chave Live/inválida | Testes de bloqueio e revalidação |
| ID não altera caminho/host e deve corresponder ao objeto retornado | Testes de validação e recurso permitido |
| Sem redirects, retry automático ou exposição de erro do provedor | Testes de HTTP, rede e sanitização |
| JSON limitado, finanças sem float e constantes inválidas rejeitadas | Testes de parsing e limite |
| Chave com `$` permanece literal e não habilita clínica/reservas | Teste de configuração isolada |

RED observado antes da implementação: módulo Asaas inexistente e configuração
ausente, com duas falhas no alvo inicial. A primeira execução após implementar
detectou interpolação indevida do `$` da chave; a leitura literal corrigiu o problema.
GREEN: suíte completa SQLite encontrou 274 testes, 259 aprovados e 15 pulados;
13 cenários novos (12 de transporte e um de configuração). Ruff aprovado e
`makemigrations --check --dry-run --settings=config.test_settings` sem alterações.
`git diff --check` aprovado. Detalhes também registrados em `retomada.md`.
PostgreSQL e navegador não executados: sem mudança em consultas SQL, transações,
modelos, rotas ou UI. Não houve commit de checkpoints: commit/push não autorizados.
Sem cobertura percentual medida, chamada ao Asaas, dinheiro ou documentos reais.

### Autoavaliação deste incremento (1–5)

| Eixo | Nota | Evidência e melhoria |
| --- | --- | --- |
| Precisão | 4 | Testes e documentação técnica consultada; falta prova contra sandbox externo. |
| Completude | 2 | Base de leitura pronta, mas checkout, extrato, notas e repasse ainda não existem. |
| Clareza | 4 | README e contrato distinguem transporte de produto; histórico antigo ainda extenso. |
| Ação | 3 | Testes reproduzíveis; operação depende de conta sandbox e dos próximos incrementos. |
| Concisão | 4 | Cliente pequeno e sem SDK; documentação repete alguns limites para evitar ativação indevida. |

Média: 3,4. Prioridades: construir os lançamentos/extrato e a autorização privada
de chaves; implementar o fluxo fiscal e intenção persistente antes de enviar Pix;
validar sandbox externo com o operador. O usuário deve avaliar esta entrega como
primeira base técnica, não como integração financeira concluída.

## Referências oficiais consultadas

- [Autenticação e prefixos por ambiente](https://docs.asaas.com/docs/autentica%C3%A7%C3%A3o-1).
- [Saldo da conta](https://docs.asaas.com/reference/recuperar-saldo-da-conta).
- [Consulta de cobrança](https://docs.asaas.com/reference/recuperar-uma-unica-cobranca).
- [Consulta de transferência](https://docs.asaas.com/reference/recuperar-uma-unica-transferencia).
- [Transferência para outra instituição/Pix](https://docs.asaas.com/docs/transferencia-para-contas-de-outra-instituicao-pix-ted).
- [Preços e taxas](https://asaas.com/precos-e-taxas).
