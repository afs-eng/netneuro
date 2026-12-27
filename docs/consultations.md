# Reservas e consultas adultas — desenvolvimento

Incrementos iniciados em 08/12/2026. **Não é atendimento real liberado.** Reserva,
gestão e adaptador PayPal Sandbox (pedido/captura/verificação/webhook) implementados;
o operador confirmou o primeiro recebimento Sandbox no fluxo anterior. Retestar o novo
checkout na hospedagem. Reembolso efetivo e provedor de vídeo ainda pendentes.
Não usar dinheiro nem informações reais. O QA local do adaptador usa transporte fictício.

Atualização: usuário escolheu temporariamente **WhatsApp da própria profissional**,
não sala de vídeo integrada. O contato privado foi implementado conforme seção abaixo;
isso não habilita reservas hospedadas. Pagamento usa apenas sandbox quando configurado.

## Contrato implementado

- O paciente adulto escolhe horário no catálogo e entra em `/conta/consultas`.
- Requer cadastro adulto completo para iniciar a reserva. Não exige vínculo clínico.
  Pedido de encerramento em curso e encerramento por decisão profissional impedem
  novas reservas/remarcações com a mesma profissional. Menores continuam bloqueados.
- `patients/0008_independent_booking` preserva as consultas antigas pelo vínculo original.
  Novas reservas referenciam diretamente o paciente e a profissional. O banco exige
  exatamente uma dessas formas. A profissional só acessa consultas após pagamento,
  incluindo o histórico com reembolso solicitado. A reserva não libera prontuário.
- A seleção por GET não grava reserva nem cria cobrança. O paciente aceita a versão
  `2026-12-08` das regras ao enviar a reserva autenticada com CSRF.
- Até 15 minutos de reserva, limitada ao início da sessão. Repetir a mesma escolha
  enquanto vigente retorna a mesma reserva, sem prorrogar seu prazo. Uma reserva
  pendente por paciente limita ocupação especulativa.
- A expiração é efetiva pela comparação de `expires_at` com o relógio do backend:
  o horário volta a ser oferecido sem depender de worker. A linha histórica fica
  `reserved` no banco, mas a API a apresenta como `expired`. Não há job remoto ativo.
- Preço e parcela profissional são fotografados em centavos: BRL 10000/4000.
  Parcela registrada não é repasse realizado ou dívida por falta. Não há split,
  mensalidade SaaS, OAuth por psicóloga, emissão fiscal ou transferência.
- Horário, duração e intervalo final ficam preservados na reserva. Alterar a
  disponibilidade não modifica uma consulta existente. O calendário público omite
  sobreposições com reservas vigentes e consultas confirmadas, sem revelar pacientes.
- Escritas do núcleo usam transação e locks na ordem paciente → profissional →
  vínculo → consulta. O lock da profissional é o mesmo da edição da disponibilidade.
  A trava do paciente também protege contra consultas simultâneas com profissionais
  diferentes. SQLite não valida esses locks.

## Conclusão auditável — incremento local de 27/12/2026

`POST /api/v1/me/consultations/{id}/outcome/` mantém `revision` e `outcome`.
Para `completed`, exige também `actual_ended_at` em ISO com fuso explícito,
posterior ao início e não futuro. O desfecho continua permitido somente após o
fim agendado, pela profissional responsável ativa/aprovada. Faltas não aceitam
esse campo e não geram remuneração automática. A UI solicita o horário em Brasília.

Resposta adiciona `completion: {ended_at, recorded_at}` ou `null`. Autoria e revisão
são persistidas no backend, sem expor dados clínicos ou extrato administrativo.
Conclusão, evento e lançamento único são atômicos; repetição conflita sem duplicar.
Correção auditada é etapa futura: não há sobrescrita pelo endpoint.

Migração aditiva `patients/0014`, sem backfill. Publicação futura deve aplicar a
migração antes de servir o backend e atualizar o frontend junto: cliente antigo
sem término recebe 400 ao marcar realização. Um frontend novo com backend antigo
também não conclui; recarregar após a atualização. Não reverter apagando registros
financeiros já criados. Nenhuma migração remota foi executada. Contrato financeiro,
revisão de registros tardios e limites em [repasses](repasses.md).

## Pagamento: adaptador PayPal Sandbox

No novo incremento local Pix, novas cobranças exigem cliente individual vinculado
ao próprio paciente. Cadastro completo aproveita o CPF recebido na requisição;
contas antigas regularizam o vínculo em `/conta/dados`. Cobranças antigas mantêm o
cliente original, inclusive para conciliação, sem trocar identificadores históricos.
Requer `patients/0013_asaassandboxcustomer`; aplicação confirmada pelo log fornecido
pelo operador. Aceite funcional hospedado do cliente individual ainda pendente. Contrato e limites
em [cliente individual](asaas.md#cliente-individual-por-paciente--incremento-local).
PayPal abaixo permanece inalterado.

`apps.patients.paypal` implementa Orders v2 exclusivamente em
`https://api-m.sandbox.paypal.com`, sem opção de selecionar Live. Não há SDK novo,
Pix, cartão coletado pela plataforma, split ou repasse. Use conta Personal de sandbox
no checkout externo e somente cadastros fictícios na aplicação.

- `POST checkout/` cria/reutiliza um pedido por reserva (`PayPalSandboxOrder`).
  Preço/moeda e referência vêm do backend; recebedor é a Business de sandbox
  configurada. Envia apenas referência opaca e valor, sem nome de paciente,
  profissional, diagnóstico ou informações clínicas.
- Criação e captura usam chaves idempotentes distintas e persistentes. Rede fora
  dos locks do agendamento; cancelamento/expiração concorrente impede confirmação
  indevida e encaminha eventual recebimento à análise pelo núcleo existente.
- `POST verify-payment/`, exclusivo do paciente participante, consulta o pedido
  armazenado. Se aprovado e a reserva ainda for elegível/vigente, captura e consulta
  novamente. Só recebimento COMPLETED, com recebedor/referência/valor/moeda
  conferidos no PayPal, passa à porta interna. Voltar do checkout não confirma.
- Captura não é iniciada depois da expiração/cancelamento. Recebimentos já
  concluídos continuam verificáveis após o prazo; o núcleo decide confirmação
  tardia elegível versus análise, sem tomar horário de outra reserva.
- Endpoint de aprovação retornado ao navegador aceita apenas checkoutnow no host
  `www.sandbox.paypal.com`; cliente HTTP não segue redirects, tem timeout e
  limite de resposta e não imprime payloads/credenciais/erros brutos do PSP.
- Webhook `POST /api/v1/payments/paypal/sandbox/webhook/` não usa sessão: autentica
  com a API de verificação de assinatura PayPal e o webhook ID configurado. Preserva
  bytes do evento ao verificar; não visita cert_url nem links enviados pelo chamador.
  Para `CHECKOUT.ORDER.APPROVED` e `PAYMENT.CAPTURE.COMPLETED`, usa apenas o pedido
  já vinculado no banco e consulta a API; não usa valor ou status do corpo como prova.
  Repetições produzem o mesmo recibo, sem duplicar confirmação. Falhas retornam erro
  para permitir retry, não HTTP 200 alegando processamento.
- Conciliação operacional sem nova captura:
  `uv run python manage.py reconcile_paypal_sandbox --limit 100 --after-id 0`.
  Paginação por cursor técnico; imprime contagens, não dados do pagador. Pedidos
  pendentes/falhas causam saída não zero. Executar apenas com ambiente local e
  dados sintéticos revisados; nenhum scheduler foi ativado.

Configuração e roteiro do teste externo: `docs/deployment.md`, seção PayPal.
Homologação hospedada agora possui opt-in `NETNEURO_HOMOLOGATION=true`, mantendo
DEBUG desativado e prontuário bloqueado. Requer credenciais completas, webhook,
origem HTTPS confiável e contas fictícias. Todos os pacientes adultos com cadastro
completo e profissionais aprovadas podem testar sem lista de IDs. O roteiro hospedado prevalece sobre as
referências históricas a `BOOKINGS_ENABLED = DEBUG` e testes somente locais.
Migração aditiva `patients/0007`, gerada pelo Django. Não foi aplicada a bancos
persistentes existentes ou remotos pelo agente. Tests/QA não provam comunicação
com PayPal: OAuth, captura externa e entrega de webhook real aguardam teste do operador.
Reembolso, disputa, reversão, taxas, recebimentos reais e automação agendada ainda
não são implementados. Não liberar operação real apenas porque o sandbox funciona.

### Porta de confirmação financeira

`apps.patients.bookings.apply_verified_payment` é uma **porta interna**, agora chamada
pelo adaptador após consulta verificada ao PSP. Não há endpoint para aprovar por
dados do navegador, botão de pagamento aprovado ou ação equivalente de admin.

O adaptador autentica a notificação e consulta o PSP, conferindo recebedor,
referência, valor, moeda, ambiente e situação antes de chamá-la. Não passar corpo de
webhook/navegador diretamente à função. Estornos e conciliação programada pendentes.

A porta interna registra um recibo com unicidade por provedor/identificador e:

- Confirma uma única consulta, sem duplicar efeitos em repetição idêntica.
- Encaminha valor/moeda incompatível, pagamento duplicado ou posterior ao prazo para
  análise (`needs_review`/recibo `review`), sem aprovar outro horário.
- Distingue pagamento tardio de notificação tardia: recebimento dentro do prazo pode
  confirmar após a expiração **somente se** a consulta ainda for elegível, futura e
  não houver nova ocupação. Caso contrário, análise, nunca roubo da vaga seguinte.
- Não reativa reserva cancelada nem vínculo encerrado e não realiza reembolso.

`checkout/` responde 503 sem configuração/serviço disponível. O prazo local de 15
minutos não depende do prazo de aprovação PayPal: o backend recusa iniciar captura
após expirar. Pix continua fora do escopo deste adaptador.
Retorno do checkout, comprovante ou relógio do navegador não autorizam confirmação.

## Cancelamento, remarcação e desfecho

- Reserva não paga pode ser cancelada pelo participante, liberando o horário.
- Paciente com antecedência **maior ou igual a 24 horas** cancela e registra pedido de
  reembolso, não reembolso concluído. Cancelamento tardio registra análise e mantém
  a consulta/ocupação até decisão operacional; não aplica multa automaticamente.
- Cancelamento pela profissional registra pedido de reembolso mesmo com menos de
  24 horas. Reagendamento após cancelamento precisa de tratamento financeiro futuro;
  não existe conversão automática em crédito nem nova cobrança neste incremento.
- Remarcação: paciente, mesma profissional elegível, sem pendência de análise,
  horário antigo e novo com ao menos 24 horas de antecedência. Transação garante o
  novo antes de substituir o antigo; falha preserva horário original e pagamento.
  Evento `rescheduled_from` preserva a data anterior.
- Desfecho somente pela profissional participante, após o fim previsto e com versão
  atual: realizado, ausência do paciente ou da profissional. Não depende do relógio
  do frontend; não conclui automaticamente, não cria evolução clínica ou repasse.
  Ausências requerem análise; ausência profissional solicita reembolso.
- Alterações usam `revision`; uma tela antiga recebe 409 e deve recarregar.

O sinalizador de análise é persistido e aparece na fila de gestão somente leitura
descrita abaixo. **Decisões financeiras não estão implementadas.** Falhas técnicas,
exceções, reembolso/carteira de crédito e remuneração fora de atendimento concluído
não são resolvidos por suposição.

## Fila operacional da gestão — implementação local

Atualização de 26/12/2026: a fila também inclui criação Pix sem confirmação única
e falhas técnicas da última verificação (`uncertain`, `divergent`, `unavailable`).
São classificadas em `payment_review`, sem alterar sinalizadores financeiros ou
recibos. A listagem/detalhe mostram `asaas_pending_reason`,
`asaas_last_checked_at`, `asaas_last_check_result`, `asaas_last_check_source` e
`asaas_check_attempts`. Aguardar pagamento, sem outra pendência, não basta para
entrar. Uma falha técnica não implica estorno nem resolução administrativa.
Permissão, projeção restrita e acesso somente leitura preservados. Requer migração
`patients/0012`; [contrato e retomada](asaas.md#rastreabilidade-e-retomada-da-conciliação--26122026).

`/gestao/consultas` compartilha navegação e login/logout com revisão profissional e
monitor de e-mails. A API exige conta ativa, `is_staff` e permissão própria
`patients.view_consultation_queue` (superusuário ativo também passa). Permissões de
revisão profissional e monitor de e-mails não concedem acesso. Nenhuma conta existente
recebeu permissão automaticamente; migração `patients/0009_consultation_queue_permission`
gerada pelo Django, exercitada apenas em bancos de teste, sem aplicação persistente.

- `GET /api/v1/management/consultations/`: filtros opcionais `category`,
  `professional_id`, `consultation_id` e `page`. Página com 20 consultas, mais antigas
  primeiro. Categorias: `payment_review`, `refund_requested`, `absence`, `operational`.
- A seleção inclui `needs_review`, recebimento com resultado `review`, pagamento em
  `review`/`refund_requested` ou ausência registrada. Reserva expirada sem pendência
  não entra por simples expiração. Cada consulta conta uma vez; prioridade: pagamento
  em análise, reembolso solicitado, ausência e outras pendências. Os totais respeitam
  os IDs antes do filtro de categoria. Múltiplos recibos não duplicam consultas.
- `GET /api/v1/management/consultations/{id}/`: somente consulta ainda selecionada
  pela fila; demais IDs retornam 404. Histórico operacional e recebimentos têm páginas
  independentes de 20 registros, `events_page` e `receipts_page`, do mais recente para
  o mais antigo. Página além do fim usa a última página disponível.
- Projeção explícita: IDs técnicos, horários, situação, sinalizadores, valor/moeda e
  versão. Eventos mostram tipo, horários, versão e ID da conta autora ou sistema;
  recebimentos mostram ID interno, provedor, valor/moeda, data e resultado. Sem nomes,
  contatos, CPF, prontuário, autorização de contato, identificador externo de pagamento,
  referência de checkout ou parcela profissional. IDs técnicos continuam sendo dados
  administrativos restritos, não dados anonimizados.
- Respostas sem cache; parâmetros desconhecidos ou inválidos recebem 400. Não há
  POST/PATCH/DELETE, confirmação manual de pagamento, decisão de suporte, alteração
  de `needs_review`, reembolso, captura ou envio de mensagem. Pedidos de reembolso
  não significam devolução; ausência não decide cobrança ou repasse.
- A leitura permanece disponível com novos agendamentos desativados, sem liberar APIs
  assistenciais ou acesso clínico. Não existe ação para resolver/encerrar uma pendência
  nesta etapa; recibos em análise e sinalizadores continuam visíveis enquanto persistirem.

Verificação local: 246 testes PostgreSQL aprovados; SQLite encontrou 246, com 15
pulados; seis testes específicos cobrem autorização, projeção, seleção/categorias,
legados, paginação, validação, quantidade de consultas SQL e ausência de efeitos de
escrita. Ruff, consistência de migrações, lint, typecheck, build e 36 testes frontend
aprovados. QA com API fictícia em desktop (1440 px) e celular (390 px): login/logout,
filtros, paginação da fila e histórico, detalhe, vazio, erros 503/404 e acesso negado;
sem overflow horizontal, foco no conteúdo ao navegar e sem exceção de JavaScript.
Erros de recursos no console corresponderam às respostas negativas simuladas.
Sem consulta ao PSP, envio externo, migração persistente ou publicação.

## Interface e API

Áreas separadas: `/conta/consultas` e `/profissional/consultas`. Calendário de
disponibilidade profissional preservado em `/profissional/agenda`. Não se usa o
protótipo/localStorage para confirmar nenhuma consulta.

Base autenticada: `/api/v1/me/consultations/` (GET paginado; POST apenas paciente).
`{id}/` é leitura; ações POST são `cancel/`, `reschedule/`, `outcome/`, `checkout/`
e `room/`. IDs são filtrados pelo participante; staff não concede acesso global.
Não há PATCH, DELETE nem endpoint público de confirmação financeira.

`room/` rejeita consulta não confirmada. Para confirmada paga retorna 503, sem URL,
token ou sala compartilhada. A integração futura precisa de autorização atualizada,
janela de entrada definida, tokens curtos por usuário/consulta e ausência de gravação
por padrão. Não é suficiente incorporar uma sala pública.

`BOOKINGS_ENABLED = DEBUG` bloqueia as APIs deste incremento em homologação/produção.
Não remover o bloqueio até concluir integrações, revisão comercial/ética/contratual,
backup com restauração e controles operacionais. O bloqueio clínico é independente
e foi preservado. O modelo comercial continua o aprovado, não o SaaS da referência.

## Como verificar localmente

### Aceite integrado local — 15/12/2026

Resultado: **fluxos locais aprovados com transportes externos simulados**, não aceite
de produção nem comprovação de entrega Brevo ou de pagamento externo PayPal.

`apps.patients.test_integrated_journey` conecta cadastro adulto/profissional,
confirmação de e-mail, login por sessão com CSRF obrigatório, revisão profissional,
publicação no catálogo, configuração de agenda, reserva, checkout e captura/verificação,
avisos, remarcação, autorização e janela de contato, realização/ausência, cancelamento,
fila de gestão e recuperação de senha. Só o operador e suas permissões são provisionados
diretamente; cadastros, aprovação e operações passam pelas APIs existentes.
E-mail usa backend em memória; a fronteira HTTP do PayPal retorna respostas sintéticas.
Repetir verificação não duplica captura/recibo. Pagamento não cria vínculo clínico;
solicitar reembolso não o executa. O teste também verifica invalidação da sessão após
trocar a senha, código de uso único e manutenção do histórico ao entrar novamente.

```sh
# Em backend/, configuração isolada sem .env:
uv run python manage.py test apps.patients.test_integrated_journey --settings=config.test_settings
```

QA no navegador conectou frontend à **API Django real com PostgreSQL descartável**,
sem tocar no banco de desenvolvimento persistente. Profissional sintética preparada
pelas APIs; paciente cadastrado pela interface. Sessões de paciente, profissional e
operador em contextos separados. Verificados confirmação de e-mail, seleção no catálogo,
reserva com PSP indisponível, recuperação da reserva, pagamento verificado, confirmação
nas duas áreas, cancelamento, histórico/recibo na gestão, monitor dos avisos e recuperação
de senha seguida de novo login. Cadastro/e-mail/cancelamento e confirmação foram
interações da interface; criação do pedido sintético após falha foi feita pela API
local, sem seguir a URL externa de checkout. Não houve visita ao PayPal ou WhatsApp,
envio Brevo/SMTP, credenciais externas ou dados reais. O código no servidor temporário
do navegador foi fixado exclusivamente no harness, sem mudar o gerador da aplicação;
os testes automatizados usam o gerador original.

**Defeito reproduzido e corrigido:** depois de criar reserva e falhar no checkout,
o link “Ver minhas consultas” conservava o estado anterior (lista vazia ou sem a nova
reserva). “Recarregar consultas” mostrava o registro persistido. A chave do workspace
em `account-access.tsx` agora inclui conta e seleção do horário: sair do checkout ou
trocar a seleção recria o workspace e consulta novamente a API, sem alterar a reserva.

Regressão de interface a repetir: escolher horário livre → aceitar política → simular
503 no transporte PSP após a reserva → clicar no link “Ver minhas consultas”, sem
recarregar manualmente → exigir reserva temporária visível e compatível com a API.
Reexecutada no navegador após rebuild: PASS, com duas consultas na API (uma cancelada
e uma reserva nova) e nova reserva visível imediatamente. Esta regressão foi exercitada
pelo MCP de navegador; **não faz parte dos 36 testes Node nem possui execução E2E
versionada autônoma**. A suíte de integração adicionada contém três testes de API.

Desktop 1440 px e celular 390 px sem overflow horizontal nas telas verificadas;
console somente com 403 de sessão anônima e 503 de checkout esperados, sem exceção JS.
Ruff, migrações, lint, typecheck, build e diff check aprovados; suíte completa:
261 testes PostgreSQL aprovados, SQLite 261 encontrados/15 pulados e 36 testes frontend
aprovados. Servidores de QA encerrados e banco exclusivo descartado ao final.

Comunicação ajustada após o aceite: `public-directory.tsx`, perfil público
`app/psicologas/[id]/page.tsx` e FAQ/etapas em `app/page.tsx` agora distinguem reservas
em ambientes de teste habilitados, PayPal Sandbox sem dinheiro real e vídeo pendente.
Navegar não reserva; solicitar acompanhamento continua sem iniciar cobrança.
Regressão SSR adicionada: 37 testes frontend aprovados, lint/typecheck/build aprovados.
Navegador com API fictícia local verificou as três páginas em 1440 e 390 px sem overflow.
Permanecem pendentes o checkout/retorno/webhook externo atual, entrega e recuperação
hospedada via Brevo, chamada WhatsApp e decisões financeiras. Nenhuma publicação ou
migração persistente foi executada.

### Contato externo pelo WhatsApp

- A profissional informa/remove `whatsapp_phone` em Meu perfil → Editar perfil.
  Formato internacional com `+` e de 8 a 15 dígitos, sem espaços; a validação é
  sintática, não verifica posse do número nem existência de conta WhatsApp.
- Campo privado, ausente dos serializers públicos e das listagens/detalhes de consulta.
  Alterar somente o telefone mantém a aprovação; dados públicos continuam voltando
  para análise. Revisão otimista e bloqueio de perfil suspenso preservados.
- `POST /api/v1/me/consultations/{id}/contact/` com corpo vazio e CSRF: somente
  participantes elegíveis de consulta paga e confirmada, sem pendência, a partir de
  10 minutos antes do início até o fim previsto (exclusivo). Retorna apenas canal e
  telefone da outra parte com `no-store`; número ausente retorna 503.
- O paciente pode iniciar a conversa sem autorizar a divulgação prévia de seu telefone.
  Para a profissional iniciar, o paciente precisa autorizar naquela consulta em
  `POST /api/v1/me/consultations/{id}/contact-consent/` com `revision` e `decision`
  (`allow` ou `revoke`). A autorização fica no histórico da revisão, sem telefone.
  Remarcar invalida a autorização. A profissional deve recarregar a lista após o aceite.
- O botão de atendimento abre a conversa no WhatsApp. O link
  `https://wa.me/<digitos>` não leva texto, identidade ou dados clínicos; sem referrer.
  Não se envia mensagem automaticamente e a videochamada precisa ser iniciada
  manualmente no WhatsApp. Aviso informa saída da plataforma e exposição dos números.
- Não há API de WhatsApp, sala privada, token de vídeo, gravação, presença automática
  ou comprovação de atendimento. Uma vez compartilhado, o número pode ser guardado
  pelo destinatário: cancelamento impede novas consultas à API, não revoga o contato
  já conhecido nem impede contato fora da plataforma.
- `room/` continua sem provedor integrado; `BOOKINGS_ENABLED` e bloqueio clínico
  não foram alterados. Nenhuma chamada externa real foi testada. Pagamento em sandbox
  depende da configuração completa e do teste externo com a conta PayPal Sandbox.

Referência técnica: [WhatsApp — click to chat](https://faq.whatsapp.com/5913398998672934).
Migração aditiva `professionals/0005`, gerada pelo Django, mantém telefone vazio
nos perfis existentes; não preencher por inferência nem extrair telefones de `aux/`.

### Reservas e pagamento sintético

Migração nova: `patients/0006`. Foi gerada pelo Django e exercitada nos bancos
efêmeros de teste/QA; **não aplicada ao banco persistente do usuário ou remoto**.
Depois de confirmar sua configuração exclusiva de desenvolvimento e proteger os
dados existentes, aplique as migrações conforme o procedimento do README.

Com a API e frontend locais iniciados:

1. Usar apenas paciente e profissional fictícios, com perfil aprovado/CRP conferido
   administrativamente, preferências e disponibilidade futura.
2. Escolher horário, cadastrar paciente adulto fictício ou entrar com conta existente.
3. Em homologação, autorizar os IDs de teste. Completar campos faltantes no resumo.
4. Aceitar regras e clicar em Pagar. Conferir que a reserva não aparece para a profissional.
5. Com PayPal Sandbox configurado conforme `deployment.md`, aprovar com Personal de teste.
   O retorno dispara verificação no servidor; se necessário usar Verificar pagamento.
   Sem configuração, haverá erro explícito, nunca aprovação simulada.
6. Conferir confirmação nas duas áreas e consultar WhatsApp. Abrir conversa não é
   comprovação de presença; não há vídeo interno ou QR Code Pix.
7. Confirmação, remarcação, faltas e falhas de PSP também são exercitadas por respostas
   e recibos sintéticos nos testes. Isso não substitui teste externo com PayPal.

Comandos (a partir de `backend/`):

```sh
uv run python manage.py test apps.patients.test_bookings --settings=config.test_settings
uv run ruff check .
uv run python manage.py test --settings=config.test_settings
uv run python manage.py makemigrations --check --dry-run --settings=config.test_settings
```

Também executar a suíte com PostgreSQL exclusivamente local, como exigido no
`AGENTS.md`, além de lint/typecheck/build e `node --test frontend/tests/*.test.mjs`.

## Evidência inicial das reservas (antes do adaptador PayPal)

- RED inicial: seis regressões novas falharam com 404, pois as rotas não existiam.
  Após implementação, o mesmo alvo passou; casos adicionais cobrem recibos,
  reexecução, expiração, cancelamento, remarcação, desfechos e disputa concorrente.
- Verificações finais e contagens estão em `retomada.md`.
- QA local com PostgreSQL efêmero e contas sintéticas: escolha → login → reserva;
  recibo sintético criado internamente → remarcação → cancelamento/pedido de reembolso.
  Não equivale a teste ponta a ponta com Pix nem com vídeo.
- Desktop 1440×900 e celular 390×844: sem overflow global; feedback recebe foco,
  reserva persiste após recarga, área profissional mostra o mesmo compromisso e
  conta de paciente não abre o espaço profissional. A revisão obsoleta após reservar
  foi corrigida e conferida no navegador. Serviços e banco efêmeros foram encerrados.
- Jobs de PSP, fila de gestão, notificações e recuperação de falhas não foram
  implementados. Não houve teste de assinatura real ou sandbox de PSP.
- Revisão independente e medição de cobertura percentual não executadas. A suíte
  funcional não certifica segurança, conformidade ou prontidão para atendimento real.
