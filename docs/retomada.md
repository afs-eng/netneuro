# Ponto de retomada — NetNeuro

Atualizado em 07/12/2026, após o incremento de cadastro de responsável e menor aprovado pelo usuário na retomada. Este é um resumo de continuidade, não autorização para implementar tudo, consultar pessoas reais, migrar dados ou publicar. Reconfira o Git e os arquivos antes de agir.

## Objetivo ativo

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
