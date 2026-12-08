# Reservas e consultas adultas — desenvolvimento

Incremento de 08/12/2026. **Não é um fluxo completo até a videochamada.** Reserva e
gestão da consulta foram implementadas; PSP, webhook, cobrança, reembolso efetivo e
provedor de vídeo não foram integrados. Não usar dinheiro nem informações reais.

## Contrato implementado

- O paciente adulto escolhe horário no catálogo e entra em `/conta/consultas`.
- Requer autocadastro adulto e vínculo ativo aceito pela profissional. Pedido de
  encerramento bloqueia novas reservas/remarcações. Menores continuam bloqueados.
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

## Pagamento: porta interna, não integração

`apps.patients.bookings.apply_verified_payment` é uma **porta interna** para o futuro
adaptador, exercitada somente por testes sintéticos neste incremento. Não há endpoint
de confirmação, botão de pagamento aprovado nem ação de admin que invoque essa porta.

O adaptador futuro deve autenticar a notificação, consultar o PSP, conferir recebedor,
referência da cobrança, valor, moeda, ambiente e situação aprovada antes de chamá-la.
Não passar corpo de webhook/navegador diretamente à função. Ainda falta implementar
assinatura, criação da cobrança, consulta, estornos, retries e conciliação programada.

A porta interna registra um recibo com unicidade por provedor/identificador e:

- Confirma uma única consulta, sem duplicar efeitos em repetição idêntica.
- Encaminha valor/moeda incompatível, pagamento duplicado ou posterior ao prazo para
  análise (`needs_review`/recibo `review`), sem aprovar outro horário.
- Distingue pagamento tardio de notificação tardia: recebimento dentro do prazo pode
  confirmar após a expiração **somente se** a consulta ainda for elegível, futura e
  não houver nova ocupação. Caso contrário, análise, nunca roubo da vaga seguinte.
- Não reativa reserva cancelada nem vínculo encerrado e não realiza reembolso.

`checkout/` responde 503 para reserva vigente: nenhuma cobrança gerada. A validade do
Pix versus os 15 minutos permanece pendente de validação com o produto contratado.
Retorno do checkout, comprovante ou relógio do navegador não autorizam confirmação.

## Cancelamento, remarcação e desfecho

- Reserva não paga pode ser cancelada pelo participante, liberando o horário.
- Paciente com antecedência **maior ou igual a 24 horas** cancela e registra pedido de
  reembolso, não reembolso concluído. Cancelamento tardio registra análise e mantém
  a consulta/ocupação até decisão operacional; não aplica multa automaticamente.
- Cancelamento pela profissional registra pedido de reembolso mesmo com menos de
  24 horas. Reagendamento após cancelamento precisa de tratamento financeiro futuro;
  não existe conversão automática em crédito nem nova cobrança neste incremento.
- Remarcação: paciente, mesma profissional, vínculo ativo, sem pendência de análise,
  horário antigo e novo com ao menos 24 horas de antecedência. Transação garante o
  novo antes de substituir o antigo; falha preserva horário original e pagamento.
  Evento `rescheduled_from` preserva a data anterior.
- Desfecho somente pela profissional participante, após o fim previsto e com versão
  atual: realizado, ausência do paciente ou da profissional. Não depende do relógio
  do frontend; não conclui automaticamente, não cria evolução clínica ou repasse.
  Ausências requerem análise; ausência profissional solicita reembolso.
- Alterações usam `revision`; uma tela antiga recebe 409 e deve recarregar.

O sinalizador de análise é persistido, mas **a fila de gestão e as decisões financeiras
não estão implementadas**. Falhas técnicas, exceções, reembolso/carteira de crédito e
remuneração fora de atendimento concluído não são resolvidos por suposição.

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

Migração nova: `patients/0006`. Foi gerada pelo Django e exercitada nos bancos
efêmeros de teste/QA; **não aplicada ao banco persistente do usuário ou remoto**.
Depois de confirmar sua configuração exclusiva de desenvolvimento e proteger os
dados existentes, aplique as migrações conforme o procedimento do README.

Com a API e frontend locais iniciados:

1. Usar apenas paciente e profissional fictícios, com perfil aprovado/CRP conferido
   administrativamente, preferências e disponibilidade futura.
2. Paciente completa autocadastro em Meus acompanhamentos e solicita o vínculo.
3. Profissional aceita em Meus pacientes. Retornar ao catálogo e escolher horário.
4. Login do paciente, revisão, aceite das regras e reserva em Minhas consultas.
5. Verificar não confirmação, expiração, indisponibilidade no catálogo, cancelamento
   e mesma reserva na área da profissional. Não haverá QR Code ou vídeo funcional.
6. Confirmação, remarcação de consulta paga e faltas são exercitadas automaticamente
   por recibos sintéticos nos testes abaixo, não por uma cobrança externa.

Comandos (a partir de `backend/`):

```sh
uv run python manage.py test apps.patients.test_bookings --settings=config.test_settings
uv run ruff check .
uv run python manage.py test --settings=config.test_settings
uv run python manage.py makemigrations --check --dry-run --settings=config.test_settings
```

Também executar a suíte com PostgreSQL exclusivamente local, como exigido no
`AGENTS.md`, além de lint/typecheck/build e `node --test frontend/tests/*.test.mjs`.

## Evidência e limites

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
