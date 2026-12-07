# Prontuário e documentos — contrato de construção

Status: vínculo adulto implementado conforme `care-relationships.md`. **Núcleo adulto implementado em desenvolvimento: rascunhos de anamnese/evolução, finalização interna, original preservado, adendos justificados e consulta histórica.** Menores autorizados, documentos, assinatura, entrega e preparação operacional continuam pendentes. As skills locais orientam implementação, não habilitam atendimento. Não representa validação normativa ou jurídica.

## Administração, responsabilidade técnica e guarda

Direção de produto confirmada na conversa: operador administra o sistema; pretende indicar uma psicóloga para a responsabilidade clínica. Indicação não é aceite formal, regularidade profissional conferida, registro da pessoa jurídica ou responsabilidade técnica constituída perante o CRP. Não criar conta real, atribuir permissões ou publicar dados profissionais a partir dessa indicação.

O escopo atual é Psicologia: referências profissionais CFP/CRP, além da legislação aplicável. Normas CFM/CRM não devem ser importadas como contrato de prontuário psicológico; eventual atendimento médico exigirá escopo e revisão próprios.

| Função | Limite para implementação |
| --- | --- |
| Administração/operação/financeiro | Dados mínimos de operação e documentos administrativos autorizados; sem acesso clínico automático, inclusive por `is_staff` ou `is_superuser` nas APIs assistenciais |
| Psicóloga assistente | Conteúdo do cuidado que prestou, dentro do vínculo e da política autorizada; sem acesso a registros de outras profissionais |
| Responsabilidade técnica | Função distinta de administradora; escopo, aceite, vigência, substituição e fundamento de eventual acesso clínico precisam ser formalizados. Não conceder acesso universal por um cargo |
| Paciente/representante legitimado | Solicitação, identificação e entrega dos registros pelo fluxo aprovado; não confundir ausência de editor com negativa do direito de acesso |
| Operação de infraestrutura | Acesso técnico ao banco/backups não é permissão clínica de negócio; exige controles de produção, menor privilégio e procedimento auditável próprios |

O código atual não possui cargo de RT. As APIs de vínculo e de rascunho descritas abaixo verificam o vínculo individual; não há acesso universal de RT/admin. Os controles não tornam um operador do banco incapaz de ler dados: segregação de infraestrutura, chaves, backups e acesso privilegiado é uma entrega separada.

Guarda institucional, atribuições da profissional, saída/substituição e transferência não ficam resolvidas pelo título de administrador nem pelo de RT. Definir por escrito com a responsável clínica e validar o enquadramento da clínica no CRP competente. Não presumir controlador/operador/encarregado da LGPD pelo nome de um perfil de acesso.

Decisão de produto posterior aprovada pelo usuário (“pode ser”): adotar guarda institucional pela NetNeuro, com responsabilidade clínica definida, preservação e nenhum acesso clínico automático para administração. Isso autoriza a construção incremental com dados sintéticos; não comprova formalização da RT, regularização da PJ, assinatura contratual ou aprovação pelo CRP. Saída/substituição, transferência, acesso excepcional e critérios documentais de representação continuam pendentes. O bloqueio de produção abaixo preserva essa distinção.

## Pré-condições bloqueantes

Ativação aprovada: paciente solicita, profissional aceita. A profissional registra o encerramento, inclusive quando solicitado pelo paciente. Após encerramento, poderá consultar o histórico do cuidado que prestou, sem editar registros finalizados nem acessar os de outras profissionais. Registros finalizados não podem ser apagados ou sobrescritos pela profissional; correções exigem adendos justificados, datados e com autoria. Essas regras estão implementadas nas APIs adultas de desenvolvimento descritas abaixo. Relatórios/documentos e correção excepcional após encerramento permanecem pendentes.

Permanecem bloqueantes para uso real: formalização da custódia e transferência; representação e autorização escrita para menores; classificação e entrega de registros. Cadastro, pagamento, publicação profissional ou papel administrativo não concedem acesso clínico por si sós. Reutilizar `Patient` e `Responsibility` existentes.

## Incremento de rascunhos implementado — 07/12/2026

- Página `/profissional/pacientes/{vinculo_id}/prontuario`, acessada em Meus pacientes. O identificador é do vínculo, não do cadastro global de paciente. Título/SSR não incluem nome nem texto clínico; conteúdo é obtido somente da API privada após sessão.
- `GET/POST /api/v1/me/professional/care-relationships/{id}/records/`: lista paginada sem corpo clínico + identificação contextual, ou criação de rascunho. `GET/PATCH .../records/{record_id}/`: leitura do próprio registro/atualização somente de rascunho. Sem PUT, DELETE, assinatura ou entrega. Finalização e adendos foram acrescentados no incremento abaixo.
- Anamnese/evolução possuem data clínica de referência, demanda, objetivos e texto livre. Campos textuais limitados a 20.000 caracteres cada; ao menos um preenchido; sem data futura. São rascunhos e permitem preenchimento incompleto; isso não cumpre sozinho o conteúdo mínimo de um prontuário finalizado.
- Autoria, vínculo, tipo e estado não são atribuíveis pelo cliente após criação. Versão inicial 1; atualização exige todos os campos editáveis e a versão conhecida, devolvendo 409 em conflito sem divulgar o outro texto. O texto de um rascunho pode ser revisado; não existe histórico integral de versões textuais anteriores à finalização.
- Somente a profissional aprovada e ativa, com conferência administrativa de CRP registrada, pode acessar seus registros em vínculo adulto ativo/encerrado. Vínculo ativo permite escrita; encerrado, somente consulta. Menor, paciente sem conta adulta ativa, vínculo pendente/retirado e profissional sem vínculo não recebem acesso; suspensão profissional bloqueia o módulo até revisão, sem criar acesso excepcional automático.
- Perfil profissional e vínculo são bloqueados na transação antes do registro, na mesma ordem do encerramento. Testes PostgreSQL cobrem revisão concorrente e gravação disputando com encerramento. Eventos de lista/leitura/criação/edição guardam ator, data e versão, sem corpo clínico, e participam da transação; não são invioláveis contra operadores do banco.
- Estado visual de não salvo, confirmação real de gravação, bloqueio de repetição enquanto salva e comparação explícita com a versão remota. Em 409 o texto local é preservado; em falha de transporte/5xx o resultado é tratado como incerto, sem repetir criação automaticamente. O usuário deve conferir a lista antes de reiniciar uma criação.
- Entrada/saída do editor usa navegação de documento, inclusive os links do portal nesta rota, para que o aviso nativo de texto não salvo cubra recarga/saída/voltar. Troca de rascunho e logout pedem confirmação. Conteúdo é removido ao negar acesso, sair/trocar de conta e deixar a página; retorno pelo cache de navegação exige recarga da lista. Sem localStorage, autosave ou promessa de recuperação após fechar o navegador. O navegador controla a apresentação do aviso; não confiar nele para proteção contra encerramento forçado do processo.
- O backend fixa `CLINICAL_DRAFTS_ENABLED = DEBUG`, sem variável de ambiente que libere o recurso em produção. Com `DJANGO_DEBUG=False`, os endpoints negam acesso ao módulo. Remover o bloqueio requer revisão explícita dos requisitos clínicos/operacionais; não usar DEBUG em produção para contorná-lo.
- Migração `patients/0004_clinicaldraft_clinicaldraftevent_and_more.py` gerada pelo Django; não aplicada pelo agente ao banco persistente de desenvolvimento. Para testar as telas com API local, aplicar as migrações em desenvolvimento conforme README. Não foram cadastradas pessoas reais, habilitado cuidado de menores ou alteradas funções de RT.

## Finalização e adendos — incremento seguinte

- Nenhum rascunho é finalizado em lote, por pagamento, pelo encerramento do vínculo ou pelo pedido do operador nesta conversa. A profissional revisa cada registro e confirma na tela; primeiro precisa salvar o texto local. A API finaliza a versão já salva, não aceita texto adicional na mesma chamada.
- `POST .../records/{record_id}/finalize/` exige `revision` conhecida e `confirm: true`. Demanda, objetivos e registro precisam estar preenchidos, com data clínica não futura. São requisitos mínimos do formulário, não validação automática da qualidade clínica ou de todas as obrigações profissionais. Sem diagnóstico obrigatório ou texto gerado.
- A finalização transacional muda o estado para `finalized`, incrementa a revisão e grava conta autora, data/hora real e identificação preservada do paciente (nome/nascimento) e da profissional (nome público/CRP cadastral). Nome público/CRP não são assinatura ou consulta automática ao conselho. A data de referência clínica não muda; lançamento e finalização são exibidos separadamente. Alterações cadastrais posteriores não reescrevem essa identificação.
- Após finalizar, PATCH devolve 409, DELETE/PUT não existem e nova finalização devolve 409 sem duplicar evento. O original não pode ser reaberto pela profissional. A preservação é imposta pelas rotas autenticadas e pelos campos permitidos; constraints verificam coerência de estado/autoria/datas, mas não tornam banco, migrations ou operadores privilegiados invioláveis. Os modelos não são registrados no admin.
- `GET/POST .../records/{record_id}/addenda/`: consulta paginada em ordem de lançamento ou inclusão imediata de adendo permanente em original finalizado. A inclusão exige revisão conhecida, confirmação, justificativa não vazia (até 2.000 caracteres) e conteúdo não vazio (até 20.000). Conta autora, data e referência ao original são atribuídas pelo servidor; não há edição, exclusão, retrodatação nem substituição de adendo. Corrigir um adendo requer outro, identificando a referência no texto.
- Adendo incrementa só a revisão de concorrência do registro; não altera texto, identificação nem datas do original. Restrição única de revisão por original e bloqueios transacionais impedem duas inclusões usando a mesma revisão. Eventos `finalized`, `amended` e `addenda_read` armazenam apenas metadados; falha na auditoria reverte finalização/inclusão. Consulta de adendos exige a mesma autorização do original.
- Vínculo encerrado continua somente para leitura, inclusive de adendos e rascunhos pendentes. Não se admite nova finalização ou adendo após encerramento neste contrato; correções excepcionais precisam de fluxo autorizado futuro, sem reativação silenciosa. Encerramento não elimina registros nem conclui evoluções pendentes. Suspensão profissional, menor e ausência de vínculo continuam bloqueando acesso.
- A tela separa original e adendos, mostra estado finalizado, preserva texto local em conflito e não repete envio após 409 ou resultado incerto. Para nova tentativa de adendo, o usuário deve conferir os lançamentos no servidor e reabrir o registro; o descarte do texto local exige confirmação. Sem localStorage, envio externo, anexos ou assinatura.
- Migração aditiva `patients/0005_clinicaladdendum_and_more.py`, gerada pelo Django após a 0004; sem exclusão de dados ou conversão automática de rascunhos em finalizados. Não aplicada ao banco persistente de desenvolvimento pelo agente. Migrações são exercitadas nos bancos de teste e em banco efêmero sintético de QA.

## Arquitetura longitudinal

No portal profissional, paciente autorizado → visão geral, anamnese, atendimentos/evoluções, plano terapêutico, monitoramento, documentos e linha do tempo. Só criar navegação quando o respectivo módulo funcionar. Identificação contextual permanece visível para prevenir troca de paciente.

- **Episódio:** contexto de acompanhamento dentro do vínculo autorizado; encerramento não apaga histórico.
- **Anamnese:** revisões com autoria, demanda, contexto relevante, fontes e lacunas; campos adaptáveis à abordagem/faixa etária.
- **Atendimento:** realização/desfecho distinto da consulta agendada e da situação financeira.
- **Evolução:** rascunho → revisão → finalização explícita → adendos rastreáveis. Autor, data efetiva do atendimento, data real do registro e versão preservados. Falta não cria evolução fictícia.
- **Plano/metas:** objetivos acordados e revisões humanas, sem alta automática.
- **Monitoramento posterior:** indicadores escolhidos profissionalmente; unidade, data e fonte; ausência distinta de zero; sem diagnóstico, causalidade ou percentual de recuperação inferidos.
- **Linha do tempo:** projeção somente dos eventos autorizados; não copia conteúdo clínico para logs.

Não criar todas as entidades por antecipação. Vínculo, encontro, registro e permissões exigem contrato e migrações próprias por incremento.

Conteúdo mínimo a validar no primeiro formulário: identificação, demanda/avaliação e objetivos, evolução/procedimentos adotados, encaminhamento/encerramento e referência aos documentos produzidos com emissão, finalidade e destinatário. Esses elementos derivam da Resolução CFP nº 1/2009, com alterações, conforme orientação oficial consultada. Não exigir diagnóstico para toda evolução nem gerar conteúdo automaticamente.

## Integridade e perda de texto

Rascunhos ficam no backend autorizado, sem localStorage ou cache público. Controle de versão e conflito para gravações concorrentes; indicar última confirmação e falha de salvamento. Aviso antes de abandonar conteúdo não salvo e limpeza de estado ao sair/trocar de paciente. Finalização transacional e protegida contra repetição; correção não sobrescreve o original. Atendimentos concluídos podem ter evolução pendente.

## Classificação e acesso

Prontuário, material técnico restrito com classificação fundamentada, documentos emitidos e registros administrativos têm escopos próprios. Titular/representante legitimado poderá solicitar e receber registros pelo procedimento aprovado; ausência de editor clínico no portal do paciente não é negação genérica do direito de acesso. Financeiro/recepção não têm acesso indiscriminado; outra profissional exige fundamento autorizado.

Para menores, seguir `minors-care.md`: vínculo cadastral pendente não libera atendimento ou prontuário. Maioridade encerra acesso derivado exclusivamente da responsabilidade pelo menor sem excluir história. Representação posterior necessita fundamento próprio.

## Documentos

Tipo e finalidade → destinatário → rascunho → revisão profissional → finalização → assinatura aprovada quando cabível → entrega privada rastreável. Templates, cadastro e conteúdo emitido têm versões/snapshots. Documento emitido é preservado; correção referencia versão anterior. Hash/imagem não significa assinatura válida. Tipos, campos, guarda e entrega exigem validação profissional e normativa antes de liberação.

Armazenamento privado e autorização por download são pré-condições de anexos; não usar uploads públicos. Renderização deve impedir conteúdo ativo e buscas remotas arbitrárias. Provedor de assinatura, formatos de exportação e infraestrutura privada continuam pendentes.

## Guarda, direitos e descarte

Não implementar exclusão automática de prontuário ao encerrar atendimento, excluir uma conta ou revogar consentimento. Isso não elimina o direito de solicitar correção, acesso, bloqueio ou eliminação quando cabíveis: cada pedido requer tratamento e resposta fundamentada, sem negativa genérica.

A Resolução CFP nº 1/2009 prevê guarda mínima de cinco anos, com possibilidade de ampliação; não é uma autorização para apagar após cinco anos. A Lei nº 13.787/2018, art. 6º e § 5º, prevê prazo mínimo de vinte anos desde o último registro para eliminação e abrange registros originalmente eletrônicos. A política aplicável ao serviço, categorias documentais, impedimentos judiciais, destinação e procedimento de eliminação precisa ser validada com a RT/jurídico. Não automatizar descarte enquanto isso estiver pendente, nem adotar retenção indefinida sem finalidade e revisão.

Autenticidade e integridade exigem mais que uma data ou hash. Finalização interna, assinatura de documentos e digitalização de originais são operações diferentes; não apresentar uma confirmação por botão como assinatura certificada ou habilitação para destruir originais em papel.

## Checklist de execução e evidência

`[x]` indica a entrega descrita, não certificação do conjunto. Etapas não marcadas continuam bloqueantes para a respectiva capacidade. Usar somente dados sintéticos até a validação operacional.

### 1. Governança e contrato — antes de abrir registros

- [x] Documentar a separação entre administração, assistência e responsabilidade técnica, sem privilégios clínicos automáticos.
- [x] Acrescentar testes de regressão nas APIs existentes para administração/superusuário, profissional administrativa sem vínculo, representante pendente e tentativa de autodeclarar cargo clínico.
- [ ] Confirmar enquadramento/registro ou cadastro da pessoa jurídica e formalização da RT com o CRP competente. Aceite, regularidade, vigência, substituição e atribuições precisam de evidência operacional privada; não armazená-la em documentação pública ou fixtures.
- [ ] Aprovar contrato de guarda/custódia, saída de profissional, transferência e acesso excepcional. Não é autorização implícita decorrente do pedido de desenvolvimento.
- [ ] Mapear operações, finalidades, categorias de dados, agentes e bases legais; revisar necessidade/RIPD e aviso de privacidade. Dados de saúde exigem análise do art. 11 da LGPD; consentimento genérico não resolve todas as operações.

### 2. Menores — antes de ativar o vínculo clínico

- [x] Preservar cadastro separado, sem login automático e com responsabilidade pendente; aceite clínico continua bloqueado, inclusive para conta com privilégios administrativos.
- [ ] Aprovar método de identidade/representação, evidências mínimas, acesso às evidências, retenção e revisão humana; não escolher documentos ou coletar cópias excessivas por suposição.
- [ ] Implementar autorização escrita versionada, escopo, comprovação de manifestação e retirada; um checkbox isolado não equivale a verificação jurídica.
- [ ] Implementar avaliação profissional de adequação remota e contingência, com autoria/data; não a confundir com aprovação administrativa.
- [ ] Tratar segundo responsável, contestação, restrições, maioridade e solicitações legítimas de registros conforme `minors-care.md`. Validar obrigações aplicáveis do ECA Digital.

### 3. Primeiro prontuário funcional

Entregue em desenvolvimento: núcleo adulto abaixo. Marcas concluídas se limitam às APIs e telas verificadas, sem habilitação de menores ou uso real. Auditoria de entrega privada e procedimentos excepcionais permanecem na etapa 4.

- [ ] Implementar autorização por objeto/vínculo/estado em cada leitura e escrita, inclusive negativa a administração, responsável pendente e profissional sem vínculo; reavaliar revogação durante operações concorrentes.
- [x] Criar página identificada do paciente adulto autorizado e formulário mínimo de anamnese/evolução; diferenciar datas de referência, lançamento e autoria.
- [x] Salvar rascunhos no backend, com versão, conflito, confirmação de gravação, preservação local em falha e aviso de texto não salvo; sem localStorage. Não há recuperação após fechar o navegador.
- [x] Finalizar transacionalmente nas APIs adultas, impedindo repetição, sobrescrita e exclusão profissional; testar constraints/transações no PostgreSQL.
- [x] Implementar adendos justificados com autoria/data e referência ao original, sem reabrir silenciosamente o registro.
- [x] Implementar histórico próprio após encerramento, somente leitura inclusive de rascunhos pendentes; encerramento não conclui evoluções.
- [x] Auditar leitura, escrita, finalização e correção com metadados mínimos, sem texto clínico na trilha. Auditoria de entrega segue pendente com o módulo de entrega.

### 4. Documentos, acesso e operação real

- [ ] Aprovar tipos/templates/classificação e implementar arquivos privados, assinatura adequada e entrega com destinatário, finalidade, escopo e comprovante.
- [ ] Implementar canal de direitos do titular/representante, identidade, resposta/prazos, encaminhamento clínico e contestação; separar prontuário de material técnico restrito sem ocultar todo o conteúdo.
- [ ] Validar contratos do serviço remoto, tecnologias reais, privacidade, interrupções e protocolo de crises/encaminhamentos. Não prometer sigilo de integrações ainda não selecionadas.
- [ ] Implementar/validar autenticação reforçada de privilegiados, segregação de infraestrutura, transporte/armazenamento/backups protegidos, restauração testada, monitoramento sem conteúdo sensível e resposta a incidentes.
- [ ] Validar política de retenção e descarte, fornecedores/suboperadores e eventual transferência internacional; não selecionar provedor nem prazo por suposição.
- [ ] Realizar testes integrados com dados sintéticos, desktop/celular, teclado e revisão clínica/jurídica; só então autorizar uso real e deploy por decisão expressa.

## Verificação do núcleo adulto com finalização/adendos

- `uv run ruff check .`: aprovado. `uv run python manage.py test`: 134 testes aprovados no PostgreSQL local confirmado, em banco de teste isolado. Inclui finalização duplicada, edição versus finalização, adendos com revisão repetida, encerramento disputando com finalização/adendo, rollback da auditoria, constraints, CSRF, paginação e isolamento por vínculo/conta.
- `uv run python manage.py test --settings=config.test_settings`: 134 encontrados, 122 aprovados e 12 específicos de PostgreSQL pulados. `uv run python manage.py makemigrations --check --dry-run --settings=config.test_settings`: sem alterações.
- Frontend: lint, typecheck e build aprovados; 16 testes SSR/HTTP e 8 de calendário aprovados. A suíte de calendário mantém o aviso preexistente de inferência de tipo de módulo do Node, sem falhas.
- QA Chromium com API Django real, contas exclusivamente sintéticas e banco isolado: salvar rascunho, cancelar e confirmar finalização, original sem editor, incluir adendos, recarregar com preservação, conflito entre duas abas mantendo texto local, aviso nativo de saída e histórico somente leitura após encerrar. Verificados 1440×900 e 390×844, sem overflow, labels e navegação por teclado, sem conteúdo no localStorage.
- A primeira sessão integrada usou SQLite efêmero e apresentou respostas 500 ao recarregar a lista em paralelo à inclusão de adendos. Isso não foi considerado aprovação do fluxo integrado: o percurso foi repetido com PostgreSQL efêmero (banco adotado), com criação 201, finalização 200, adendo 201 e recargas 200, sem falhas de lista. O conflito entre abas e o histórico encerrado também têm regressões em PostgreSQL; não se afirma equivalência operacional do SQLite.
- Console: 403 esperado ao consultar sessão sem login e 409 no cenário deliberado de conflito; sem exceções JavaScript observadas. Servidores temporários encerrados e banco PostgreSQL efêmero removido pelo teardown de testes. O banco persistente de desenvolvimento e os cadastros existentes não foram alterados. Migrações 0004/0005 aguardam aplicação local pelo operador; sem commit, publicação ou deploy.

Autoavaliação do incremento: precisão 4/5 (API/concorrência e integração verificadas; não valida qualidade clínica), completude 3/5 (núcleo adulto entregue, mas menores, documentos e operação real não estão concluídos), clareza 4/5 (contratos e limites explícitos; documentos ainda contêm histórico de etapas), acionabilidade 4/5 (migrações geradas e inicialização no README; aplicação persistente pendente), concisão 3/5 (formulários e tratamento de falhas extensos). Média 3,6/5. Melhorias por impacto: definir e implementar representação/autorização de menores; aprovar documentos/entrega privada; consolidar a documentação histórica sem perder decisões. O operador deve considerar esta entrega como núcleo adulto de desenvolvimento, não “prontuário completo pronto para atendimento”.

## Fontes oficiais e limites da conferência

Consulta técnica em 07/12/2026; não é levantamento jurídico exaustivo de vigência, alterações, normas locais ou enquadramento da NetNeuro. As orientações dos conselhos ajudam a interpretar, mas não substituem os atos normativos e a validação profissional. Nenhum CRP individual foi consultado.

- [LGPD, Lei nº 13.709/2018](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm): arts. 5º, 6º, 11, 14, 16, 18 e 19; mapear também obrigações de segurança/incidentes aplicáveis, sem confundir base legal de dados com autorização terapêutica.
- [Lei nº 13.787/2018](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13787.htm): integridade, autenticidade, confidencialidade, proteção e guarda/eliminação.
- [CFP — pessoa jurídica e Resolução nº 16/2019](https://site.cfp.org.br/cfp-publica-nova-resolucao-sobre-pessoa-juridica/): enquadramento, registro/cadastro e documentação de RT. Não pressupor regularização por cadastro de usuário.
- [CRP-12 — atendimento online](https://site.crpsc.org.br/perguntas-frequentes/atendimento-online/), atualizado em 03/06/2025: orientação sobre Resolução CFP nº 9/2024, adequação, contrato, sigilo, registro e crises. Não importar exigência antiga de cadastro e-Psi como regra atual.
- [CRP-12 — crianças, adolescentes e famílias](https://site.crpsc.org.br/atendimento-a-criancas-adolescentes-e-suas-familias/), atualizado em 11/07/2025: orientação sobre Código de Ética, Resoluções CFP nº 1/2009, 5/2010, 6/2019 e 13/2022; conteúdo mínimo, representação, sigilo e maioridade. As normas são referenciadas pela orientação; não foi feita nova leitura integral de todos os atos nesta etapa.
- [ANPD — Enunciado nº 1/2023](https://www.gov.br/anpd/pt-br/assuntos/noticias/anpd-divulga-enunciado-sobre-o-tratamento-de-dados-pessoais-de-criancas-e-adolescentes): hipóteses legais dos arts. 7º/11 e melhor interesse. Não interpretar a menção a legítimo interesse como autorização dessa base para dados sensíveis de saúde.
- [ANPD — ECA Digital](https://www.gov.br/anpd/pt-br/assuntos/eca-digital): referência para a avaliação pendente já registrada em `minors-care.md`; não afirmar implementação ou revisão integral nesta etapa.

## Sequência e aceite

1. Vínculos, custódia e autorização por objeto, com testes negativos.
2. Anamnese/evolução com rascunho, conflitos, finalização e adendos.
3. Templates aprovados, emissão, arquivos privados e entrega.
4. Metas e monitoramento opcional, com fontes e lacunas explícitas.
5. Instrumentos/alertas somente com licença, validação e protocolo operacional.

IA, gravação e transcrição não fazem parte do núcleo inicial; nenhuma integração ou envio externo de dados clínicos foi autorizado. O funcionamento não depende desses recursos.

Verificar isolamento entre famílias/profissionais, acessos do titular/representante, papéis administrativos, concorrência, perda de texto, falha de armazenamento, finalização repetida, histórico e downloads. Constraints e transações exigem testes PostgreSQL. Não usar dados de `aux/` em testes. A conferência de fontes acima não certifica conformidade nem conclui o prontuário.

### Evidência da etapa preparatória — 07/12/2026

Ruff aprovado; 105 testes backend aprovados em PostgreSQL local de desenvolvimento, com banco de teste isolado. Em `config.test_settings`, 105 encontrados, 100 aprovados e 5 específicos de PostgreSQL pulados. Verificação de migrações sem alterações e `git diff --check` aprovados. Os quatro testes novos exercitam as APIs já existentes: não validam editor, finalização, documentos ou autorização clínica de menores, que ainda não existem. Não houve alteração de frontend, banco de desenvolvimento, permissões reais, implantação ou consulta de pessoas reais; QA de navegador não foi repetido nesta etapa.

Autoavaliação desta etapa: precisão 4/5 (fontes oficiais e testes, sem revisão integral de todos os atos); completude 3/5 (preparação entregue, prontuário não concluído por contrato de guarda e formalização pendentes); clareza 4/5 (estado de cada entrega explícito, documento extenso); acionabilidade 4/5 (checklist e responsáveis funcionais, validação externa pendente); concisão 4/5 (checklist único, sem duplicar a implementação em outro plano). Média 3,8/5. Prioridade de melhoria: registrar a decisão formal de custódia e o procedimento de representação, para então implementar o primeiro registro clínico e testar ponta a ponta. Essa lacuna não pode ser resolvida atribuindo privilégios por suposição.
