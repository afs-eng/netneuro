# NetNeuro — projeto integral do sistema

Status: proposta de arquitetura funcional para validação do responsável pelo produto. Não representa autorização para produção; a tabela diferencia entregas e propostas. Referência de execução: [`../plans/netneuro-completo.md`](../plans/netneuro-completo.md). O detalhamento proposto do prontuário longitudinal e documentos está em [`clinical-record.md`](clinical-record.md); o vínculo adulto está implementado em [`care-relationships.md`](care-relationships.md), mas custódia e registros clínicos continuam pendentes.

## 1. Objetivo e fronteiras

Planejar a plataforma inteira antes de continuar implementando telas isoladas: descoberta da profissional, agendamento, pagamento, atendimento, acompanhamento clínico, documentos e repasse. Construir por etapas verificáveis não significa lançar um produto incompleto: a liberação operacional exige os fluxos essenciais completos e os critérios de segurança atendidos.

Públicos: paciente, profissional, operação administrativa e financeiro. Aprovação profissional não equivale a autorização clínica irrestrita. Administração e financeiro precisam de permissões separadas, não de um único acesso universal.

Direção de interface reforçada pelo usuário: site público de divulgação/busca e contratação separado do portal profissional de trabalho assistencial. A separação de navegação entregue e as capacidades ainda pendentes estão em [`workspaces.md`](workspaces.md); ela não cria acesso indiscriminado a pacientes nem implementa o ciclo clínico.

Mantém-se a arquitetura acordada: monólito modular no backend atual, interface no frontend atual e infraestrutura assíncrona existente. Não se propõe troca de stack, novos provedores ou microserviços. Django permanece autoridade das regras, dos dados e da autorização. Next.js apresenta e encaminha requisições; não decide se um atendimento pode ser visto, pago ou concluído.

## 2. Evidência atual versus destino

| Capacidade | Situação observada | Destino proposto |
| --- | --- | --- |
| Conta e sessão | Implementada; login por usuário | Recuperação de acesso, confirmação de contato e políticas de sessão revisadas |
| Cadastro profissional | Perfil, aprovação administrativa e conferência manual do CRP | Onboarding completo, pendências e acompanhamento administrativo |
| Descoberta | Catálogo e perfis publicados | Jornada até reserva real |
| Agenda | Disponibilidade semanal/data e cálculo de horários | Disponibilidade mais consultas, bloqueios de reservas e conflitos transacionais |
| Pacientes vinculados | Autocadastro adulto, solicitação, aceite e encerramento implementados | Custódia, registros clínicos e ativação de menores |
| Responsável e menor | Cadastro separado e vínculo pendente implementados; sem login do menor | Verificação, autorização escrita e avaliação profissional antes do atendimento |
| Atendimento | Não implementado | Consulta confirmada, sala privada, realização e desfecho |
| Registros clínicos | Núcleo adulto em desenvolvimento: rascunhos, finalização interna, adendos e histórico próprio | Menores autorizados, documentos, entrega e preparação para uso real |
| Documentos | Não implementados | Rascunho, revisão profissional, emissão e entrega controlada |
| Relatórios | Não implementados | Clínicos e operacionais separados; escopo clínico depende de confirmação |
| Pagamentos e repasses | Não integrados | Cobrança, conciliação, fechamento, nota aprovada e repasse posterior |
| Comunicação | Não integrada | Confirmações e lembretes mínimos, sem conteúdo clínico |

Base da leitura: README, documentos de autenticação/disponibilidade, modelos de contas/profissionais e rotas registradas em `backend/config/urls.py`. Protótipo demonstrativo não prova implementação. Não foi realizada auditoria integral do código nesta etapa.

## 3. Áreas do produto

### Paciente

Encontrar profissional → consultar horários → reservar/pagar → acompanhar consulta → entrar no atendimento → consultar documentos disponibilizados e histórico operacional. Cancelamento/remarcação seguem política ainda a decidir. Não se presume acesso direto a toda anotação clínica interna.

### Responsável e paciente menor de idade

Regra de produto confirmada pelo usuário: haverá atendimento online a menores de 18 anos, com cadastro do responsável e cadastro separado do menor, vinculados entre si. Isso amplia o escopo; não significa atendimento exclusivamente a menores. O [cadastro inicial com vínculo pendente](patient-registration.md) está implementado; o atendimento a menores ainda não.

O menor é o paciente: consultas, prontuário e evoluções pertencem ao seu cadastro assistencial. O responsável tem identidade própria e vínculo de responsabilidade separado do vínculo profissional–paciente. Cadastro assistencial não implica necessariamente conta de login para o menor.

Fluxo recomendado acolhido pelo usuário: conta do responsável → cadastro separado do menor → verificação do vínculo → autorização escrita → avaliação da psicóloga → atendimento. O contrato para implementação está em [`minors-care.md`](minors-care.md). Ações operacionais serão autorizadas por vínculo; login do adolescente, comprovação da responsabilidade e mecanismos de autorização continuam sujeitos a detalhamento. Pagar não concede acesso clínico; o representante legal legitimado tem direito de acesso ao prontuário, distinto dos materiais exclusivos da psicóloga, mediante procedimento de identificação e entrega rastreável, sem negativa genérica desse direito.

Também precisam de política explícita: mais de um responsável, vários menores por responsável, alteração/revogação do vínculo, situações de guarda e transição ao completar 18 anos. Não presumir transferência de registros clínicos ou manutenção do acesso do responsável na maioridade. As regras de consentimento, sigilo e guarda exigem validação profissional/jurídica.

### Profissional

Visão geral; agenda de consultas e disponibilidade; meus pacientes; atendimento; prontuário/evoluções; documentos; relatórios; financeiro; perfil e configurações. Menus deverão surgir junto de capacidades reais, sem botões que simulem sucesso.

### Operação e financeiro

Operação: revisão de cadastro, suporte a consultas e integrações, tratamento de incidentes. Financeiro: cobranças, estornos autorizados, conciliação, notas e repasses. Nenhum desses papéis recebe prontuário por conveniência administrativa.

## 4. Módulos e propriedade dos dados — proposta

Os nomes abaixo são fronteiras lógicas propostas, não um inventário de apps implementados. `backend/apps/patients/` contém cadastro de pacientes/responsáveis e o primeiro vínculo profissional–paciente adulto; não contém prontuário.

| Módulo | Entidades principais | Responsabilidade exclusiva |
| --- | --- | --- |
| Identidade | Conta, contato verificado, concessão de permissão | Sessão, recuperação e permissões |
| Profissionais | Perfil, revisão cadastral, preferências | Elegibilidade e publicação |
| Pacientes e vínculos | Perfil assistencial, cadastro do responsável, vínculo responsável–menor, vínculo profissional–paciente | Identidade do paciente, responsabilidade e autorização assistencial |
| Agendamento | Disponibilidade, reserva temporária, consulta, histórico de remarcação | Ocupação de horário e transições da consulta |
| Atendimento | Registro de realização, acesso à sala, desfecho | Jornada da sessão e conclusão registrada |
| Clínica | Prontuário, evolução, adendo | Conteúdo clínico versionado e autoria |
| Documentos | Documento, versão, arquivo privado, entrega | Emissão e disponibilização autorizada |
| Financeiro | Cobrança, evento do provedor, lançamento, fechamento, nota, repasse | Estados financeiros, histórico e conciliação |
| Comunicação | Notificação, tentativa, preferência de contato | Envio operacional e rastreio de falhas |
| Auditoria | Evento de acesso e alteração | Rastreabilidade sem copiar conteúdo sensível |

Relações centrais: conta profissional → perfil profissional; conta paciente → perfil assistencial; profissional + paciente → vínculo; consulta → profissional + paciente + horário + valores históricos; evolução → vínculo + autor + consulta quando aplicável; documento → paciente + autor + versão; lançamento de remuneração → consulta concluída; fechamento → lançamentos elegíveis; repasse → fechamento e aprovação fiscal.

Para menores, separar conta de acesso e perfil assistencial: responsável → vínculo de responsabilidade → menor/paciente. Não exigir conta própria do menor por consequência do modelo atual. Registrar separadamente o paciente atendido, o autor do agendamento e o pagador, conforme a política aprovada.

Não duplicar a fonte de verdade: saldo não é calculado a partir da tela; disponibilidade não representa consulta; nota aprovada não representa dinheiro transferido; acesso à sala não comprova conclusão.

## 5. Ciclos e invariantes

### Reserva e consulta

Fluxo proposto: horário disponível → reserva temporária com prazo → confirmação após pagamento verificado → atendimento → conclusão ou outro desfecho autorizado. Reserva expirada libera ocupação. Pagamento recebido depois da expiração entra em conciliação; não confirma silenciosamente horário já ocupado.

- Duração e intervalo da consulta são preservados como dados históricos.
- Reserva/consulta ocupa a faixa inteira, incluindo intervalo. Duas requisições concorrentes não podem ocupar a mesma faixa.
- Uma remarcação deve adquirir o novo horário com segurança antes de liberar o anterior; falha não perde a consulta original.
- Alterar rotina não cancela consulta confirmada. A interface precisa sinalizar incompatibilidades.
- As transições autorizadas e os responsáveis por conclusão, falta e cancelamento precisam ser decididos antes do código correspondente.

### Atendimento e clínica

Proposta: preparação → sessão → desfecho operacional; evolução em rascunho → finalizada pela profissional → correção por adendo, sem reescrita silenciosa do original. São ciclos distintos: concluir atendimento não pode apagar ou finalizar automaticamente conteúdo clínico sem confirmação explícita.

- Selecionar profissional no catálogo não concede acesso clínico. Paciente solicita e profissional aceita para ativar o vínculo adulto.
- A profissional encerra o acompanhamento, inclusive a pedido do paciente. O histórico do cuidado que prestou permanece consultável sem edição de registros finalizados; correções exigem adendos. O incremento atual implementa apenas o histórico administrativo do vínculo, não essas funções clínicas.
- Toda leitura, exportação e alteração sensível deve verificar usuário, objeto e finalidade permitida.
- Documentos clínicos exigem revisão e responsabilidade profissional; não serão emitidos automaticamente a partir de pagamento ou gerados por IA nesta proposta.

### Financeiro

Regras confirmadas: consulta R$ 100; remuneração R$ 40 por atendimento concluído; parcela da plataforma R$ 60 antes de taxas/impostos. Recebimento pela plataforma e repasse mensal no dia 5, mediante nota fiscal aprovada, solicitada até dia 20. Não substituir por split imediato.

Ciclo financeiro confirmado em 27/12/2026: após as 17h do dia 20 anterior até as
17h do dia 20 do fechamento, em Brasília; conclusão após o corte entra no seguinte,
nota antes das 00h do dia 21 e repasse previsto no dia 5 seguinte. Primeiro ciclo de
01–20/01/2027. Contrato e procedimento em [`repasses.md`](repasses.md); módulo ainda
não implementado, com corte horário e exceções pendentes.

Proposta de separação: cobrança pendente/paga/estornada; realização da consulta; remuneração pendente/elegível; fechamento; nota fiscal em análise/aprovada; transferência solicitada/confirmada/falha. Os estados exatos e regras de transição serão fechados no contrato do módulo.

Preço e remuneração são históricos da consulta. Evento duplicado não cobra, confirma ou transfere duas vezes. Estorno posterior à liquidação exige lançamento compensatório auditável, não alteração silenciosa do histórico. Automatização depende das decisões de corte, atribuição ao ciclo e exceções fiscais em `repasses.md`.

## 6. Acesso e proteção — requisitos de implementação

| Ator | Acesso proposto |
| --- | --- |
| Público | Perfis publicados e horários livres, sem identificação de pacientes |
| Paciente | Seus dados, consultas, cobranças e documentos explicitamente disponibilizados |
| Responsável por menor | Ações operacionais conforme vínculo válido; direito de acesso ao prontuário mediante verificação da representação e entrega rastreável, sem exposição de materiais exclusivos da profissional |
| Profissional | Sua agenda e financeiro; conteúdo assistencial apenas sob vínculo e política válida |
| Operação | Dados mínimos para suporte e revisão cadastral; sem leitura clínica automática |
| Financeiro | Metadados necessários a cobrança/repasse e documentos fiscais; sem evolução clínica |
| Responsabilidade técnica | Função clínica distinta da administração; indicação/formalização e escopo de acesso ainda pendentes, sem liberação universal de prontuários |

Requisitos: negar acesso por ID de outro usuário; negar edição de campos administrativos; arquivos privados e downloads autorizados; auditoria de acessos; logs sem corpos clínicos/credenciais; backups protegidos e restauração testada; nenhuma informação clínica em localStorage. WhatsApp apenas operacional e mínimo. Sala privada com acesso vinculado à consulta, sem gravação por padrão.

Perfis de acesso atuais não bastam para todo esse escopo; a matriz fina deverá ser implementada e testada. Política de guarda, correções, solicitações de acesso, exclusão e documentos demanda validação jurídica/profissional. Este documento não afirma conformidade LGPD ou adequação às normas profissionais.

O operador confirmou que administra o sistema e pretende indicar uma psicóloga para a responsabilidade clínica; isso não confirma formalização perante o CRP, regularidade individual, guarda institucional nem agente de tratamento LGPD. O checklist executável por etapas e as fontes consultadas estão em [`clinical-record.md`](clinical-record.md). Manter menores no escopo, sem liberar cuidado antes das pré-condições de `minors-care.md`.

Decisão posterior: usuário aprovou a proposta de guarda institucional pela NetNeuro e preservação sem privilégios clínicos automáticos para administração. É contrato de produto para construir com dados sintéticos, não formalização jurídica/CRP. Primeiro editor de rascunhos adulto implementado e bloqueado no backend com DEBUG desativado, conforme `clinical-record.md`; saídas/transferências, representação e preparação operacional seguem pendentes.

## 7. Integrações e consistência

Pagamentos, vídeo, WhatsApp, e-mail e armazenamento privado têm contratos técnicos a definir antes de escolher provedores. Nenhum provedor foi escolhido aqui.

Operações de negócio persistem antes dos efeitos externos; notificações e integrações devem usar registro durável de trabalho pendente, retentativa e idempotência. Falha de envio não desfaz pagamento nem libera vaga confirmada. Mensagens não incluem diagnóstico, evolução ou documentos clínicos anexados por padrão. Sucesso de checkout no navegador não confirma recebimento.

Cada módulo deve expor contrato de entrada/saída, estados, erros, permissões e auditoria, com testes de integração. A interface não mantém uma máquina de estados comercial concorrente à do backend.

## 8. Decisões que bloqueiam partes do projeto

1. Relatórios desejados: clínicos, operacionais/financeiros ou ambos? Quais documentos clínicos a plataforma precisa emitir?
2. Confirmado atendimento online de menores com cadastros separados e fluxo definido em `minors-care.md`. Pendentes: método de verificação, mecanismo de autorização escrita, classificação/entrega de registros, procedimentos para múltiplos responsáveis e conflitos, acesso próprio do adolescente e validação jurídica/profissional, incluindo ECA Digital.
3. Quem agenda: paciente, profissional em nome do paciente, operação? Como o paciente aceita um agendamento criado por terceiro?
4. Vínculo adulto nasce da solicitação aceita e é encerrado pela profissional, inclusive a pedido do paciente. A API permite pares com profissionais diferentes sem compartilhar histórico; política clínica de simultaneidade, reativação e transferência ainda requer definição.
5. Prazo da reserva; cancelamento/remarcação; falta de paciente/profissional; reembolso; atrasos e disputas de conclusão.
6. Corte mensal às 17h do dia 20, conclusão após corte no fechamento seguinte, nota antes das 00h do dia 21 e repasse no dia 5 seguinte, em Brasília, confirmados em `repasses.md`. Conclusão declarada auditável e lançamento único implementados localmente; registro após período encerrado fica em revisão no ciclo original. Fechamento, regularização, competência fiscal, nota atrasada/rejeitada, dias não úteis e ajustes/estornos continuam pendentes.
7. Provedores e custos autorizados; política de contato, sala e contingência em indisponibilidade.
8. Campos clínicos mínimos, responsabilidade por finalização/emissão, assinatura, guarda e entrega de documentos.

Essas pendências não impedem mapear o sistema, mas impedem declarar sua especificação fechada ou implementar as respectivas políticas por suposição.

## 9. Critério de sistema pronto para operar

Uma jornada integrada com dados sintéticos deve comprovar cadastro/aprovação → escolha → reserva concorrente segura → pagamento conciliado → consulta na agenda de ambos → sala autorizada → conclusão → evolução/documento autorizado → fechamento fiscal e repasse conciliado. Testar também cancelamento, expiração, remarcação, estorno, falhas externas e recuperação.

Antes de dados reais: regras pendentes aprovadas; testes de autorização negativos; verificação de concorrência no banco local adotado; revisão de privacidade e responsabilidade profissional; restauração de backup; monitoramento e procedimentos de suporte; integrações verificadas em sandbox; testes de navegador desktop/celular. Deploy e uso real exigem autorização específica.

## 10. Skills aplicáveis

- **product-capability:** requisitos e critérios de aceite por capacidade.
- **domain-modeling:** vocabulário e fronteiras; ver [`../GLOSSARY.md`](../GLOSSARY.md).
- **blueprint:** dependências e etapas verificáveis do plano integral.
- **architecture-decision-records:** registrar escolhas aprovadas e seus motivos quando forem tomadas.
- **healthcare-emr-patterns:** autoria, continuidade e registros clínicos; adaptar a psicologia, sem importar prescrição/laboratório para o escopo.
- **netneuro-security / netneuro-payments:** controles locais e regras já acordadas.
- **contract-first / change-impact / test-collaboration:** contratos, impactos entre módulos e cobertura rastreável durante implementação.

Skills orientam o trabalho; não implementam nem validam automaticamente o sistema. Este desenho é uma proposta local, sem revisão independente por subagente.
