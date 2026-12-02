---
name: NetNeuro Pagamentos e Repasses
description: Use ao modelar recebimentos Pix/cartão, webhooks, valores financeiros, notas fiscais, fechamento mensal, conciliação, reembolsos e repasses da NetNeuro.
---

# Pagamentos e repasses

## Regras confirmadas e pendências

- Paciente paga R$ 100 por consulta; profissional recebe R$ 40 por atendimento concluído.
- Os R$ 60 restantes são a parcela da plataforma antes de taxas e impostos, não lucro líquido garantido.
- A plataforma recebe; o repasse à profissional é mensal no dia 5, condicionado à nota fiscal aprovada. Envio solicitado até o dia 20.
- A competência, a relação entre mês atendido/nota/pagamento, taxas, faltas, cancelamentos, estornos e atrasos de documentação ainda precisam de decisão. Não invente essas regras.
- Não implemente split imediato como se fosse equivalente ao repasse mensal. Confirme suporte contratual e operacional do provedor antes de escolhê-lo.

## Implementação

1. Carregue também `netneuro-django-api` e `netneuro-security`; leia os modelos e fluxos existentes.
2. Antes de integrar, apresente contrato, taxas relevantes, suporte a Pix/cartão, recebimento pela plataforma e repasse posterior. Não selecione um provedor ou crie conta sem autorização.
3. Use Decimal no backend e/ou centavos inteiros com moeda explícita. Nunca use float como fonte de cálculo monetário. Grave o preço e a remuneração acordados no atendimento para preservar o histórico.
4. Separe estados: reserva, pagamento, realização, documento fiscal, elegibilidade para repasse e repasse efetivo.
5. O navegador e a página de sucesso não confirmam pagamento. Verifique webhooks assinados e concilie com a API do provedor.
6. Armazene identificadores e imponha idempotência por evento/operação. Tolere retries e eventos fora de ordem com transições válidas e transações.
7. Não armazene PAN/CVV nem dados completos do cartão; utilize tokenização/checkout do provedor.
8. Valores pendentes, aprovados e pagos devem ter trilha auditável. Não permita alteração silenciosa de registros financeiros liquidados.
9. Nota aprovada não implica transferência executada; registre solicitação, resposta do provedor, falhas e conciliação. Não gere nota fiscal fictícia como documento válido.
10. Tarefas Celery de pagamento precisam de idempotência e controle de concorrência. Uma repetição não pode pagar duas vezes.

## Testes

Teste dinheiro com precisão, 21 consultas × R$ 40 = R$ 840, exclusão de não concluídas, histórico de valores, webhook inválido/duplicado/fora de ordem, processamento concorrente e falha de transferência. Use sandbox do provedor quando escolhido, nunca dinheiro ou documentos reais em testes.

Os cálculos atuais do frontend são demonstrativos e não constituem extrato, escrituração ou comprovante de recebimento.
