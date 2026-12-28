# NetNeuro — mapa funcional para design

Referência verificada nos arquivos locais em **27/12/2026**, não prova de publicação.
Revalide antes de usar: o repositório contém incrementos e documentação histórica.
Este mapa é um briefing de leitura; as políticas canônicas continuam nos contratos
indicados e a autorização continua no Django.

## 1. Produto e públicos

Plataforma de psicologia online: encontrar uma psicóloga, escolher horário, contratar
consulta, acompanhar atendimento e organizar o trabalho profissional. Há uma base
funcional em desenvolvimento/homologação, não uma operação Live liberada.

| Público | Objetivo de interface | Limite de acesso |
| --- | --- | --- |
| Visitante | Buscar profissionais publicadas, conhecer abordagem/especialidade e consultar horários | Sem dados privados de pacientes, contato privado ou prontuário |
| Paciente adulto | Cadastrar-se, confirmar e-mail, reservar, pagar em teste e acompanhar consultas/vínculos | Somente dados e operações próprios |
| Responsável | Cadastrar seus dados e menores sob sua responsabilidade | Representação pendente não ativa atendimento nem prontuário do menor |
| Psicóloga | Manter perfil, configurar disponibilidade, acompanhar consultas e vínculos autorizados | Publicação depende de revisão; sem acesso global a pacientes |
| Gestão | Revisão cadastral, monitor e filas operacionais; financeiro por permissão específica | Ser staff não concede acesso clínico ou financeiro irrestrito |

São jornadas distintas, não um seletor para trocar de papel autenticado. Conta do
público errado recebe orientação para sua área. `/demonstracao` é protótipo isolado
com dados locais fictícios: nunca tratá-lo como fonte das regras da aplicação real.

## 2. Mapa de telas e responsabilidades

As rotas abaixo existem na árvore local; sua existência não prova deploy nem aceite.

| Rota | Conteúdo e ações a preservar |
| --- | --- |
| `/` | Catálogo e busca na abertura, filtros/paginação; temas, etapas e FAQ abaixo |
| `/psicologas` | Profissionais aprovadas da API, busca/filtros e calendários independentes; falha distinta de vazio |
| `/psicologas/{id}` | Nome público, CRP informado, abordagem, especialidade, apresentação, agenda e escolha; solicitar acompanhamento separado |
| `/conta` | Cadastro/login paciente ou responsável, recuperação de senha e acesso às seções próprias |
| `/conta/dados` | Dados da própria conta, confirmação de e-mail, edição protegida por senha/revisão; regularização de CPF quando exigida |
| `/conta/consultas` | Seleção, reserva temporária, situação do pagamento, checkout/retomada/verificação, remarcação, cancelamento, contato e histórico |
| `/conta/acompanhamentos` | Solicitar vínculo adulto, consultar histórico e solicitar encerramento/retirar solicitação conforme estado |
| `/conta/menores` | Cadastro separado de responsável/menor, representação pendente e limitações explícitas; sem login do menor |
| `/profissional` | Visão geral e atalhos de trabalho, sem marketing do site público |
| `/profissional/agenda` | Grade semanal/diária, faixas recorrentes, exceções por data, bloqueios, duração/intervalo e prévia dos horários públicos |
| `/profissional/perfil` | Visualizar/editar perfil próprio e contato privado; dados da conta separados dos dados públicos |
| `/profissional/cadastro` | Pendente/aprovada/suspensa, informações de revisão e publicação |
| `/profissional/consultas` | Consultas dos próprios pacientes, histórico, contato e desfecho; realização exige término declarado |
| `/profissional/pacientes` | Solicitações e vínculos adultos, aceite/encerramento e entrada contextual no prontuário autorizado |
| `/profissional/pacientes/{vinculo_id}/prontuario` | Anamnese/evolução, rascunhos, finalização interna, original preservado e adendos; somente desenvolvimento autorizado |
| `/gestao` | Fila de revisão profissional, detalhe e decisão administrativa com revisão/justificativa |
| `/gestao/emails` | Monitor somente leitura, filtros, paginação, atualização e estados técnicos seguros |
| `/gestao/consultas` | Fila somente leitura: recebimentos em análise, pedidos de reembolso, ausências e pendências; detalhe mínimo paginado |
| `/profissional/financeiro` e `/gestao/financeiro` | Arquivos locais de extrato/fechamento em desenvolvimento; verificar Git, migração, permissões, contratos e testes antes de assumir entrega |

Localize os componentes em `frontend/src/components/`: `account-access`,
`professional-workspace`, `public-directory`, `public-availability`,
`professional-availability-editor`, `consultations-workspace`, `booking-checkout`,
`care-workspace`, `clinical-workspace`, `review-workspace`, `consultation-queue` e
`remuneration-panel`. Consulte também `frontend/src/lib/` para os contratos exibidos.

## 3. Jornadas que o layout precisa explicar

### Encontrar e contratar consulta adulta

Catálogo → perfil/agenda → escolha → acesso/cadastro adulto completo → revisão da
escolha/política → reserva temporária → pagamento sandbox → verificação backend →
consulta confirmada → contato/atendimento de teste → desfecho e histórico.

Escolher horário ou abrir link não reserva. Reserva não comprova pagamento; retorno
do checkout não confirma sozinho. Disponibilidade pública mostra horários calculados
pelo backend, nunca um cálculo paralelo no frontend.

Na agenda profissional, **faixa configurada** não equivale a **horário público livre**:
a faixa precisa comportar consulta e intervalo. A prévia consulta a API pública; não
pinte todo bloco como vaga garantida. Datas especiais substituem a rotina daquele dia;
data bloqueada é diferente de falha ao consultar. Horários em Brasília.

### Vínculo e registro clínico

Paciente solicita acompanhamento → profissional aceita → vínculo autorizado →
prontuário próprio de desenvolvimento. Consulta paga não cria vínculo clínico
automaticamente. Menor cadastrado não está autorizado a atendimento.

Rascunho → finalização interna → original somente leitura → adendo justificado.
Finalização interna não é assinatura digital nem documento psicológico emitido.
Preserve autoria, datas e aviso de alterações não salvas. Vínculo encerrado mantém
consulta do histórico próprio conforme autorização, não edição irrestrita.

### Revisão e operação

Cadastro profissional pendente → conferência administrativa → decisão → publicação
quando elegível. Alterações efetivas de textos públicos podem devolver à análise;
mudança de contato privado tem tratamento próprio. Siga a resposta da API.
CRP conferido administrativamente não é verificação automática no conselho.

Monitor e fila operacional não resolvem casos por clique: pedido de reembolso
continua pendente enquanto não houver processo efetivo. Gestor vê somente a projeção
administrativa necessária, sem nomes/contatos/conteúdo clínico omitidos pelo contrato
da fila. Não complete campos ausentes buscando dados em outras APIs.

## 4. Estados que não podem ser misturados

| Eixo | Distinções para o layout |
| --- | --- |
| Consulta | Reserva temporária, expirada, confirmada, cancelada, realizada, ausência do paciente ou da profissional |
| Pagamento | Aguardando, recebido em teste, em análise/conciliação, reembolso solicitado; estorno confirmado é estado separado quando informado pelo provedor |
| E-mail | Pedido/enfileiramento, processamento, aceite do provedor, rejeição, esgotamento, descarte ou interrupção; aceite não comprova entrega |
| Perfil | Pendente, aprovado ou suspenso; publicar não certifica CRP regular permanentemente |
| Vínculo | Solicitado, ativo, encerrado ou retirado; vínculo não é consulta nem saldo |
| Financeiro | Lançamento provisório/em revisão, período, fechamento de conferência, nota aprovada e transferência confirmada são etapas diferentes |

Rótulos exatos e ações permitidas vêm da API/componentes atuais. Evite um único badge
verde que sugira pagamento, atendimento e remuneração concluídos simultaneamente.

## 5. Integrações e financeiro: o que representar

- **Brevo/SMTP:** confirmação, recuperação de senha e avisos têm implementação;
  envio depende da configuração e processamento da fila. Sucesso na tela não atesta
  recebimento. Monitor não comprova entrega ou abertura.
- **PayPal Sandbox:** checkout externo, retorno e verificação/webhook de teste.
  **Asaas Sandbox:** Pix de teste, cliente individual, verificação e conciliação;
  opção depende da configuração/capacidade retornada pelo backend. Preserve provedores
  existentes. Não anuncie Live, cartão Asaas ou split/repasse integrado por inferência.
- **WhatsApp:** link externo manual em consulta paga/confirmada; janela atual de
  10 minutos antes até o fim previsto. Profissional só acessa telefone do paciente
  com autorização daquela consulta. Não é WhatsApp API nem comprovação de presença.
- **Videochamada interna, emissão/assinatura de documentos, IA clínica, notas fiscais
  e transferências automáticas:** pendentes; não criar botões operacionais fictícios.
- **Comercial:** R$ 100 por consulta; R$ 40 por atendimento concluído para a profissional;
  R$ 60 para plataforma antes de taxas/impostos. Não apresentar como lucro líquido.
- **Calendário:** corte dia 20 às 17h em Brasília; término depois do corte entra no
  ciclo seguinte. Nota antes das 00h do dia 21 e repasse previsto dia 5 seguinte,
  condicionado à aprovação. Primeiro ciclo: 01–20/01/2027 → previsto 05/02.
  Detalhes e exceções em `docs/repasses.md`; não inventar regra para nota atrasada,
  dia não útil, desconto ou remuneração por falta.
- **Remuneração:** conclusão auditável e lançamento único possuem incremento local.
  Há arquivos não commitados de fechamento/extrato na inspeção de 27/12/2026, sem
  validação nesta tarefa. Reconfira estado antes de projetar ações como disponíveis.
  Fechamento é conferência, não dinheiro liberado; tela futura de nota/repasse exige
  contrato e API próprios. Nenhum total pode ser inventado para preencher dashboard.

## 6. Fontes para aprofundar só o escopo solicitado

Todos os caminhos a seguir são relativos à raiz do repositório.

| Tema | Fonte |
| --- | --- |
| Regras gerais e estado | `AGENTS.md`, `README.md`, `docs/retomada.md` e Git atual |
| Identidade e áreas | `frontend/src/app/globals.css`, `docs/interface.md`, `docs/workspaces.md` (histórico; confrontar com rotas atuais) |
| Conta e e-mail | `docs/authentication.md`, `docs/patient-registration.md` |
| Agenda | `docs/availability.md`, `docs/professional-calendar.md` |
| Reserva, pagamento e contato | `docs/consultations.md`, `docs/asaas.md` |
| Vínculo e menores | `docs/care-relationships.md`, `docs/minors-care.md` |
| Prontuário e documentos | `docs/clinical-record.md` |
| Financeiro | `docs/repasses.md`, `backend/apps/patients/remuneration_views.py` e `frontend/src/components/remuneration-panel.tsx`, se presentes |
| Visão futura | `docs/architecture.md`, `plans/netneuro-completo.md` — planejamento, não inventário de funções prontas |

Se a IA não tiver acesso às fontes, use este mapa como briefing datado, liste o que
precisa de confirmação e peça somente contratos/estados sanitizados necessários.
Não peça dados reais para tornar um layout convincente.
