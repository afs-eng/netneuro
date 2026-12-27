# Fechamento, nota fiscal e repasse profissional

## Estado e escopo

Regra comercial confirmada pelo usuário em 27/12/2026. Este documento registra o
calendário e o procedimento para construir e homologar o financeiro. **Não há
fechamento, recebimento/aprovação de notas ou transferência automática implementados
por esta entrega.** Não executar pagamentos reais, emitir notas ou ativar produção
com base apenas neste roteiro. Sandbox não comprova movimentação real.

**Implementado localmente:** cálculo do calendário, conclusão declarada auditável e
lançamento único com valor histórico, integrado ao desfecho da consulta. A referência
de período não é um fechamento; o lançamento provisório/de revisão não é saldo
liberado. Requer migração `patients/0014`; sem aplicação ao banco hospedado.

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

### Primeiro incremento integrado: conclusão e lançamento de remuneração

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
