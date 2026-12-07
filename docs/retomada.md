# Ponto de retomada — NetNeuro

Atualizado em 07/12/2026, após o incremento de cadastro de responsável e menor aprovado pelo usuário na retomada. Este é um resumo de continuidade, não autorização para implementar tudo, consultar pessoas reais, migrar dados ou publicar. Reconfira o Git e os arquivos antes de agir.

## Objetivo ativo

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
