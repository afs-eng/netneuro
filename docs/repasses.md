# Fechamento, nota fiscal e repasse profissional

## Estado e escopo

Regra comercial confirmada pelo usuário em 27/12/2026. **Fechamento mensal manual e
extrato implementados localmente**, além do calendário, conclusão e lançamentos.
Recebimento/aprovação de notas e transferências continuam **não implementados**.
Não executar pagamentos reais, emitir notas ou ativar produção com base apenas neste
roteiro. Sandbox não comprova movimentação real.

**Implementado localmente:** cálculo do calendário, conclusão declarada auditável e
lançamento único com valor histórico, integrado ao desfecho da consulta. A referência
de período não é um fechamento; o lançamento provisório/de revisão não é saldo
liberado. O fechamento exige também `patients/0015`. Logs fornecidos pelo usuário
confirmam build e aplicação de `0014`/`0015` no Render; o agente não fez acesso ou
migração remota. Isso não comprova frontend atualizado, permissões atribuídas ou
aceite funcional hospedado. R2 e upload/revisão de notas estão pausados por pedido
posterior do usuário; nenhuma dependência/conta de arquivos foi configurada.

## Filtros e resumo de leitura — incremento de 28/12/2026

Implementado localmente sobre a API existente, sem migrações, novas dependências,
documentos, transferências ou alteração do fechamento. Django continua calculando
os valores e impondo o escopo por usuário; frontend apenas apresenta a resposta.

- Listas aceitam `cycle=AAAA-MM`, desde 2027: **mês do corte** do dia 20 às 17h em
  Brasília, não intervalo do mês civil. O filtro não altera a atribuição de ciclo.
- `status=open|closed|review` ou vazio. `review` significa **períodos com pelo menos
  um lançamento atualmente em revisão**, inclusive períodos já encerrados. Não é
  estado de pagamento nem filtro apenas dos itens bloqueados: o resumo considera
  todos os lançamentos dos períodos encontrados.
- Só a gestão aceita `search` (nome público ou CRP, até 150 caracteres) e
  `professional` (ID exato). Filtros são combinados por interseção. A profissional
  continua restrita ao próprio titular, mesmo com perfil pendente/suspenso; parâmetros
  de busca global/seleção de outro titular são rejeitados no endpoint próprio.
- Parâmetros desconhecidos, repetidos ou inválidos retornam 400, sem fallback para
  listagem irrestrita. `page` deve ser inteiro positivo. IDs de detalhe mantêm sua
  autorização própria: os filtros de lista não mudam quais detalhes podem ser lidos
  nem influenciam a confirmação do fechamento.
- `summary` contém `period_count`, `open_count`, `closed_count`,
  `review_period_count`, `current_totals`, `historical_totals`,
  `outside_closure_count`, `outside_closure_cents`, `closed_without_snapshot_count`
  e `payment_state: "not_released"`. Contagem de revisão pode sobrepor abertos e
  encerrados; não somar como uma terceira categoria exclusiva.
- Totais atuais em centavos cobrem **todas as páginas do filtro**, com os mesmos
  impedimentos do detalhe: revisão inicial, estado da consulta/pagamento, recibos em
  revisão e alertas Asaas. `Exists` evita multiplicar valores por recibos repetidos.
  Valores iguais de atendimentos diferentes também não são deduplicados.
- Totais históricos somam apenas snapshots dos períodos filtrados; lançamentos
  tardios aparecem no total atual e no contador fora do fechamento, sem reescrever
  snapshots. Encerramentos sem snapshot são contabilizados à parte, sem inventar
  valores históricos. Lançamentos sem ciclo ficam fora do resumo; a faixa própria
  desses lançamentos continua visível com aviso de que não acompanha os filtros.
- Leituras podem mudar com novas operações; o resumo não promete reserva de valores
  ou snapshot transacional único de todas as consultas agregadas. Fechar continua
  exigindo conferência/revalidação transacional própria.
- Tela tem aplicar/limpar filtros, estado vazio e distinção entre filtros digitados
  e aplicados. Alterar filtro reinicia a primeira página; abrir detalhe e voltar
  preserva filtros e página da lista. Requisições obsoletas são canceladas e resultados
  de outro filtro/página não aparecem como atuais. Sem localStorage ou URL pública.
- Publicar backend antes do frontend. Backend antigo não conhece os novos filtros;
  frontend não inventa totais quando `summary` não existe. Sem habilitar produção,
  permissões novas ou movimentar dinheiro por este incremento.

### Critérios e verificação dos filtros

| ID | Dado / Quando / Então | Evidência |
| --- | --- | --- |
| FIL-01 | Gestão busca por nome/CRP/ID e ciclo, então recebe só a interseção | API com duas profissionais e dois ciclos |
| FIL-02 | Período fechado recebe alerta, então aparece em revisão sem mudar snapshot | API e navegador: histórico R$ 840/R$ 40, atual R$ 800/R$ 80 |
| FIL-03 | Resultado tem várias páginas/recibos, então o resumo é global e não duplica centavos | API com 26 períodos e dois recibos; navegador 27 períodos, páginas 25+2 |
| FIL-04 | Usuário tenta ampliar titular ou enviar filtro inválido/repetido, então recebe 400/403/404 conforme operação | API própria/gestão e autorização existente |
| FIL-05 | Usuário aplica/limpa filtro, abre detalhe/volta, então preserva seleção coerente e informa vazio | Helpers frontend e Playwright desktop/celular/teclado |

RED observado: 7 testes API falharam com filtros ignorados/sem resumo e teste de
frontend falhou por helper ausente. GREEN: **407 testes PostgreSQL aprovados**;
SQLite **384 aprovados/23 pulados**. **53 testes frontend aprovados**, incluindo
codificação/escopo dos filtros e paginação. Ruff, migrações sem divergência, lint,
typecheck e build aprovados. Testes usam configuração isolada que não carrega `.env`;
PostgreSQL 17 descartável em loopback. Nenhum provedor ou banco remoto consultado.
Na reconferência final, executar build e testes SSR simultaneamente causou 20
falhas por disputa dos artefatos; após terminar o build, os 53 testes passaram.
Execute build antes dos testes SSR, nunca em paralelo sobre a mesma saída.

Playwright local com backend real/dados sintéticos: gestão busca “Equipe” + janeiro,
recebe 27 períodos e resumo R$ 1.040 sem impedimento/R$ 40 em revisão, igual nas duas
páginas. Abrir detalhe/voltar preserva página 2 e filtros. Revisão atual reduz para
um período e reinicia página; busca vazia, limpeza e aplicação por Enter verificadas.
Encerrado com alerta posterior distingue histórico/atual. Profissional vê só seu
resumo/ciclo/situação, sem campo de busca global. Desktop 1440 e celular 390 sem
overflow, capturas inspecionadas; único erro de console observado foi 403 esperado
de sessão anônima. QA fixa relógio somente em script externo de dados fictícios;
nada disso habilita execução real. Sem cobertura percentual, testes automatizados
de componente ou revisão independente; não afirmar auditoria de acessibilidade.

## Fechamento manual e extrato — contrato implementado

Decisões confirmadas nesta etapa: **gestão com permissão específica** inicia o
fechamento; pendências são **separadas no ciclo original**, não bloqueiam os itens
sem impedimentos e não geram descontos, crédito em outro ciclo ou liberação.

- Gestão: `/gestao/financeiro`. Consulta exige conta ativa, `is_staff` e
  `patients.view_remuneration_finance`; fechar exige também
  `patients.close_remuneration_period`. Permissões criadas pela migração, **não
  atribuídas automaticamente** a funcionários ou profissionais. Conceder apenas à
  equipe financeira autorizada pelo procedimento administrativo já existente.
- Profissional: `/profissional/financeiro`. Conta ativa com papel profissional vê
  somente o próprio extrato, inclusive pendências, histórico e lançamentos anteriores
  a 2027 sem ciclo. Perfil pendente/suspenso não apaga acesso ao próprio histórico
  financeiro; conta inativa não acessa. Não há ação de fechamento nessa área.
- Não inclui nomes/CPF/contatos de pacientes, texto clínico ou identificadores PSP.
  Os itens mostram referência da consulta, término declarado, momento do registro,
  valor e motivos financeiros. A autoria da gestão aparece apenas à gestão.
- Listas de períodos/itens têm páginas de 25; totais e confirmação contemplam todos
  os itens do período, não apenas a página visível. Consultas usam `no-store`, sem
  armazenamento em localStorage. Nenhum mês vazio é criado automaticamente.
- O corte final é inclusivo: fechamento permitido **estritamente após** as 17h do
  dia 20 de Brasília, nunca antes/exatamente no corte, mesmo pelo POST direto.
- Antes de confirmar, a gestão confere os totais e marca uma confirmação explícita.
  O POST compara a versão integral da prévia com os dados atuais sob lock; se algum
  valor/composição/classificação/revisão mudou, retorna 409 e exige nova conferência.
  A string `confirmation` não é credencial nem valor confiado ao cliente: os dados
  e totais são recalculados no backend. Limite de 250 mil caracteres nesse campo;
  excedê-lo bloqueia a operação, nunca trunca a composição.
- Revalidação local: estado concluído/pago, `needs_review`, recibos em análise,
  alerta Asaas de revisão/estorno e motivo já marcado no lançamento. Não consulta o
  provedor nem afirma liquidação real. Remover um alerta não regulariza automaticamente
  um lançamento já em revisão.
- `RemunerationClosure` guarda autor, horário, quantidades e totais em centavos;
  `RemunerationClosingItem` guarda cada lançamento, valor histórico e motivo separado.
  Relações únicas impedem dois fechamentos por período/dois itens por lançamento;
  FK protegida e constraints de motivos/valores complementam o serviço transacional.
  Sem endpoint de edição, exclusão, reabertura, regularização ou Django Admin desses
  modelos. Não é proteção contra alterações SQL de um administrador de banco.
- Repetir o POST de período já fechado devolve o demonstrativo, sem novo registro.
  Período antigo marcado fechado mas sem snapshot não é recriado por inferência:
  operação retorna 409 e a tela explica a necessidade de revisão.
- Locks: profissional → período → consultas ordenadas; conclusão e pagamentos já
  bloqueiam a mesma profissional antes de alterar consultas. Fechamento não adquire
  locks posteriores de paciente/vínculo. Falha em qualquer gravação desfaz o conjunto.
- Registro após fechamento continua no período original com `late_recording`, fora
  da composição congelada. Alertas posteriores aparecem na **conferência atual**,
  sem reescrever o histórico. O extrato distingue esses dois retratos e informa que
  não há valor liberado. Qualquer futura liberação precisa de nova revalidação.
- Prazo da nota e previsão de pagamento são informativos, em Brasília; não há emissão,
  upload/aprovação, beneficiário, transferência, baixa manual ou ajuste de dia não útil.

### API autenticada

| Método e caminho (`/api/v1/`) | Contrato |
| --- | --- |
| GET `management/remuneration/?page=1` | Períodos com lançamentos, profissional, calendário e snapshot se encerrado |
| GET `management/remuneration/{id}/?page=1` | Itens paginados, totais atuais globais, histórico, autoria, `can_close`, `confirmation` enquanto aberto |
| POST `management/remuneration/{id}/` | Somente `{ "confirmation": "prévia retornada pelo GET" }`; fechamento auditável ou retry idempotente; 403 sem permissão/CSRF, 409 antes do corte ou prévia divergente |
| GET `me/professional/remuneration/?page=1` | Períodos próprios e resumo de lançamentos sem ciclo |
| GET `me/professional/remuneration/{id}/?page=1` | Próprio extrato; outro titular recebe 404; sem autoria da gestão/ação de fechar |
| GET `me/professional/remuneration/unallocated/?page=1` | Lançamentos próprios sem ciclo, apenas revisão e leitura |

O detalhe contém `period`, `closure`, `current_totals`, `outside_closure_count`,
`results`, paginação e `payment_state: "not_released"`. Cada item distingue
`current_reason`, `closing_state` (`included`, `blocked`, `outside`), `closing_reason`
e `closing_amount_cents`. `included` significa incluído na conferência, **não pago**.
Datas retornam ISO com fuso; o frontend exibe Brasília e mantém datas civis do repasse.

### Aceite e evidência local

| ID | Critério | Evidência |
| --- | --- | --- |
| FEC-01 | Fechar após corte, com permissão financeira e confirmação explícita | API, permissão separada, CSRF, antes/exatamente no corte e navegador |
| FEC-02 | Valor histórico, quantidades e itens preservados; exemplo 21 × 40 = 840 | API, constraints e comparação do snapshot |
| FEC-03 | Alertas surgidos após lançamento ficam separados antes de fechar | Recibo em revisão, alerta Asaas e consulta em revisão; prévia divergente retorna 409 |
| FEC-04 | Retry, concorrência e rollback não duplicam nem perdem itens | Dois fechamentos simultâneos; conclusão concorrente resulta em nova prévia ou lançamento tardio no ciclo original; rollback completo |
| EXT-01 | Só titular/financeiro autorizado lê; dados mínimos e sem cache | Anônimo, paciente, outra profissional, funcionário sem permissão, conta inativa, perfil suspenso próprio, 404 entre titulares |
| EXT-02 | Histórico fechado não muda com alerta posterior ou registro tardio | API e navegador com totais históricos distintos dos atuais; pendências fora do snapshot |
| EXT-03 | Paginação não limita totais; sem ciclo não é valor liberado | API com 26 itens; navegador com 27 itens, duas páginas e lançamento sem ciclo |

Testes em `test_remuneration_closing.py` iniciaram RED (endpoints/modelos ausentes).
QA usa PostgreSQL 17 descartável em loopback, configuração baseada em
`config.test_settings`, PSPs e envio de e-mail desativados, sem `.env` ou credenciais
reais. Migração gerada pelo Django, sem backfill. Sem troca de stack/provedor.
Os números finais de verificação são registrados na retomada após a execução.

Playwright local: gestão fechou **21 itens/R$ 840**, separando **1/R$ 40**, com
checkbox e confirmação por teclado. Profissional viu o mesmo demonstrativo sem
botão de fechar nem autoria da gestão. Cinco registros tardios e um alerta posterior
mantiveram histórico R$ 840/R$ 40; conferência atual mostrou R$ 800/R$ 280 e cinco
itens fora do fechamento. Paginação 25+2, lançamento sem ciclo e negação de acesso à
gestão exercitados. Desktop 1440 e celular 390 sem overflow; capturas inspecionadas.
Relógio do backend de QA fixado em 20/01/2027 às 18h exclusivamente para dados
sintéticos; não há esse bypass no projeto. Console: apenas 403 esperados antes do
login e da tentativa de profissional na gestão. Sem cobertura percentual ou revisão
independente; testes frontend de helpers não substituem testes de componente.

Publicação futura requer backup/restauração confirmados, revisão da migração
`patients/0015`, backend com migração antes do frontend e concessão administrativa
das permissões apropriadas. Não aplicar rollback destrutivo das tabelas com histórico;
se necessário, restringir a funcionalidade preservando os dados. Nenhum push/deploy
ou acesso ao banco/provedor remoto foi executado nesta etapa.

## Calendário confirmado

- Recebimento pela plataforma: consulta de R$ 100; remuneração profissional de
  R$ 40 por atendimento concluído. Parcela da plataforma: R$ 60 antes de taxas e
  impostos, não lucro líquido garantido. Preservar valores históricos da consulta.
- Ciclo regular: **após as 17h do dia 20 anterior até as 17h do dia 20 do
  fechamento**, com o limite final incluído e o inicial excluído.
- Corte dos atendimentos: **às 17h do dia 20 do mês do fechamento**.
- Atendimento concluído exatamente às 17h entra no fechamento desse dia; concluído
  após as 17h entra no fechamento do mês seguinte, inclusive ainda no dia 20.
  Essa definição refina o calendário inicialmente descrito como 21–20, sem lacunas
  e sem bloquear a agenda após o corte.
- Fuso do calendário financeiro: **horário de Brasília (`America/Sao_Paulo`)**, tanto
  para o corte quanto para o prazo da nota e a data prevista de pagamento.
- Prazo de envio da nota: **antes das 00h que iniciam o dia 21**. Recebimento
  exatamente às 00h do dia 21 já está fora do prazo.
- Repasse previsto: **dia 5 do mês seguinte ao fechamento**, mediante nota aprovada.
- Primeiro ciclo acordado para o início de 2027: **01 a 20/01/2027**. Isso não
  autoriza alterar ou excluir registros de 2026, nem aplicar backfill por inferência.
- Não substituir esse calendário por split imediato ou baixa manual como solução
  permanente. Repasse automático por Pix é objetivo futuro, não integração pronta.

| Período de atendimento | Prazo de envio da nota | Repasse previsto, com nota aprovada |
| --- | --- | --- |
| 01/01/2027 até 20/01/2027 às 17h (primeiro ciclo) | Antes de 21/01 às 00h | 05/02/2027 |
| Após 20/01/2027 às 17h até 20/02/2027 às 17h | Antes de 21/02 às 00h | 05/03/2027 |
| Após 20/02/2027 às 17h até 20/03/2027 às 17h | Antes de 21/03 às 00h | 05/04/2027 |
| Após 20/12/2027 às 17h até 20/01/2028 às 17h | Antes de 21/01 às 00h | 05/02/2028 |

O período é **financeiro/operacional**, não o mês-calendário completo. A competência
fiscal, data legal de emissão e descrição da nota precisam de orientação contábil;
este calendário não as determina nem atesta validade fiscal.

## Procedimento operacional a implementar e homologar

1. **Conferir os atendimentos.** A profissional revisa os desfechos do ciclo; o
   financeiro confere apenas metadados operacionais necessários. Pagamento recebido
   não equivale a atendimento concluído. Faltas e cancelamentos não geram remuneração
   automática. Disputas, estornos e conclusão registrada com atraso exigem tratamento
   definido antes de incluir valores; não inventar descontos ou créditos.
   Saída: lista identificável de atendimentos conferidos e pendências separadas,
   sem copiar prontuários ou evoluções para o financeiro.
2. **Preparar e fechar o demonstrativo por profissional.** Informar início/fim,
   quantidade, valores históricos por atendimento, total em centavos e data prevista
   do repasse. Exemplo sintético: 21 atendimentos elegíveis × R$ 40 = R$ 840.
   Cada atendimento deve ser apropriado uma única vez. Totais e composição devem ter
   versão e trilha; correções não apagam lançamentos liquidados.
   Saída: demonstrativo conferido, sem duplicidade e com divergências resolvidas
   ou explicitamente bloqueadas. Fechamento automático aguarda as decisões abaixo.
3. **Receber a nota antes da meia-noite que encerra o dia 20.** A profissional usa o demonstrativo fechado para
   emitir/enviar a nota conforme orientação contábil; não emitir sobre agenda futura
   ou estimativa de atendimentos. O canal de documentos deve ser privado e autorizado;
   não enviar documentos reais ao chat, Git ou localStorage. Reenvio precisa preservar
   versões, data de recebimento e vínculo ao fechamento.
   Saída: nota recebida para análise, ainda sem aprovação nem transferência implícita.
4. **Revisar a nota.** Responsável financeiro autorizado confere emissor, destinatário,
   período de referência, valor e requisitos fiscais com apoio contábil. Registrar
   responsável, momento, decisão e motivo; divergência volta para correção, não para
   pagamento. Permissões financeiras não concedem acesso clínico indiscriminado.
   Saída: aprovação explícita ou pendência com justificativa auditável.
5. **Preparar o repasse previsto para dia 5.** Exigir nota aprovada, fechamento
   conferido, beneficiário/titularidade validados, ausência de repasse duplicado e
   saldo/condições do provedor confirmados. Não utilizar pacientes/clientes de cobrança
   como beneficiários profissionais. Se faltar pré-condição, manter pendente e avisar
   o responsável; não marcar como pago nem inventar uma nova data.
   Saída: elegibilidade documentada para uma solicitação autorizada, ainda não paga.
6. **Solicitar e conciliar a transferência.** Etapa futura, dependente de integração
   e autorização de operação real. Persistir intenção idempotente antes do envio;
   guardar resultado técnico e confirmar situação no provedor. Timeout é resultado
   incerto: consultar/conciliar antes de reenviar. Aprovação fiscal, clique de envio
   ou resposta inicial não comprovam liquidação.
   Saída: repasse confirmado e reconciliado, ou pendência/falha rastreável sem duplicar
   transferência. Baixas manuais não simulam confirmação do provedor.
7. **Disponibilizar o resultado.** A profissional acessa somente o próprio
   demonstrativo, situação fiscal e resultado do repasse. Ajustes posteriores precisam
   de lançamentos vinculados e política aprovada, nunca reescrita silenciosa.
   Saída: valor e situação conciliados com evidência, sem dados clínicos desnecessários.

## Decisões que ainda bloqueiam automação

- **Decisão posterior confirmada:** a profissional declara o término efetivo ao
  registrar realização; autoria e momento do registro são separados. Atendimento
  registrado após encerramento do período preserva o ciclo original e fica em revisão
  financeira, sem reabrir fechamento ou crédito automático em outro ciclo. A forma
  de regularização ainda exige regra antes de liberar o valor.
- **Nota atrasada/rejeitada:** repasse fica pendente; prazo para correção, prazo da
  aprovação e nova data do pagamento ainda não definidos. Não assumir próximo dia 5.
- **Dia 5 não útil ou indisponibilidade:** não antecipar/postergar automaticamente
  sem decisão. Definir também tratamento de saldo insuficiente e falha do provedor.
- **Exceções financeiras:** estornos após repasse, disputas, ajustes e retenções
  exigem política aprovada; nenhum desconto arbitrário sobre os R$ 40 acordados.

## Critérios de aceite do futuro módulo

### Histórico do primeiro incremento integrado: conclusão e lançamento de remuneração

Escopo aprovado: declaração inicial pela própria profissional, autoria/histórico,
lançamento único pelo valor histórico e referência do período. Ainda sem fechar
períodos, corrigir conclusões, emitir/aprovar notas, extrato, transferência ou Live.
Todos os lançamentos são provisórios ou de revisão; nenhum significa saldo liberado.

| Critério | Dado / Quando / Então | Verificação |
| --- | --- | --- |
| REM-01 | Dada consulta paga e confirmada da própria profissional ativa/aprovada, quando registrar realizada com término válido, então gravar conclusão, autoria e momento do registro distintos | API, persistência e autorização |
| REM-02 | Dado término ausente, sem fuso, futuro ou não posterior ao início, quando enviar realização, então rejeitar sem alterar consulta ou financeiro | Entradas inválidas e rollback |
| REM-03 | Dada conclusão válida, quando alocar remuneração, então usar valor/moeda históricos e ciclo calculado pelo término, não pelo clique; repetir não duplica lançamento | Testes e concorrência PostgreSQL |
| REM-04 | Dado período já encerrado, quando registrar atendimento desse período, então preservar período e valor, com revisão financeira; não alterar encerramento | Teste com período encerrado sintético; sem endpoint de encerramento nesta etapa |
| REM-05 | Dado término anterior a 2027 ou alerta financeiro, quando concluir, então preservar a declaração e lançar em revisão, sem atribuição indevida a 2027 ou liberação automática | Dados sintéticos e validação de estados |
| REM-06 | Dada interface da profissional, quando declarar realização, então exigir data/hora em Brasília, mostrar os dados registrados e manter faltas sem remuneração automática | Testes de conversão, desktop/celular e API |

A referência de período contém limites/prazos e campo de encerramento reservado
para a próxima etapa. Não cria nem encerra demonstrativo nesta entrega. Escritores
futuros de fechamento devem usar a mesma ordem de locks de `bookings.py`, inclusive
o lock da profissional, e revalidar pendências financeiras antes de incluir valores.
Declarações novas são somente de inclusão; correção exige fluxo auditado próprio,
sem edição silenciosa, e permanece pendente. Registros históricos não recebem backfill.

### Incremento delimitado: cálculo puro do calendário

Sem endpoint, banco, alteração de consulta, upload, agendador ou transferência.
Recebe instante de conclusão explicitamente informado, com fuso; não usa
automaticamente `Consultation.ends_at` nem o momento do clique de conclusão.

| Critério | Dado / Quando / Então | Verificação prevista |
| --- | --- | --- |
| CAL-01 | Dado término até 17h do dia 20, quando calcular, então fechamento nesse dia; após o corte, fechamento no próximo dia 20 | Antes/exatamente/depois do corte, inclusive microssegundos |
| CAL-02 | Dado o mesmo instante em fusos diferentes, quando calcular, então retornar o mesmo ciclo de Brasília | UTC e outro fuso; rejeitar datetime sem fuso |
| CAL-03 | Dado fechamento dia 20, quando calcular prazos, então nota antes de 00h do dia 21 e repasse previsto dia 5 seguinte | Limite exclusivo da nota, dezembro/janeiro e fevereiro bissexto |
| CAL-04 | Dado primeiro ciclo de 2027, quando calcular, então início em 01/01; datas anteriores não são atribuídas automaticamente | Primeiro ciclo truncado e rejeição de datas anteriores |

Data prevista de repasse não é ordem de transferência nem ajuste de dia não útil.
Comparação temporal de recebimento da nota não equivale a aprovação fiscal ou
validação do documento. A integração posterior usa término declarado e revisão de
registro após encerramento, conforme REM-01–06; regularização continua pendente.

### Requisitos restantes do módulo completo

- Testes sintéticos de 20/21, primeiro ciclo, virada de mês/ano e fevereiro; nenhum
  atendimento aparece em dois ciclos nem fica sem ciclo após o corte.
- Testar fronteiras das 17h do dia 20 e prazo estritamente anterior às 00h do dia 21,
  em Brasília; virada da meia-noite não é inclusiva. Cobrir consulta iniciada antes
  das 17h e terminada depois, atribuída ao fechamento seguinte.
- Cálculo exato em centavos, histórico preservado e exemplo de R$ 840 aprovado.
- Nota pendente/rejeitada bloqueia repasse; aprovação não equivale a pagamento.
- Autorização por profissional/documento, auditoria e armazenamento privado testados.
- Idempotência, concorrência, resposta incerta, recuperação e conciliação verificadas
  em ambiente seguro; falha não gera duas transferências.
- Sem migração de dados reais, publicação ou operação financeira por inferência.

### Evidência local da conclusão e remuneração — 27/12/2026

- RED observado na API (campo/modelos ausentes) e conversão frontend (módulo ausente).
- `uv run python manage.py test --settings=config.test_settings`: 383 testes,
  362 aprovados e 21 pulados. Inclui 15 novos casos de remuneração (concorrência
  pulada somente no SQLite): autorização, CSRF, horário, histórico, duplicidade,
  rollback, constraints, período encerrado, estorno e datas anteriores a 2027.
- Mesma suíte com configuração temporária baseada em `config.test_settings`,
  PostgreSQL 17 descartável e somente loopback: **383 aprovados**, inclusive
  conclusão simultânea com um único lançamento. Sem leitura de `.env`, credenciais
  reais, banco remoto ou API de provedor. Migração 0014 aplicada apenas ao banco
  descartável; serviço encerrado após QA.
- Ruff e `makemigrations --check --dry-run --settings=config.test_settings`
  aprovados. `npm run lint`, `npm run typecheck`, `npm run build` e
  `git diff --check` aprovados. `node --test frontend/tests/*.test.mjs`:
  **45 aprovados**, incluindo três casos novos de conversão/validação de data.
- Playwright com backend real local e dados sintéticos: desktop 1440 e celular
  390 sem overflow; campo obrigatório bloqueia envio vazio e recebe foco; declaração
  enviada com sucesso, consulta atualizada e término/registro distintos exibidos
  em Brasília. Data sintética de 2026 exercitou revisão sem atribuição a 2027.
  Console do build registrou 403 da sessão anônima e da origem de QA inicialmente
  não cadastrada; após configuração confiável somente local, login/submissão 200,
  sem novos erros. Dev server teve HMR bloqueado pela origem; QA final usou build.
- Sem cobertura percentual medida, auditoria completa de acessibilidade ou revisão
  independente. Sem commit/push/deploy; PayPal preservado, sem novos provedores.

Autoavaliação da entrega delimitada (não certificação do módulo completo):

| Eixo | Nota | Evidência / melhoria restante |
| --- | --- | --- |
| Precisão | 4/5 | 383 testes PostgreSQL; falta revisão independente. |
| Completude | 4/5 | REM-01–06 exercitados; cobertura percentual não medida. |
| Clareza | 4/5 | Contrato e limites documentados; extrato legível ainda é próxima etapa. |
| Acionabilidade | 4/5 | Migração gerada e ordem de publicação descrita; aceite hospedado pendente. |
| Concisão | 4/5 | Estado atual resumido na retomada; histórico documental extenso. |

Média: 4,0/5. Prioridades: revisão independente e cobertura, depois fechamento/extrato
com revalidação de alertas. A avaliação do operador sobre o uso diário segue pendente.

### Evidência local do cálculo — 27/12/2026

CAL-01 a CAL-04 cobertos em `backend/apps/patients/test_payout_calendar.py`.
Implementação usa apenas biblioteca padrão, objetos imutáveis e fuso explícito
`America/Sao_Paulo`, independente do fuso do servidor. Datas sem fuso e anteriores
ao primeiro ciclo são rejeitadas; não há backfill, alteração em banco ou consulta
ao provedor. Horário recebido em UTC ou outro fuso é convertido para Brasília.

- RED: módulo inicialmente ausente; após adicionar somente a assinatura com
  `NotImplementedError`, os 13 testes executaram e falharam pela ausência do cálculo
  (20 erros contando subcasos). Não houve commit de checkpoint, conforme limite de
  autorização da tarefa.
- GREEN: `uv run python manage.py test apps.patients.test_payout_calendar --settings=config.test_settings`:
  13 testes aprovados, sem banco necessário para esses testes puros.
- Suíte: `uv run python manage.py test --settings=config.test_settings`: 368 testes,
  348 aprovados e 20 pulados em SQLite isolado.
- `uv run ruff check .`: aprovado.
- `uv run python manage.py makemigrations --check --dry-run --settings=config.test_settings`:
  nenhuma mudança detectada.
- `git diff --check`: aprovado.

Requisitos restantes do módulo completo continuam **não implementados/não
verificados por estes testes**. Nenhuma alteração de SQL, constraints, concorrência
ou transações; PostgreSQL não executado neste incremento. Nenhuma interface
alterada, portanto navegador não aplicável. Cobertura percentual não medida.
Autorrevisão, não revisão independente; sem acesso remoto, commit/push/deploy.
