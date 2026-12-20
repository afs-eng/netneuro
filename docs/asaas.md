# Asaas — integração incremental

## Decisão e limites

O usuário escolheu o Asaas nesta conversa para o recebimento pela plataforma e
repasse mensal às profissionais por Pix, condicionado à nota fiscal aprovada.
Isso não autoriza contratação, criação de conta, movimentação real, deploy ou
substituição imediata do PayPal Sandbox existente.

**Estado: base de transporte local e somente leitura implementada.** Não há checkout
Asaas, cadastro de chaves Pix, extrato profissional, aprovação fiscal, webhook,
agendador de repasses ou transferência Asaas integrada ao produto. Não há rota
pública, tarefa automática ou comando que invoque este cliente.

## Primeiro incremento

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
- Calendário proposto aceito junto das demais regras iniciais: atendimentos de janeiro
  → nota até 20 de fevereiro → pagamento em 5 de março. Registrar e validar o
  contrato detalhado antes do módulo de fechamento, inclusive corte/fuso e exceções.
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
5. Cobrança Asaas e confirmação server-side, webhook autenticado, eventos duplicados
   e fora de ordem, conciliação e compatibilidade com reservas e PayPal existentes.
6. Sandbox externo com conta fictícia autorizada e aceite integrado. Uso real,
   contratação e publicação dependem de aprovação específica e prontidão operacional.

Documentos clínicos/assinatura, vídeo e autorização de menores continuam no escopo
solicitado, mas não são implementados ou liberados pela escolha do provedor financeiro.

## Testes e evidências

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
