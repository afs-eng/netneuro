# Ponto de retomada — NetNeuro

Atualizado em 28/12/2026. Este é um resumo de continuidade, não autorização para implementar tudo, consultar pessoas reais, migrar dados ou publicar. Reconfira o Git e os arquivos antes de agir.

## Objetivo ativo

### Termos e privacidade — preparação documental de 28/12

Após o diagnóstico, usuário autorizou o próximo incremento e escolheu explicitamente:
**rascunhos para revisão** e, quando existirem textos aprovados, **aviso sem bloquear**
contas sem manifestação. Criados `docs/legal/termos-rascunho.md`,
`docs/legal/privacidade-rascunho.md` e `docs/legal/README.md` com pendências de aprovação,
proposta técnica e critérios ACE-01 a ACE-10. São documentos internos sem vigência;
não são parecer jurídico, textos aceitos ou autorização para operar com dados reais.

Não houve implementação de modelos, migrações, endpoints ou aviso na interface.
Não publicar rascunhos nem exigir aceite deles. A próxima etapa técnica depende de
textos aprovados, identificação da pessoa jurídica/canais, finalidades/bases legais,
retenção e definição das condições profissionais. O aviso aprovado não bloqueará
cadastro, login, novas reservas ou acesso já autorizado; não afrouxará outras permissões.
Ciência de privacidade não será consentimento genérico. Política das reservas continua
separada. Contas antigas não receberão aceite retroativo.

Verificação desta etapa: leitura local de modelos/documentação e revisão documental;
`git diff --check` na entrega. Sem novos testes de aplicação, serviços, consulta
externa, acesso a dados reais, commit, push ou deploy. R2/notas continuam pausados.

Autorrevisão documental: precisão 4/5 (texto não validado juridicamente), completude
4/5 (rascunhos e critérios entregues; dados institucionais/decisões pendentes), clareza
4/5 (estado sem vigência explícito; texto ainda exige revisão do operador),
acionabilidade 4/5 (checklist e critérios definidos, implementação não iniciada),
concisão 4/5 (limites repetidos intencionalmente para evitar publicação equivocada).
Média 4,0/5; melhorias: aprovação jurídica, definição operacional e posterior teste
do fluxo técnico. Não presumir concordância do operador com esta autoavaliação.

### Filtros e resumo financeiro — incremento local de 28/12

Usuário pausou cadastro do R2 e upload/revisão fiscal e autorizou o incremento
recomendado de filtros/resumo. Implementados busca de gestão por nome público/CRP,
filtro exato de profissional na API, ciclo AAAA-MM pelo corte e situação aberto/
encerrado/com revisão atual. Filtros do endpoint próprio não permitem ampliar o
titular. Query inválida/desconhecida/repetida retorna 400. Resumo cobre todas as
páginas, soma centavos sem multiplicar recibos e distingue histórico fechado de
conferência atual; revisão pode existir em aberto ou encerrado. Lançamentos tardios,
sem ciclo e encerramentos sem snapshot não viram saldo liberado ou crédito presumido.

Frontend aplica/limpa filtros; preserva página/filtros ao voltar do detalhe e reinicia
na mudança do filtro. Descartes de requisições obsoletas mantidos; sem localStorage,
novas dependências, migrações, alteração do fechamento, anexos ou transferências.
Contrato/aceite em `docs/repasses.md`, código em `remuneration_reporting.py`,
`remuneration_views.py` e `remuneration-panel.tsx`.

Verificação: RED API/helpers observado, depois 407 testes PostgreSQL aprovados,
SQLite 384 aprovados/23 pulados; 53 testes frontend aprovados. Ruff, migrações,
lint, typecheck e build aprovados. Playwright desktop 1440/celular 390: busca + ciclo,
paginação 25+2 com resumo global inalterado, detalhe/volta, revisão atual, limpeza,
vazio, aplicação por Enter e próprio extrato isolado; sem overflow, capturas
inspecionadas. Sem cobertura percentual, testes de componente ou revisão independente.
Somente PostgreSQL descartável/dados fictícios/serviços em loopback; sem acesso remoto.
Reconferência final: build e testes SSR em paralelo disputaram artefatos (20 falhas);
reexecução após o build aprovou os 53 testes. Não executar essas etapas simultaneamente.

Log do operador anterior a esta etapa confirma **build + `patients/0015` OK no
Render**, além da evidência anterior de `0014`. Não comprova frontend, permissões
ou aceite funcional hospedado. Documentação anterior abaixo descreve o momento da
entrega inicial. Nenhum commit/push/deploy feito pelo agente neste incremento.

R2/notas permanecem pausados, sem conta/credenciais/dependências de storage. Aceites
de termos/privacidade, proteção distribuída contra abuso e correção auditada do
desfecho continuam pendentes; este pedido não definiu textos legais nem novas regras
financeiras. Beneficiários e repasses também não foram implementados.

Autorrevisão: precisão 4/5 (407 testes PostgreSQL, sem revisão independente),
completude 4/5 (filtros/resumo/isolamento cobertos, sem cobertura percentual), clareza
4/5 (histórico/atual e contagem sobreposta explicitados; aceite do operador pendente),
acionabilidade 4/5 (integração sem migração, ainda sem aceite hospedado), concisão
4/5 (módulo de relatório separado e componente reutilizado; documentação histórica
extensa). Média 4,0/5. Melhorias: testes automatizados de interação, revisão
independente e aceite hospedado do operador; não presumir concordância com as notas.

### Fechamento mensal manual e extrato — implementados localmente

Usuário autorizou fechamento/extrato e confirmou: gestão com permissão específica
inicia o fechamento; pendências ficam separadas no ciclo original. Implementados
`RemunerationClosure`/`RemunerationClosingItem`, migração Django `patients/0015`,
serviço transacional e APIs. Fechamento somente **após** o corte inclusivo das 17h;
revalida revisão da consulta, pagamento/recibos e alertas Asaas; comparação da prévia
impede fechar valores/composição diferentes dos conferidos. Retry não duplica.
Locks compartilhados com os escritores existentes, snapshot de valores e autoria,
sem edição/reabertura e sem reescrever histórico por registro ou alerta posterior.

Gestão em `/gestao/financeiro`: conta ativa/staff +
`patients.view_remuneration_finance`; fechar exige também
`patients.close_remuneration_period`. Migração não concede essas permissões
automaticamente; atribuição administrativa continua necessária. Profissional ativa
em `/profissional/financeiro` vê somente seu extrato, inclusive com perfil suspenso,
sem ações de gestão ou autoria do gestor. Itens expõem só referência de consulta,
datas/valor/motivos, sem dados clínicos ou identificação de pacientes. Paginação de
25 itens com totais globais; lançamentos anteriores a 2027 aparecem sem ciclo.

**Verificação final:** 400 testes PostgreSQL aprovados; SQLite 377 aprovados e 23
pulados; 51 testes frontend aprovados. Ruff, migrações sem divergência, lint,
typecheck e build aprovados. RED inicial de fechamento observado com modelos e
endpoints ausentes. Inclui R$ 840 para 21 atendimentos, separação de pendências,
permissões/CSRF, prévia divergente, rollback, snapshot único, concorrência de dois
fechamentos e de conclusão com fechamento, histórico versus alertas/tardios,
paginação e lançamento sem ciclo. Sem cobertura percentual ou revisão independente.

Playwright local com dados fictícios: gestão confirma por checkbox/teclado e fecha
R$ 840 com R$ 40 separados; profissional vê o mesmo histórico sem permissão de
fechar; novos registros tardios e alerta posterior preservam snapshot e atualizam
conferência atual; paginação 25+2 e revisão sem ciclo verificadas. Desktop 1440 e
celular 390 sem overflow; screenshots inspecionadas. Relógio de QA externo ao projeto
fixado em 20/01/2027 às 18h, exclusivamente no banco descartável. Nenhuma consulta
ao provedor, dado real ou banco hospedado. Logs/capturas locais em `/tmp/opencode`
e `.opencode/artifacts/playwright/`; não são dependências da aplicação.

Próximo incremento: recebimento privado/revisão de notas fiscais, com escopo e
orientação contábil antes de emitir sobre o demonstrativo. Cadastro de beneficiário,
transferências e regularização de notas tardias/rejeitadas, dias não úteis e ajustes
continuam pendentes. **Nenhum valor liberado ou repasse realizado.** Sem backfill,
novas dependências, commit/push/deploy ou migração remota. Antes de publicar: confirmar
backup/restauração, revisar/aplicar `0015` no backend e depois atualizar frontend.
Contrato, endpoints, critérios e limites em `docs/repasses.md`.

Autorrevisão da entrega (não certificação): precisão 4/5 (400 testes PostgreSQL,
sem revisão independente), completude 4/5 (escopo e concorrência cobertos, sem
cobertura percentual), clareza 4/5 (histórico/atual separados, aceite do operador
pendente), acionabilidade 4/5 (rotas/permissões/migração documentadas, aceite hospedado
pendente), concisão 4/5 (componente compartilhado e serviço separado, histórico
documental extenso). Média 4,0/5. Melhorias prioritárias: revisão independente,
testes automatizados de interação frontend e aceite hospedado pelo operador. A
avaliação do operador ainda não foi coletada; não presumir concordância com as notas.

As seções abaixo são histórico de entregas anteriores, não pendências atuais de
fechamento/extrato nem autorização para executar os próximos incrementos.

### Agenda: faixa salva sem horário público — correção local

Usuário relatou dia 27 sem vagas apesar de faixas 18–19 e 21–22 salvas.
Reprodução sintética confirmou: janelas de 60 min não comportam consulta + intervalo
final (mínimo atual 65 min; no teste 60+15=75). Não foi identificado erro de fuso
ou de persistência nesse cenário. A UI chamava toda faixa de “Disponível”.

Blocos agora dizem “Faixa configurada”; nova prévia por data na agenda profissional
consulta a API pública real, mostra duração/intervalo e horários efetivos ou mensagem
de ausência/erro. Atualiza após faixas/preferências ou botão, sem duplicar cálculo
de slots nem alterar regras. Exemplo 21–22h15 publica consulta 21–22 com intervalo
de 15 min. Nenhuma faixa do ambiente hospedado foi alterada pelo agente.

Evidências em `docs/availability.md`: 384 testes PostgreSQL aprovados, SQLite
363 aprovados/21 pulados, 48 testes frontend aprovados, Ruff/migrações/lint/tipos/
build/diff-check aprovados. Playwright local desktop/celular confirmou edição,
prévia atualizada e igualdade com catálogo público, sem overflow. Guardas frontend
são estáticos; interação verificada pelo navegador, sem cobertura percentual.
Sem novas dependências, migrações, commit/push/deploy ou acesso remoto nesta correção.

Antes deste pedido, usuário informou push; log fornecido confirma build do backend
`6694c03` e aplicação de `patients/0014` no Render, não início Live nem frontend
atualizado. O histórico abaixo descreve o estado anterior a essa evidência.

### Conclusão auditável e remuneração — incremento local implementado

Usuário autorizou seguir em ordem recomendada e confirmou término declarado pela
profissional + revisão financeira após período encerrado. Implementados
`ConsultationCompletion`, `RemunerationPeriod` e `RemunerationEntry`, migração
`patients/0014`, integração transacional ao desfecho e campo de término na interface.
Uma conclusão gera um lançamento; valor histórico e ciclo pelo término preservados.
Registro após encerramento mantém o período original em revisão; anterior a 2027
fica em revisão sem período. Alertas financeiros também exigem revisão. Sem
backfill, edição de conclusão, endpoint de fechamento, extrato, notas ou transferência.

Verificação: 383 testes PostgreSQL aprovados; SQLite 362 aprovados/21 pulados;
Ruff e migrações sem divergência; lint, typecheck e build aprovados; 45 testes
frontend aprovados, incluindo 3 de conversão. Playwright local com dados fictícios: formulário
obrigatório, foco no campo vazio, desktop 1440/celular 390 sem overflow, submissão
persistida e horários distintos exibidos em Brasília. Sem cobertura percentual
medida ou revisão independente. Evidências e limites em `docs/repasses.md`.

Próximo incremento recomendado: fechamento persistido e extrato próprio, com
revalidação dos alertas e a mesma ordem de locks; não liberar valores por inferência.
Notas atrasadas/rejeitadas, dias não úteis e ajustes continuam pendentes. Nenhum
acesso ao provedor/banco remoto, commit, push ou deploy. Histórico abaixo descreve
etapas anteriores e não substitui este estado atual.

### Cálculo do calendário de repasses — incremento local implementado

Usuário reiterou Brasília para todos os prazos e autorizou próximos ajustes.
Implementado `backend/apps/patients/payout_calendar.py`: cálculo puro por término
explicitamente informado, corte às 17h do dia 20 (inclusivo), após corte no ciclo
seguinte, nota antes das 00h do dia 21 (exclusivo), pagamento previsto no dia 5
seguinte. Primeiro ciclo começa em 01/01/2027; datas anteriores e datetime sem fuso
são rejeitados. Converte outros fusos para `America/Sao_Paulo`, sem depender do fuso
do servidor. Não desloca data prevista por dia não útil nem autoriza transferência.

13 testes em `test_payout_calendar.py`: RED por cálculo ausente, depois GREEN.
Suíte completa: 368 testes, 348 aprovados/20 pulados em SQLite isolado. Ruff e
verificação de migrações aprovados. Sem SQL/constraints/transações novas, sem
PostgreSQL neste incremento. Critérios CAL-01–04 e evidências em `docs/repasses.md`.
Sem cobertura percentual, interface, acesso remoto, commit/push/deploy.

Ainda não integrado a consultas ou endpoints; não cria fechamento, lançamento,
documento, agendador ou repasse. Antes de ligar aos dados, definir a fonte confiável
do horário real de término e tratamento de registros tardios. Notas atrasadas/
rejeitadas, dias não úteis e exceções financeiras continuam sem política fechada.
O resultado do cálculo não é um extrato nem confirma elegibilidade financeira.
Mudanças documentais anteriores preservadas; seções abaixo registram etapas anteriores.

### Calendário e procedimento de repasses — decisão registrada

Usuário refinou o ciclo inicialmente chamado 21–20: após as 17h do dia 20 anterior
até as 17h do dia 20 do fechamento, incluindo o limite final; conclusão posterior
ao corte entra no fechamento seguinte. Nota antes das 00h do dia 21 e repasse
previsto no dia 5 seguinte, mediante aprovação. Primeiro
ciclo: 01–20/01/2027 → nota até 20/01 → repasse em 05/02; seguinte:
após 20/01 às 17h até 20/02 às 17h → nota até 20/02 → repasse em 05/03. Substitui o calendário anterior
que usava mês-calendário completo com nota no mês seguinte.

`docs/repasses.md` contém a regra, exemplos, procedimento operacional futuro,
critérios de aceite e pendências. Alinhados AGENTS, README, arquitetura, contrato
Asaas, plano e, após diagnóstico, a skill local `netneuro-payments`, que ainda
tratava a relação entre período/nota/pagamento como indefinida. A skill agora aponta
para `docs/repasses.md`, preservando as exceções não decididas. Sem implementar módulo,
migrations, automação, envio de notas ou
transferências; sem acesso remoto, commit/push/deploy. Usuário confirmou depois
corte às 17h do dia 20 e envio da nota antes das 00h que iniciam o dia 21 (limite
exclusivo), com horário de Brasília (`America/Sao_Paulo`) também confirmado.
Destino dos atendimentos após o corte confirmado: fechamento seguinte, sem lacuna
e sem bloquear horários na agenda. Antes de automatizar, definir fonte confiável
do horário de término, registros tardios, notas atrasadas/rejeitadas,
dias não úteis e exceções financeiras. Não inventar regras para fechar essas lacunas.
Nesta etapa somente documentação; testes da aplicação não executados novamente.

Atualização do aceite webhook relatada pelo operador antes desta decisão: entrega
anterior retornou HTTP 200 e nova consulta foi confirmada automaticamente sem
Verificar Pix. O JSON novo indica recebimento no Sandbox; HTTP da nova entrega
não foi informado. São evidências fornecidas pelo operador, sem acesso remoto do
agente; não comprovam Live, repasses, reembolso ou aceite integral de clientes.
As seções seguintes preservam o histórico anterior a esses relatos.

### Correção local do webhook Asaas — ID de evento com `&`

Após cadastrar webhook/token conforme orientação, operador apresentou logs Sandbox
com HTTP 400, “Notificação inválida” e fila penalizada. Consulta confirmou somente
após Verificar Pix. Identificado e reproduzido uso indevido da regex de cobrança
no ID do evento em `backend/apps/patients/asaas_views.py`. Validador específico agora
aceita `&`, preserva ID integral/limite 128 e não afrouxa autenticação ou IDs de
cobrança/cliente. Sem migração ou dependência nova da aplicação.

Cinco regressões sintéticas em `test_asaas_updates.py`: confirmação/deduplicação,
retry após indisponibilidade, limites/entradas inválidas/ID de cobrança restrito,
limite aceito e reentrega após confirmação manual. RED: três falhas esperadas entre
17 testes; GREEN: 17 aprovados, seguido da regressão adicional e suíte geral com
355 testes (335 aprovados, 20 pulados em SQLite), Ruff e verificação de migrações
aprovados. PostgreSQL e cobertura percentual não executados/medidos nesta correção;
não houve mudança em SQL/constraints/transações. Evidência detalhada em `docs/asaas.md`.

Sem commit/push/deploy. Preservadas mudanças documentais anteriores. Aceite remoto
continua pendente: publicação exige autorização específica, depois conferir fila e
reentrega HTTP 200; confirmação automática exige cenário novo sem botão manual.
Não remover evento da fila nem recriar cobrança para contornar rejeição. Nenhum
segredo, identificador externo real ou payload recebido foi salvo nos testes/docs.

### Aceite funcional do cliente individual Sandbox — em andamento

Usuário autorizou preparar o aceite funcional e atualizar a documentação com
evidências. Git estava limpo; último commit local conferido: `3b331bf`, funcionalidades
com CPF. Não foi confirmado que esse commit específico está sendo servido na
hospedagem. Log fornecido pelo operador comprova
`Applying patients.0013_asaassandboxcustomer... OK` e `Build successful` no Render;
não mostra inicialização desse deploy nem prova integração funcional com o Asaas.

README e contratos atualizados para distinguir migração relatada de aceite pendente.
Matriz de evidências, roteiro para conta nova/antiga, reutilização de cliente e
confirmação automática em `docs/asaas.md`, seção **Aceite hospedado — registro em
27/12/2026**. Nenhum cenário externo novo foi executado pelo agente. Sem acesso
autenticado ao Asaas/Render, sem leitura de segredos e com Playwright restrito a
serviços locais, a execução depende do operador. Não solicitar credenciais ou
sessão pessoal, nem criar clientes manuais para tentar completar o teste.

Próxima ação: operador confirmar versão ativa e fornecer resultados sanitizados
do roteiro; então registrar aprovado/falhou/não testado por cenário com sua fonte.
Aceite integral, produção Live e restauração de backup continuam sem comprovação.
Não executar nova migração, publicação ou alterar configuração por inferência.
Esta etapa muda somente documentação, sem testes da aplicação ou acesso remoto.

As seções a seguir preservam evidências históricas da entrega local, anteriores ao
log da `0013`; a indicação de publicação pendente nelas não é o estado atual da
migração relatada. Testes históricos não foram executados novamente nesta etapa.

### Cliente individual Asaas — implementação local aprovada

Usuário autorizou aproveitar o CPF informado no cadastro, sem pedir novamente no
fluxo normal. Implementado callback pós-commit do autocadastro adulto e da conclusão
do perfil, com dados mínimos enviados exclusivamente ao Sandbox e vínculo por
paciente em `AsaasSandboxCustomer`. CPF original permanece apenas em memória da
requisição; digest anterior e regras de cadastro preservados. Timeout/concorrência
não autorizam recriar cliente: recuperação por referência opaca, com conferência
do CPF, referência e ID retornados. Conta criada não se perde por falha do PSP.

Novas cobranças exigem vínculo individual; configuração de cliente compartilhado
virou legado opcional, sem fallback. Cobranças antigas preservam IDs e seguem
verificáveis/conciliáveis, mesmo sem vínculo individual. Sem alteração de PayPal,
webhook, expiração, preço, repasses ou autorização clínica. Nenhum backfill nem
associação automática a cliente criado manualmente no provedor.

Em `/conta/dados`, seção **Cadastro para Pix · Sandbox** permite ao próprio titular
regularizar conta antiga completa com o mesmo CPF (não editar CPF), ou recuperar
tentativa incerta sem reenviar documento. Apenas ter `has_cpf` não cria o vínculo:
o digest não fornece o CPF para envio. Sem CPF, completar o autocadastro existente.
Se a criação falhar antes do envio ou for recusada, poderá haver regularização
excepcional; não há documento persistido para retry automático. Intento incerto
sem correspondência requer suporte, não apagamento/recriação. Nome alterado depois
do vínculo ainda não é sincronizado automaticamente com o PSP.

Migração aditiva `patients/0013_asaassandboxcustomer` gerada pelo Django e exercitada
somente em bancos descartáveis. Contrato, critérios CI-01 a CI-06, limitações e
roteiro de implantação/aceite em `docs/asaas.md`. Esta entrega não foi publicada,
não habilita Live e não comprova prontidão para produção. Sem acesso ao Render,
segredos, pacientes existentes ou Asaas. Sem commit/push/deploy/subagentes.

Contexto remoto fornecido pelo operador na conversa: push de `2def129`, deploy
Render ativo e log `Applying patients.0012_asaas_verification_tracking... OK`.
Simulação de pagamento resultou em consulta confirmada segundo o operador; não
ficou comprovado se houve uso de Verificar Pix. Backup automático foi mencionado,
mas existência/atualidade e restauração testada não foram conferidas pelo agente.
As seções históricas abaixo descrevem o estado antes desses relatos.

Verificação final: **350 testes aprovados no PostgreSQL 17 local descartável**,
incluindo concorrência e constraints. SQLite: 350 encontrados, 330 aprovados e
20 pulados (não prova locks). Passaram Ruff, checagem de migrações,
`npm run lint`, `npm run typecheck`, `npm run build`, os **42 testes frontend**
(`node --test frontend/tests/*.test.mjs`) e `git diff --check`.
Comandos backend: `uv run ruff check .`,
`uv run python manage.py test --settings=config.test_settings` e
`uv run python manage.py makemigrations --check --dry-run --settings=config.test_settings`.
A suíte PostgreSQL usou settings temporárias isoladas em `/tmp/opencode/`,
importando os defaults de teste, sem `.env`, credenciais reais ou destino remoto.
Banco novo em container já disponível, exposto somente em loopback e encerrado
após os testes; nenhum serviço habitual foi usado para as migrações.

QA Playwright local com API fictícia: desktop 1440×900 e celular 390×844;
regularização, CPF divergente, limpeza do campo, retorno de foco, confirmação,
timeout simulado, recuperação sem CPF, modo desativado e recarga com vínculo pronto.
Sem overflow horizontal; cenário normal final sem erros de console. É exploração
com fixture descartável, não E2E versionado contra o provedor. Navegador e serviços
próprios de QA encerrados. Autorrevisão, não revisão independente; cobertura
percentual não medida. Nenhuma chamada Asaas foi feita.

Próximo incremento não é liberar dinheiro real: revisar esta entrega, obter
autorização específica de publicação e comprovar no Sandbox o cliente individual
novo, reutilização e regularização de conta antiga.

### Pix — rastreabilidade, retomada de falhas e gestão (26/12/2026)

Após a verificação abaixo, usuário autorizou somente commit local desta entrega.
Destino remoto esclarecido pelo operador: `bd-netneuro`, no Render. Ele acredita
que exista backup automático; existência, atualidade e restauração não foram
conferidas nesta sessão. Sem push, deploy ou migração persistente executados.
A migração remota depende de confirmar a recuperação e coordenar a nova versão;
não aplicar isoladamente mantendo escritores antigos. Confira o Git para o commit.

Plano local aprovado pelo usuário em três etapas, sem publicação. Implementados:
contador de verificações iniciadas, data/resultado/origem da última verificação,
categorias de conciliação e `--retry-failures` para recuperar falhas começando em
`--after-id 0`, mesmo após avanço da varredura normal. Criação incerta e falhas
técnicas visíveis em `/gestao/consultas`, com permissão anterior e somente leitura.
Não altera pagamentos por decisão humana nem libera alertas financeiros. PayPal,
histórico, proteção contra nova cobrança após timeout e bloqueios clínicos preservados.

Migração aditiva `patients/0012_asaas_verification_tracking` gerada pelo Django,
aplicada somente nos bancos descartáveis. Nenhum banco persistente alterado.
330 testes PostgreSQL aprovados, inclusive concorrência entre webhook/manual/
conciliação; SQLite 330 encontrados, 311 aprovados/19 pulados. Ruff e checagem de
migrações aprovados. Contrato, critérios CA-01 a CA-05, limites do contador/último
resultado e roteiro em `docs/asaas.md`. Não há histórico completo de tentativas.
Lint/typecheck/build e 40 testes frontend aprovados (21 SSR/HTTP e 19 auxiliares).
Playwright com API fictícia conferiu desktop 1440 e celular 390, lista/detalhe,
motivos Pix, filtros, vazio, falhas e foco, sem overflow; cenário normal final sem
erros de console. Não é E2E autônomo versionado. Autorrevisão, não independente.
Serviços próprios de QA e PostgreSQL descartável encerrados. Sem chamada Asaas,
acesso a segredos, commit, push, deploy ou subagentes.

Pendentes: publicação/migração autorizadas e aceite externo do webhook sem usar
Verificar Pix. Não há agendamento automático, resolução manual de alertas, devolução
efetiva, notas ou repasses. Próximo passo não é implementar esses módulos por
inferência: revisar este incremento e obter autorização específica para homologação.
Git estava limpo no início desta tarefa; alterações abaixo são históricas.

### Workflow local de engenharia — 26/12/2026

Pacote indicado em `aux/netneuro-workflow-opencode` revisado e preservado como
referência; versão adaptada instalada em `.opencode/skills/netneuro-workflow/`
com comando `.opencode/commands/netneuro.md`. Guia em `docs/workflow.md`.
Usa as skills atuais, recebimento pela plataforma e repasse mensal; execução
sequencial, diagnóstico sem escrita e implantação restrita ao escopo aprovado.
Não cria automaticamente CI, agentes, hooks, coletores ou funcionalidades.
Carregamento real da skill confirmado; presença do slash command na interface
ainda depende de conferência pelo operador. Checagem de setup e exemplo CSV
aprovados; testes locais do avaliador e diff verificados. Sem alterações ao produto,
integrações, configuração global, commit/push/deploy ou subagentes. Alterações
anteriores de Pix abaixo preservadas; instalação do workflow não as publica.

### Incremento Pix: webhook, conciliação, estornos e resultado da interface

Usuário validou manualmente Pix Sandbox hospedado: cobrança, recebimento simulado
e consulta confirmada. Depois autorizou ajustes recomendados. Incremento local:
endpoint Asaas autenticado por token exclusivo, reconsulta server-side, eventos
deduplicados, comando `reconcile_asaas_sandbox`, classificação financeira persistente
de estorno/análise sem apagar recibo, recuperação apenas de rejeição explícita e
título de resultado corrigido. Migração aditiva `patients/0011`; nova variável
opcional `ASAAS_SANDBOX_WEBHOOK_TOKEN`. Detalhes/ativação em `docs/asaas.md`.

316 testes PostgreSQL local aprovados; SQLite 298 aprovados/18 pulados. Ruff,
checagem de migrações, lint/typecheck/build e 3 testes Pix aprovados. Navegador local
com API fictícia em desktop/celular validou confirmação/análise/estorno sem overflow.
Sem commit/push/deploy, acesso ao Render ou chamada externa Asaas neste incremento.
Webhook hospedado ainda depende de publicação, migração, token e cadastro privado
no painel Sandbox. Não há agendador de conciliação, liberação de alerta financeiro,
notas, extrato ou repasses. Próximo passo: revisar/publicar apenas com autorização,
ativar webhook no ambiente existente e comprovar recebimento sem verificação manual.

### Pix Asaas preparado para homologação no Render, sem DEBUG

Usuário pediu que o Pix funcione no backend Render existente. Implementado gate
compartilhado entre transporte e disponibilidade: desenvolvimento local ou
`NETNEURO_HOMOLOGATION=true` com DEBUG falso, reservas habilitadas, cookies seguros,
redirect HTTPS, proxy explícito e módulo clínico bloqueado. Opt-in Asaas e chave
Sandbox continuam obrigatórios; host HTTPS sandbox fixo. Configuração hospedada
recusa chave/cliente inválido na inicialização sem revelar valores. PayPal e suas
exigências de homologação preservados. Nenhuma migração nova, dependência, conta
alterada, chamada externa Asaas, conexão ao banco Render, commit, push ou deploy.

Testes: 300 no PostgreSQL local descartável aprovados; SQLite 283 aprovados/17
pulados. Seis testes novos cobrem gate hospedado, segurança e CSRF/titularidade,
criação/confirmação idempotentes e desativação. Ruff/migrações, lint, typecheck,
build, dois testes Pix e cinco testes de deploy aprovados. Playwright local com
API fictícia: desktop 1440 e celular 390, código, confirmação e sem overflow ou
erro de console. Não prova operação no Render ou aceite externo do Asaas.

Próximo: operador revisar/publicar commit e configurar as três variáveis Asaas
no ambiente privado da API existente, mantendo DEBUG falso e homologação segura.
Instruções em `docs/asaas.md`. Confirmar aplicação de `patients/0010` pelo build
do commit implantado; os logs fornecidos até agora mostram execução, não migrações.
Dados de duplicidade (25 contas/2 grupos) eram do banco **local**, não do Render.
Nenhuma exclusão foi feita. Admin informado pelo usuário é o hospedado no Render.

### Histórico — segundo incremento local

### Asaas — cobrança Pix local e confirmação manual pelo backend

Segundo incremento implementado, sem repasses/dinheiro real. Cliente fictício
configurado por `ASAAS_SANDBOX_CUSTOMER_ID`, além de chave/opt-in existentes;
PayPal preservado. Migração `patients/0010_asaas_sandbox_payment.py` gerada e
testada, não aplicada ao banco habitual. Rotas `asaas-checkout` e
`asaas-verify-payment` da própria consulta, com CSRF e titularidade. Intenção
durável antes do POST; timeout nunca causa repostagem, recuperação exige uma
única cobrança compatível. Verificação server-side de `RECEIVED`, referência,
cliente, Pix, valor e vencimento; observação tardia vai para revisão. Código
copia e cola de teste na UI, sem imagem QR e sem webhook Asaas nesta etapa.
Instruções e limites: `docs/asaas.md`. Próximo: aceite externo pelo operador com
cliente fictício; depois webhook/conciliação e financeiro/notas/repasses.

Usuário relatou consulta externa de saldo bem-sucedida; o agente não fez chamada
Asaas nem leu `.env`. Avisos locais de configuração ainda sem diagnóstico.
Verificação: Ruff/migrações aprovados; SQLite 294 (277 aprovados/17 pulados);
PostgreSQL local descartável 294 aprovados, inclusive concorrência; lint,
typecheck, build e dois testes de contrato frontend aprovados. Playwright
desktop/celular com API fictícia: preparar código, bloqueio de troca para PayPal
e confirmação da listagem sem overflow ou erro de console. Não prova cobrança
externa. Sem dependências novas, commit, push ou deploy. Alterações locais.

### Histórico: primeiro incremento local, somente leitura

Usuário pediu completar financeiro/notas, documentos/assinatura, vídeo e menores,
confirmou repasse automático por Pix e escolheu Asaas. Contrato e pendências em
`docs/asaas.md`: não equivale a contratação nem autorização de dinheiro real.
Implementado cliente interno GET de saldo/cobrança/transferência, somente sandbox
local, com opt-in desligado por padrão, DEBUG exigido e bloqueio de chave Live.
HTTPS fixo sem redirects, timeout/limite de corpo, Decimal e erros sanitizados;
nenhuma rota/tarefa nova ou mudança no checkout PayPal. Chave lida literalmente
para preservar `$`; configuração de testes limpa credenciais/opt-in.
Sem novas dependências, migrações, alteração de banco, acesso a `.env`, conta externa,
chamada Asaas, commit, push ou deploy nesta etapa. O Git estava limpo no início;
as anotações históricas abaixo sobre mudanças não commitadas não descrevem essa retomada.
Próximos incrementos: chave Pix privada/titularidade, extrato/lançamentos, fechamento
e notas privadas antes de adicionar envio automático persistente e conciliável.
Calendário inicial aceito na conversa está documentado; regra de pagamento após
nota atrasada, enquadramento/habilitação da conta e condições comerciais seguem pendentes.
Demais frentes clínicas não foram liberadas nem implementadas neste incremento.
Verificação: `uv run ruff check .` aprovado; suíte
`uv run python manage.py test --settings=config.test_settings` encontrou 274 testes,
259 aprovados/15 pulados; `makemigrations --check --dry-run` com o mesmo settings
sem alterações; `git diff --check` aprovado. São 13 testes novos (12 do cliente e
um de configuração). Sem PostgreSQL, navegador ou build frontend nesta etapa:
não houve mudança em SQL, transações, modelos, rotas ou interface. Sem cobertura
percentual medida ou evidência externa do Asaas; transporte inteiramente simulado.

### Aceite integrado — validação local concluída

Usuário autorizou validar o fluxo completo. Adicionados três testes em
`patients/test_integrated_journey.py`, conectando cadastros, confirmação, sessão/CSRF,
revisão profissional, agenda, reserva, checkout/captura idempotente, avisos, remarcação,
janela/consentimento de contato, desfecho, cancelamento, gestão e recuperação de senha.
Transportes externos simulados; testes não comprovam Brevo ou PayPal reais.
QA desktop/celular usou Django real com PostgreSQL exclusivo descartável e sessões
separadas; cadastro, confirmação, reserva, pagamento verificado, duas áreas, cancelamento,
gestão/monitor e recuperação com novo login aprovados. Criação do pedido sintético após
falha foi pela API local, sem navegar a provedores. Código fixado só no harness temporário.
Corrigida lista desatualizada após checkout falho: chave do workspace inclui conta/seleção,
relendo reservas ao voltar à lista. Reprodução antes e depois registrada em
`docs/consultations.md`, seção “Aceite integrado local”; regressão UI ainda sem E2E autônomo.
261 testes PostgreSQL, SQLite 261 encontrados/15 pulados, 36 testes frontend, Ruff,
migrações, lint/typecheck/build e diff check aprovados. Sem commit, push ou deploy;
nenhum banco/conta persistente alterado. Banco de QA descartado e servidores encerrados.
Textos antigos do catálogo/perfil/FAQ corrigidos no incremento seguinte: diferenciam
reserva de teste, PayPal Sandbox sem dinheiro real e vídeo interno pendente. Suíte
frontend agora com 37 testes aprovados, lint/typecheck/build aprovados e navegador
local com API fictícia em desktop 1440 px/celular 390 px, sem overflow nas três páginas.
Não houve envio externo, pagamento ou deploy. Próximo passo: testar integrações externas atuais com o operador;
calendário e ações financeiras continuam dependendo de contrato, não presumir liberação.

### Endurecimento inicial de segurança — implementação local

Adicionado limite básico de login por identificador (10/minuto, chave HMAC no cache),
além do limite por origem, e parser JSON limitado a 512 KiB antes da desserialização.
Sem novas dependências, migrações ou ampliação de permissões; preservados os incrementos
de gestão em andamento. Contrato, limitações e evidência RED/GREEN em
`docs/authentication.md`, seção “Endurecimento inicial — login e entrada JSON”.
Ruff aprovado; SQLite 258 testes encontrados, 243 executados com sucesso/15 pulados;
nenhuma nova migração detectada. PostgreSQL e navegador não reexecutados neste
incremento, sem mudança de consultas/transações ou UI. Não é auditoria integral:
throttle não atômico e cache por processo permanecem; borda/cache distribuído,
revisão independente e validação hospedada pendentes. Sem scanner externo ou deploy.

### Fila operacional de consultas — terceiro incremento local

Implementado `/gestao/consultas` e GET `/api/v1/management/consultations/` e `{id}/`,
somente leitura, com permissão própria `patients.view_consultation_queue` e equipe ativa.
Filtros por categoria/IDs, totais sem duplicar recibos, paginação, detalhe com eventos
operacionais e recebimentos mínimos. Sem nomes/contatos/conteúdo clínico, aprovação
manual de pagamentos, reembolso, decisão ou encerramento de pendências. Leitura não
depende de novos agendamentos habilitados. Migração `patients/0009_consultation_queue_permission`
gerada, testada apenas em bancos descartáveis; não aplicada a banco persistente.
Contrato e limites em `docs/consultations.md`. 246 testes PostgreSQL aprovados;
SQLite 246 encontrados/15 pulados; Ruff, migrações, lint/typecheck/build e 36 testes
frontend aprovados. QA desktop/celular com API fictícia verificou filtros, paginação,
histórico, login/logout, vazio, erros e acesso negado, sem overflow horizontal.
Sem commit, push, deploy, alteração de contas ou chamada externa. Os três incrementos
continuam locais. Próximo passo sugerido: aceite integrado de ponta a ponta com contas
fictícias, antes de ampliar ações administrativas. Decisões financeiras precisam de
contrato específico e calendário mensal ainda depende do operador.

### Monitor de e-mails — segundo incremento local

Implementado `/gestao/emails`, com navegação compartilhada com revisão profissional,
login/logout reutilizados e API somente leitura `/api/v1/management/mail/`. Acesso exige
equipe ativa e permissão própria `accounts.view_mail_monitor`; nenhuma conta real alterada.
Filtros por situação/ID da conta, paginação e atualização manual; sem destinatários,
códigos, texto, dados clínicos ou reenvio. Classifica fila, processamento/retry, aceite,
recusa, tentativas esgotadas, descarte e encerramento legado sem motivo; aceite não é entrega.
Migração aditiva `accounts/0006_mail_monitor` gerada, exercitada só nos bancos de testes;
default no banco preserva INSERT de workers antigos. Não é histórico completo: códigos usados
continuam removidos pelo fluxo existente. Contrato em `docs/authentication.md`.
240 testes PostgreSQL aprovados; SQLite 240/15 pulados; Ruff, migrações, lint/typecheck/build,
33 testes frontend e QA desktop/celular com API fictícia aprovados. Sem envio externo novo,
alteração de credenciais, migração persistente ou deploy. A fila de gestão de consultas
somente leitura foi implementada no terceiro incremento acima; ações financeiras exigem contrato.

### Confiabilidade de e-mails — primeiro incremento local

Usuário confirmou recebimento pela Brevo e a tela “E-mail confirmado” na hospedagem.
Após isso autorizou execução por etapas. Implementado localmente o primeiro incremento:
confirmação distingue código enfileirado de pedidos barrados pelo minuto/hora, com prazo
informado pelo backend. Pedidos limitados preservam o código anterior; recuperação mantém
resposta genérica sem enumeração. Sem migração, novas dependências ou troca de provedor.
232 testes PostgreSQL aprovados; SQLite 232 encontrados/15 pulados; Ruff, migrações,
lint/typecheck/build e 19 testes públicos aprovados. QA desktop/celular local usa API
fictícia, sem envio real. Publicação pendente; nenhuma credencial acessada neste incremento.
O acompanhamento restrito de falhas foi implementado no segundo incremento acima, distinguindo
fila/aceite pelo provedor de entrega real. Depois, fila de consultas com pendências e aceite
integrado. Domínio próprio autenticado e teste externo
de recuperação dependem do operador; não marcá-los como concluídos.

### Revisão profissional em `/gestao` — implementação local

Primeira etapa do portal administrativo: fila de revisão de cadastros profissionais em `/gestao`, com login próprio e permissões por responsabilidade (`view_review_queue` e `decide_review`). A decisão exige justificativa, versão atual do perfil, CRP digitado na aprovação e bloqueia revisão do próprio cadastro; aprovar publica no catálogo, suspender o retira. Cada decisão gera registro em `ProfessionalReview` (migração `professionals/0006_professional_review`) com responsável, versão, situação anterior, CRP conferido e data. Administração e perfil de atendimento aparecem em colunas separadas no Django Admin; conta de superusuário sem cadastro assistencial deixa de ser exibida como "Paciente". Testes: 229 no PostgreSQL (incluindo concorrência entre dois revisores) e 35 no frontend; lint, typecheck e build aprovados; aprovação fictícia verificada no navegador em desktop e celular. Publicação pendente. Próximas etapas do plano: consultas/suporte, monitoramento de e-mails, conciliação financeira, notas e repasses; calendário financeiro continua indefinido.

### Recuperação e notificações — implementação local

Migração `accounts/0005_email_notifications`. Brevo via HTTPS implementada e testada com respostas simuladas. O operador informou que cadastrou as variáveis no Render. Na homologação, o Gunicorn processa a fila enquanto a API está ativa. Início, envio simulado e encerramento verificados localmente com PostgreSQL. Após publicar esta alteração, ativar `NETNEURO_MAIL_ENABLED=true` e validar a entrega externa em Meus dados. Roteiro em `docs/authentication.md`.

### Edição do cadastro — implementação local

`/conta/dados` permite editar nome, e-mail, nascimento cadastrado e telefone do paciente. A profissional acessa os dados da conta em Meu perfil. A troca do telefone do paciente revoga os consentimentos vigentes por consulta. Sem migração. Testes locais: 211 no PostgreSQL e 35 no frontend aprovados; edição no celular, novo login e cancelamento no desktop verificados com dados fictícios. Publicação pendente.

### WhatsApp nos dois painéis — implementação local

O operador confirmou o fluxo de pagamento. A versão local acrescenta autorização
opcional por consulta e janela de contato, sem migração. Ver `docs/consultations.md`.
QA sintético: autorização pelo paciente em tela móvel e botão habilitado para a
profissional em desktop. Teste externo da conversa pendente. Para testes isolados
com PostgreSQL, usar `NETNEURO_SKIP_DOTENV=true` e configuração local explícita.

### Cadastro único e primeira consulta independente (14/12/2026)

O operador confirmou pagamento Sandbox na versão anterior. O novo fluxo está local:
ver `docs/patient-registration.md` e `docs/consultations.md`. Novo backup criptografado
de 14/12 às 17:06 UTC: restauração isolada em PostgreSQL 18 registrada como PASS,
SHA-256 e tamanho conferidos. Confirmar a remoção do IP temporário no Render.
Aplicar `patients/0008_independent_booking` no deploy do backend antes de testar
o frontend. Após gravar reservas diretas, não reverter a migração nem voltar ao
backend que pressupõe vínculo obrigatório; se houver falha, suspender novas reservas,
conciliar pedidos em curso e corrigir para frente. Revalidar em homologação com
contas fictícias autorizadas e sem vínculo, incluindo retorno automático e webhook.

As anotações abaixo registram o histórico das versões anteriores.

### Backup local concluído em 14/12/2026

Atualização 14/12/2026: o assistente temporário abaixo foi substituído por
`bash scripts/backup-render.sh` na raiz (Linux/WSL, Docker local ativo,
pg_dump 18, GnuPG e certificados do sistema). O teste `bash scripts/backup-render.sh --test`
passou com dados fictícios, incluindo rejeição de senha incorreta e restauração
em PostgreSQL 18 isolado sem rede (tmpfs de 2 GiB). Para o banco real, guardar
a senha separadamente, usar a External Database URL de bd-netneuro só no terminal
e revogar o IP temporário mesmo se houver falha. Em `~/Backups/netneuro/<execução>/`,
`verification.json` com `database_restore=PASS` indica restauração sem donos/ACLs
e presença de migrações Django. O operador executou a cópia criptografada de
`bd-netneuro`; conferidos PASS e SHA-256 do arquivo. O operador confirmou pelo
painel o bloqueio de todo acesso público. Após o bloqueio, `/api/v1/ready/`
retornou `ok` no Render e via Vercel na versão já hospedada.

Pré-publicação: 199 testes aprovados em PostgreSQL 18 descartável, 32 no Node,
Ruff, lint, typecheck, build e consistência de migrações aprovados. As duas novas
migrações locais criam a tabela de pedidos Sandbox e adicionam WhatsApp opcional.
Próximo passo: confirmar DEBUG e homologação desativados no serviço e seguir
`docs/deployment.md` §4 para publicar. PayPal externo ainda não validado.

#### Histórico anterior ao backup (superado)

Usuário informou não ter backup de `bd-netneuro`, autorizou cópia criptografada
nesta máquina e confirmou PostgreSQL 18 no Render. Clientes locais pg_dump e
pg_restore são 18.6; GnuPG disponível. Servidor PostgreSQL 18 local não encontrado;
não instalar nem usar o PostgreSQL 17 do compose para provar restore de dump 18.
Assistente descartável em `/tmp/opencode/netneuro-backup-wizard.sh`, com helper
`netneuro-backup-private.py`: operador libera somente seu IP temporariamente,
informa URL oculta no terminal, escolhe senha, copia via TLS verificado/read-only
e criptografa em fluxo para `~/Backups/netneuro/<execução>/database.dump.gpg`.
Não lê `.env`, não salva conexão/senha, não exibe dados nem restaura sobre o banco.
Após decifrar/ler integralmente o arquivo sem exibir SQL, escreve verification.json
com hash, tamanho e **database_restore=PENDING**; depois solicita revogar a regra
temporária. A leitura do arquivo não prova recuperação em servidor PostgreSQL.
Sintaxe Bash e 4 testes sintéticos do helper aprovados (URL/TLS, ausência de TTY,
GPG ida/volta/senha errada, falha de pipeline). Nenhuma conexão Render ou cópia
real foi executada pelo agente. Execução e restauração isolada continuam pendentes;
não publicar migrações com base apenas na preparação deste assistente.

### Atualização: homologação Vercel + Render autorizada pelo usuário

Preparado opt-in `NETNEURO_HOMOLOGATION` com `DJANGO_DEBUG=false`, credenciais
Sandbox completas (incluindo webhook), origem HTTPS exata em CSRF e proxy seguro.
`BOOKINGS_ENABLED = DEBUG or NETNEURO_HOMOLOGATION`; referências abaixo à expressão
antiga são históricas. `CLINICAL_DRAFTS_ENABLED = DEBUG` permanece inalterado.
Removida a lista de IDs na versão local: pacientes adultos com cadastro completo e
profissionais aprovadas podem testar com contas novas ou existentes. Configuração
incompleta impede inicialização com erro sanitizado. Novos testes em
`test_hosted_sandbox.py` e `test_security_settings.py`; Blueprint lista variáveis,
mas não modifica serviço manual existente. Roteiro em `docs/deployment.md`, seção 4.

Nenhuma publicação, acesso ao banco remoto, leitura de credenciais ou alteração de
painel foi executada pelo agente. Backup e restauração isolada confirmados acima.
Não criar outro Blueprint
ou substituir `bd-netneuro`. Depois, publicar bloqueado, configurar PayPal/webhook e
testers no Render e só então ativar. QA PayPal externo e QA hospedado pendentes.

Verificação deste incremento: Ruff aprovado, PostgreSQL 199 testes aprovados,
SQLite 199 encontrados/14 pulados, migrações consistentes, lint/typecheck/build
aprovados e 32 testes Node aprovados. Um teste SSR detectou mudança na frase de
alerta sintético; preservada a frase e reexecutados build e suíte com sucesso.
Não foi repetido QA interativo em navegador neste incremento de configuração.

Autoavaliação (1–5): precisão 4 (testes locais, sem prova da infraestrutura remota);
completude 3 (ativação hospedada e backup pendentes); clareza 4 (roteiro explícito,
mas histórico abaixo ainda descreve etapas locais); ação 4 (ordem e variáveis
documentadas, painéis exigem operador); concisão 4 (histórico extenso preservado).
Média 3,8. Prioridades: confirmar recuperação do banco; configurar e testar a
homologação remota; consolidar o histórico após publicação. O resultado deve ser
avaliado como preparação testada, não como entrega hospedada concluída.

Adaptador PayPal Sandbox implementado após autorização do usuário: Orders v2 via
HTTP padrão, OAuth somente no backend, origem API fixa sandbox, sem novo SDK ou
opção Live. `checkout/` cria/reutiliza pedido com referência opaca/valor/moeda/recebedor;
`verify-payment/` consulta, captura aprovação elegível e consulta novamente antes de
usar a porta financeira existente. Chaves persistentes e idempotentes; timeout e
erros sanitizados; URL de aprovação restrita ao checkout sandbox. Adicionados
`PAYPAL_SANDBOX_MERCHANT_ID`, `PAYPAL_SANDBOX_RETURN_ORIGIN` e webhook ID opcional
ao exemplo/settings. Usuário ainda precisa preencher os novos campos pessoalmente.
Não foi aberto `.env` nem feita chamada externa usando suas credenciais.

Webhook de sandbox verifica assinatura pela API oficial, preserva corpo bruto e
consulta pedido previamente vinculado; não confia nos dados financeiros do evento.
Comando `reconcile_paypal_sandbox` recupera recebimentos sem iniciar captura; sem
scheduler. Migração aditiva `patients/0007` gerada pelo Django, somente exercitada
em bancos efêmeros. UI permite preparar checkout, abrir sandbox e verificar; contato
WhatsApp só após confirmação. `BOOKINGS_ENABLED = DEBUG` e bloqueio clínico mantidos;
sem Pix, reembolso efetivo, repasse, vídeo interno ou publicação. Roteiro e requisitos
do teste externo em `docs/deployment.md`; não declarar integração externa validada
ou fluxo hospedado concluído com base nos mocks.

Evidência do adaptador: Ruff, 194 testes PostgreSQL, SQLite 194 encontrados/14 pulados,
consistência de migrações, lint/typecheck/build, 32 testes Node e diff sem erros
aprovados. QA Chromium local com banco PostgreSQL efêmero e transporte PayPal
substituído em processo descartável: preparar pedido/link → captura/verificação
sintéticas → confirmação nas duas áreas → contato WhatsApp. Repetir verificação e
recarregar não duplicou recibo. Corrigida colisão de keys React entre pagamento e
contato, que duplicava blocos visualmente; repetição final manteve um de cada.
Sem overflow em 1440/390 px, resultado recebe foco, 403 esperado em sessão anônima.
Nenhum link externo foi aberto, nenhuma chamada PayPal/WhatsApp real executada,
nenhuma credencial real lida. Servidores próprios encerrados e banco QA removido.
Não foram medidos cobertura percentual nem feitos teste sandbox externo, review
independente ou prova operacional de webhook/reembolso/backup hospedado.

Preparação PayPal Sandbox: usuário criou contas Business/Personal e app REST NetNeuro.
Adicionados `PAYPAL_SANDBOX_CLIENT_ID` e `PAYPAL_SANDBOX_CLIENT_SECRET`, opcionais e
vazios por padrão, ao settings e `backend/.env.example`; procedimento protegido em
`docs/deployment.md`. Nenhuma credencial real foi lida/preenchida, nenhum `.env` foi
alterado e nenhuma chamada PayPal foi feita. Isso **não implementa** checkout,
captura/webhook/conciliação nem habilita agendamento hospedado. Próxima etapa é
implementar o adaptador sandbox, com idempotência, validação financeira e de recebedor.

WhatsApp em 08/12/2026: usuário escolheu temporariamente os telefones das próprias profissionais. Implementado campo privado `whatsapp_phone`, edição com revisão sem despublicar ao mudar só o número, migração aditiva `professionals/0005` e `POST contact/` restrito aos participantes de consulta paga/confirmada, elegível, sem análise e antes do fim. Telefone não integra catálogo ou listagens; consulta explícita com CSRF/no-store. Paciente recebe aviso e link externo sem texto/dados clínicos; chamada manual, sem presença/gravação ou sala integrada. Não foi aberto WhatsApp nem enviada mensagem. Confirmação no QA continua recibo sintético interno, não sandbox externo. Provedor/conta de pagamento pendentes; bloqueios de agendamento hospedado e prontuário preservados. Contrato detalhado em `docs/consultations.md`. Sem alteração remota ou publicação; trabalho anterior de e-mail preservado.

Verificação do contato: Ruff, 183 testes PostgreSQL, SQLite 183 encontrados/14 pulados, consistência de migrações, lint/typecheck/build, 32 testes Node e diff sem erros aprovados. QA Chromium local com PostgreSQL efêmero: profissional salva telefone; paciente acessa consulta confirmada por recibo sintético interno e revela link sem navegar externamente; foco no resultado e ausência de overflow em 1440 e 390 px. Console apresentou 403 esperado da sessão anônima. Servidores próprios encerrados com SIGTERM e banco sintético removido. Migração nova não aplicada a dados persistentes existentes nem remotos. Não foi realizada chamada WhatsApp ou cobrança sandbox real; fluxo completo hospedado continua pendente.

Incremento de acesso por e-mail em 08/12/2026: cadastro público com nome/sobrenome/e-mail/senha, sem username visível; login por e-mail/senha para pacientes, responsáveis e profissionais. Nomes repetidos permitidos; restrição `Lower(Trim(email))` para e-mails não vazios. Migrações `accounts/0003` (checagem sem dados pessoais nos logs) e `0004` (constraint) geradas pelo Django; duplicidades bloqueiam sem alterar contas. Contas antigas, senhas, vínculos, Admin por username e API anterior preservados. Contas legadas sem e-mail precisam de revisão administrativa autorizada para acessar pelo novo formulário. Backend deve ser publicado/verificado antes do frontend; ver `docs/deployment.md`. Não implementados verificação de posse do e-mail ou recuperação de senha. Nenhuma alteração remota, commit/push/deploy executado pelo agente.

Verificação: Ruff, 178 testes PostgreSQL local (incluindo migrações e corrida de cadastro), SQLite 178 encontrados/14 pulados, consistência de migrações, lint/typecheck/build, 32 testes Node e diff sem erros aprovados. QA local com banco sintético separado confirmou cadastro sem username, login com e-mail em maiúsculas, saída e formulário sem overflow em 1440 e 390 px. Primeira tentativa foi rejeitada por CSRF porque a porta dedicada não estava na lista; corrigida somente a variável de origem do processo de QA, sem mudar proteções do projeto. Console registrou os 403 esperados da sessão anônima e dessa tentativa rejeitada. Servidores próprios encerrados com SIGTERM (143 esperado) e banco sintético de QA removido. Não prova funcionamento na infraestrutura hospedada.

Incremento de reservas em 08/12/2026: `docs/consultations.md` é o contrato atualizado. Implementados núcleo transacional adulto, reserva por até 15 minutos, expiração efetiva sem worker, exclusão de ocupação do catálogo, listagens de participantes, cancelamento, pedido de reembolso, remarcação atômica com histórico e desfecho profissional explícito. Novas páginas `/conta/consultas` e `/profissional/consultas`; calendário existente preservado. `patients/0006` gerada pelo Django, aplicada somente em bancos efêmeros de teste/QA. Recebimentos são testes da porta interna `apply_verified_payment`, sem API pública para forjar aprovação. **Não foram integrados PSP, Pix, webhooks, estorno, fila de gestão ou vídeo.** Checkout/sala falham explicitamente sem produzir cobrança/sala. `BOOKINGS_ENABLED = DEBUG` bloqueia o incremento em hospedagem; bloqueio clínico preservado. Próxima etapa depende de escolha autorizada dos provedores e revisão do modelo comercial, validade Pix/reserva, operação/backup. Não declarar concluído o fluxo até videochamada. Sem commit/push/deploy nem mudança dos dados persistentes existentes; alterações anteriores de deploy foram preservadas.

Verificação final das reservas: Ruff, 166 testes no PostgreSQL local (incluindo concorrência), 166 no SQLite isolado (13 pulados, sem equivalência de locks), consistência de migrações, lint/typecheck/build e 32 testes Node (19 SSR/HTTP, 8 calendário, 5 deploy) passaram. QA Chromium com PostgreSQL efêmero: seleção → login → reserva → recibo sintético interno → remarcação → cancelamento/pedido de reembolso; mesma reserva na área profissional, recarga, foco de feedback e ausência de overflow em 1440×900 e 390×844. Corrigida revisão de escolha obsoleta após reservar. Navegação profissional final sem erros de console; acesso anônimo inicial gerou 403 esperado. Tentativa inicial em `next dev` teve HMR bloqueado por origem, então a exploração foi repetida com build/start sem enfraquecer a configuração. Portas dedicadas de QA encerradas com SIGTERM (143 esperado); banco exclusivamente sintético de QA removido. Sem teste de PSP/video real, fila administrativa operacional, cobertura percentual ou revisão independente. Testes Node emitem aviso não bloqueante de detecção de módulo TypeScript.

Atualização em 08/12/2026: usuário autorizou deploy automático após `git push` na `main`, tanto Vercel como Render. `frontend/vercel.json` habilita somente `main`; `render.yaml` usa `branch: main`, `autoDeployTrigger: commit` e filtro `**` para disparar inclusive com mudanças fora de `backend`. Isso supera as referências históricas abaixo a deploy automático desativado. Serviço Render criado manualmente exige configurar On Commit e Included Paths `**` no painel; não criar outro Blueprint/banco nem trocar DATABASE_URL. Procedimento em `docs/deployment.md`. O agente não fez commit/push, sincronização de Blueprint ou alteração remota. Migrações do build exigem revisão antes do push; prontuário remoto e uso de dados reais continuam bloqueados.

Incremento solicitado em 08/12/2026: mostrar busca e profissionais já na página principal, usando a organização do catálogo da Psitto como referência, sem copiar dados/marca. Implementado em `/` reutilizando `PublicDirectory`: perfis e calendários publicados logo na entrada, com filtros/paginação na raiz; conteúdo institucional abaixo, sem banner grande antes da lista. `/psicologas` e portais separados preservados. Aprovação continua obrigatória; ausência de profissionais e falha da API têm estados distintos. Lint/typecheck/build, 18 SSR/HTTP, 8 calendário e 3 deploy passaram. QA local sintético em desktop/celular confirmou cards visíveis na primeira viewport, busca e limpeza, foco por teclado e ausência de overflow global/erros de console na navegação final. Sem backend, migração, commit, push ou deploy neste incremento. O site hospedado só receberá essa mudança após publicação autorizada.

Preparação seguinte solicitada: Vercel + Render, ambos gratuitos. `render.yaml` define API/PostgreSQL Free sem deploy automático; `frontend/vercel.json` configura o workspace e desativa publicação Git automática. WhiteNoise foi adicionado para assets do admin (lock atualizado), readiness consulta banco sem expor conexão, e confiança de proxy HTTPS é explícita. Node 24.x e Python 3.14 configurados; origem Django validada antes do build Vercel. Roteiro canônico em `docs/deployment.md`. Nenhuma publicação, migração remota, conta real ou recurso pago foi criado. PostgreSQL Free expira em 30 dias, não oferece backup e não é adequado ao uso clínico real. DEBUG permanece desativado na configuração hospedada e prontuário continua bloqueado: o pedido de deploy não autoriza contornar esse bloqueio. Preservar todos os dados existentes; não copiar o banco local para a nuvem.

Verificação desta preparação: lint, typecheck, build, 3 testes de configuração de deploy, 16 SSR/HTTP, 8 de calendário, Ruff, 142 testes PostgreSQL local, consistência de migrações, sintaxe do script e diff aprovados. SQLite isolado: 130 aprovados/12 pulados. Node emitiu aviso não bloqueante de detecção de módulos nos testes TypeScript. Não houve mudança visual ou novo QA de navegador; encaminhamento de cookies e sessão na infraestrutura hospedada ainda depende do smoke test manual após publicação autorizada.

Atualização mais recente: usuário solicitou concluir prontuário; incremento de finalização interna e adendos implementado nas APIs/telas adultas de desenvolvimento. Cada profissional revisa/finaliza individualmente: nada foi finalizado automaticamente. Original preserva texto, identificação, autoria e datas; correções são anexadas com justificativa, autoria e data verdadeira. Vínculo encerrado permanece só para leitura, inclusive rascunhos pendentes e adendos. Migração patients/0005 gerada, não aplicada ao banco persistente local; QA usa banco efêmero exclusivamente sintético. Contrato completo em `docs/clinical-record.md`. Menores, documentos/assinatura/entrega e uso real continuam pendentes; não remover o bloqueio de produção ou conceder privilégios por indicação de RT. Dados fictícios existentes foram preservados conforme pedido do usuário; testes continuam sintéticos e isolados.

Verificação final deste incremento: Ruff, 134 testes PostgreSQL, consistência de migrações, lint/typecheck/build, 16 testes SSR/HTTP e 8 de calendário aprovados. SQLite isolado: 122 aprovados/12 pulados. QA com API real em PostgreSQL efêmero confirmou gravação/finalização/adendo/recarga sem falhas; sessão inicial em SQLite teve respostas 500 de lista em operações paralelas e não foi considerada equivalente ao PostgreSQL. Outros cenários de navegador e limites constam no documento clínico. Serviços de QA encerrados e PostgreSQL efêmero removido; sem migração persistente, conta real, commit ou deploy. Próximas etapas dependem dos contratos de menores e documentos já registrados; não abrir menores por simples cadastro ou checkbox.

Incremento posterior aprovado por “pode ser”: guarda institucional pela NetNeuro como decisão de produto, sem acesso clínico automático da administração. Não equivale a RT/PJ/contratos formalizados. Implementado primeiro editor de rascunhos adultos em `/profissional/pacientes/{vinculo_id}/prontuario`, com API própria, versão/conflitos, autoria, eventos mínimos e consulta somente leitura após encerramento. Backend bloqueado com DEBUG desativado; somente dados sintéticos e desenvolvimento. Migração patients/0004 gerada, não aplicada pelo agente ao banco persistente. Detalhes atuais em `docs/clinical-record.md`. Menores, finalização, adendos, documentos e uso real continuam pendentes. Esta atualização supera os trechos históricos abaixo que dizem não haver qualquer editor ou decisão de guarda.

Atualização normativa/preparatória em 07/12/2026: usuário pediu finalizar prontuário, reafirmou inclusão de menores e esclareceu que administra o sistema, com intenção de indicar psicóloga para responsabilidade clínica. `docs/clinical-record.md` agora concentra matriz de funções, checklist ordenado e fontes oficiais CFP/CRP/LGPD; `docs/minors-care.md` registra manutenção dos menores no escopo. Indicação não é aceite/regularidade/formalização de RT, nem decisão aprovada de custódia. Não atribuir conta ou permissão a pessoa real, não conceder acesso clínico universal e não declarar conformidade. Acrescentados quatro testes de regressão em `backend/apps/patients/test_care.py` sobre privilégios administrativos, isolamento, menores e alegação de cargo clínico. Nenhum endpoint clínico, autorização de menores, cargo de RT ou prontuário foi criado nesta etapa. Primeiro bloqueio antes de abrir registros: formalizar contrato de guarda e escopo com responsável clínica/CRP; seguir o checklist em vez de recriar o plano.

Verificação desta etapa preparatória: Ruff, 105 testes PostgreSQL, verificação de migrações e diff aprovados; em SQLite isolado, 100 aprovados e 5 pulados. Sem alteração de frontend ou novo QA de navegador. `frontend/next-env.d.ts` já estava modificado e foi preservado. Sem migração aplicada, conta real, commit ou deploy.

Incremento de vínculo adulto autorizado e implementado: ver `docs/care-relationships.md`. Solicitação pelo paciente, aceite profissional, retirada pendente, pedido de encerramento e encerramento profissional com eventos transacionais. Novas telas `/conta/acompanhamentos` e `/profissional/pacientes`; migrações geradas, não aplicadas ao banco de desenvolvimento pelo agente. Menores e prontuário permanecem bloqueados. As decisões de encerramento, histórico próprio e proibição de apagar/sobrescrever finalizados foram incorporadas em `docs/clinical-record.md`; trechos históricos abaixo que as consideram pendentes estão superados por este parágrafo. Próximo incremento: especificar custódia e escopo dos registros antes de implementar prontuário com rascunho/finalização/adendos. Não implementar automaticamente.

Incremento posterior em 07/12/2026: usuário autorizou melhorias usando as referências de experiência/prontuário. Skills adaptadas instaladas em `.opencode/skills/netneuro-experience-architecture/` e `.opencode/skills/netneuro-intelligent-clinical-record/`, carregamento confirmado. Funções profissionais existentes foram separadas entre `/profissional` (visão geral), `/profissional/agenda`, `/profissional/perfil` e `/profissional/cadastro`. Cadastro familiar movido para `/conta/menores`, mantendo entrada em `/conta`. Contratos backend inalterados; não há prontuário funcional. `docs/clinical-record.md` registra o desenho longitudinal e bloqueios de vínculo/custódia; ativação, encerramento e acesso histórico precisam de decisão antes de conceder acesso clínico. Não conectar IA ou criar pacientes globais. Lint/typecheck/build, 14 testes SSR/HTTP e 8 de calendário passaram; QA Chromium sintético desktop/celular descrito em `docs/workspaces.md`. Não houve migração, commit ou deploy neste incremento.

Projetar a plataforma inteira, e não apenas cadastro e agenda: paciente, responsável por menor, profissional, operação e financeiro; jornada do agendamento até atendimento, prontuário, documentos/relatórios e repasse. Construção incremental, preservando o projeto existente.

## Fontes de verdade

- `AGENTS.md`: limites, arquitetura acordada, segurança e verificações.
- `README.md`: inicialização do ambiente e capacidades atuais.
- `docs/architecture.md`: desenho integral e decisões ainda pendentes.
- `plans/netneuro-completo.md`: marcos e dependências; ainda não é plano executivo integral aprovado.
- `GLOSSARY.md`: conceitos do domínio.
- `docs/minors-care.md`: fluxo recomendado acolhido para menores, acesso ao prontuário e critérios para implementação futura.
- `docs/patient-registration.md`: cadastro inicial implementado, contrato da API, migrações e limites.
- `docs/professional-calendar.md`: agenda profissional já entregue, suas verificações e limitações.
- `docs/ai-tooling.md`: configuração das ferramentas e skill de CRP.

## Estado na pausa

**Atualização de direção:** usuário reforçou a separação entre site público/paciente (descoberta, futuro agendamento/pagamento) e portal profissional (agenda, pacientes vinculados e futura clínica). `/profissional` agora tem cabeçalho/rodapé próprios, sem navegação promocional; formulários identificam seu público. Detalhes em `docs/workspaces.md`. Não houve implementação de prontuário, reservas, pagamentos ou liberação de pacientes para profissionais. O usuário informou que já aplicou as migrações do cadastro inicial; isso não foi novamente inspecionado no banco.

**Já existente, conforme entregas anteriores:** contas/sessão, cadastro e revisão de profissionais, catálogo público, preferências e disponibilidade; calendário privado semanal/diário em `/profissional`. Os blocos são disponibilidade, não consultas reservadas. Revalidar esses fluxos antes de mudanças que os afetem.

**Produzido nesta sequência:** arquitetura integral, plano, glossário, contrato para menores e instalação adaptada da skill `netneuro-crp-verification` em `.opencode/skills/`. A skill foi carregada com sucesso. O original indicado em `aux/netneuro-crp-verification-opencode/` foi preservado; autorização de leitura foi específica a essa referência, não a todo `aux/`.

**Novo incremento implementado:** conta `guardian` sem paciente adulto automático; conta `patient` também pode cadastrar responsabilidade; nascimento autodeclarado do responsável adulto, paciente menor separado e vínculo sempre pendente, listagem/detalhe próprios e formulário em `/conta`. Sem login do menor. Datas e permissões são avaliadas no backend; a maioridade remove acesso aos metadados, sem excluir histórico. Migrações geradas e testadas, mas ainda não aplicadas ao banco persistente de desenvolvimento.

**Não implementado:** verificação de responsabilidade/identidade, correção de cadastro, inclusão de segundo responsável, autorização escrita, reservas reais, vínculo clínico, prontuário, documentos, financeiro e integrações externas. Vínculo pendente permite apenas acompanhar o próprio cadastro; não é legitimidade clínica.

**CRP:** o contrato oficial CRP 01 examinado documentou dados agregados/publicações, sem consulta individual por inscrição. Não foi comprovada ausência de toda API do CFP; eventual integração exige contrato autorizado e suficiente. Hoje `crp_verified_at` é conferência administrativa. Registro, identidade, aprovação interna e elegibilidade são distintos. Sem automação habilitada, selo novo ou bloqueio por vencimento. Prazos 7/14/3 dias do material original não foram aprovados.

**Menores:** usuário confirmou atendimento online com cadastros separados de responsável e menor; acolheu fluxo com verificação do vínculo, autorização escrita e avaliação profissional. Acesso próprio do adolescente e métodos de verificação/assinatura não estão decididos. Não negar genericamente o direito do representante legitimado ao prontuário; distinguir materiais exclusivos da profissional. Guardas conflitantes e maioridade precisam do procedimento descrito no contrato e de validação profissional/jurídica.

## Próxima ação recomendada

1. Ler este resumo e as fontes relevantes; executar `git status --short`, preservando todos os arquivos existentes.
2. Confirmar com o usuário o próximo incremento do marco 2: correção auditável dos dados e/ou revisão de identidade/responsabilidade, fechando critérios de evidências, retenção e permissões antes de implementar. O cadastro inicial com vínculo pendente já foi aprovado e implementado. Revisão auditável de CRP pode ser incremento separado; não tratá-la como escolha já autorizada.
3. Fechar apenas as pendências necessárias ao incremento: representação/autorizações e revisão profissional para menores; política de evidências/identidade se for CRP. Não inventar decisões.
4. Carregar skills locais pertinentes, examinar modelos/rotas/testes e definir critérios de aceite. Implementar backend, interface e testes do escopo aprovado, sem promover dados legados ou introduzir novas stacks.
5. Atualizar o status e executar as verificações exigidas para as mudanças efetivas.

Outras decisões abertas: tipos de relatórios/documentos, quem agenda e paga, ativação/encerramento de vínculo clínico, prazo de reserva, cancelamentos/faltas/estornos, competência fiscal e mês de repasse, provedores. Regras financeiras confirmadas permanecem no `AGENTS.md`; não resolver o calendário por suposição.

## Verificações e estado do ambiente

- Na entrega da skill: `python3 .opencode/scripts/check_setup.py` passou, reconhecendo sete skills e os guardrails locais; carregamento de `netneuro-crp-verification` confirmado; `git diff --check` passou.
- Na retomada, foram alterados backend/frontend de cadastro; a suíte passou em SQLite e PostgreSQL local, e lint/typecheck/build foram executados. QA Chromium com PostgreSQL temporário cobriu desktop 1440 px e celular 390/320 px. Detalhes em `docs/patient-registration.md`; não comprova fluxos clínicos/documentais futuros.
- Há mudanças locais não commitadas, inclusive documentos novos e a skill. `frontend/next-env.d.ts` já estava modificado antes desta configuração; não reverter nem editar por rotina.
- Nenhum commit, push ou deploy foi feito nesta sequência. Nenhum processo autônomo foi configurado para continuar o trabalho durante a pausa. Estado de serviços de desenvolvimento não foi verificado neste encerramento; não presumir que estejam ativos nem encerrar processos desconhecidos.
- Não há nova instalação de memória, serviço externo ou dependência para retomar; este arquivo é o ponto de continuidade local.

## Pedido pronto para retomar

> Continue a NetNeuro lendo `docs/retomada.md`, `AGENTS.md` e o estado atual do Git. Confira as pendências do plano integral e proponha o próximo incremento verificável antes de alterar regras ou dados. Preserve o trabalho existente; não faça deploy nem abra subagentes.
