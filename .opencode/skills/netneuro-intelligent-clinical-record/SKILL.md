---
name: netneuro-intelligent-clinical-record
description: Use ao planejar ou implementar prontuário longitudinal, anamnese, evoluções, metas, monitoramento e documentos psicológicos na NetNeuro, com vínculo autorizado, autoria e histórico.
compatibility: opencode
---

# NetNeuro — prontuário longitudinal

## Escopo e pré-condições

Leia `AGENTS.md`, `README.md`, `docs/clinical-record.md`, `docs/minors-care.md` e os modelos/APIs afetados. Confirme o Git. Carregue `netneuro-django-api`, `netneuro-security`, `netneuro-testing` e, ao alterar interface, `netneuro-nextjs` e `netneuro-ui`.

Esta skill orienta somente o incremento solicitado: não cria autorização para implementar todo o módulo, conceder vínculo, instalar dependências, consultar dados reais, integrar IA, definir guarda normativa ou publicar. Não delegue sem solicitação explícita.

Antes de abrir qualquer registro, é necessário contrato aprovado para ativação/encerramento do vínculo profissional–paciente, custódia, acesso histórico e representação. Se pendente, não improvise autorização por cadastro, pagamento, CRP ou papel de administrador.

## Contrato clínico

- Reutilize `Patient`, `Responsibility` e contas existentes, sem duplicação. Cadastro de menor não libera cuidado; verificar representação, autorização escrita e adequação profissional conforme contrato local.
- Organize prontuário por paciente, vínculo e episódio autorizado. Troca de profissional não transfere todo o histórico automaticamente.
- Separe consulta, atendimento, evolução, pagamento e documento: concluir um não finaliza os outros.
- Mantenha identificação contextual do paciente na tela; não inclua conteúdo clínico em URLs, títulos do navegador, notificações, logs ou analytics.
- Anamnese e evolução permitem texto livre e módulos opcionais, fontes e lacunas. Não transformar ausência em negação ou zero, nem copiar dados de outro contexto.
- Rascunho no backend autorizado, versão e detecção de concorrência; sucesso só após confirmação. Avisar falha e risco de perda; limpar estado ao sair/trocar de paciente. Nunca persistir texto clínico em localStorage.
- Finalização explícita e transacional com autoria/data. Registro finalizado recebe adendo justificado, não sobrescrita silenciosa. Preservar original, data do atendimento e data verdadeira do lançamento.
- Falta/cancelamento gera registro operacional, não evolução fictícia.

## Classificação e documentos

Distinga prontuário, materiais técnicos restritos com fundamento, documento emitido e informação administrativa. Não esconda todo o prontuário como “notas privadas”. Solicitação e entrega ao titular/representante legitimado exigem identidade, escopo, autorização e trilha; não negar genericamente acesso legítimo.

Documentos: tipo/finalidade/destinatário → rascunho → revisão profissional → finalização → assinatura efetivamente aprovada quando necessária → entrega rastreável. Templates e dados são versionados; edição do modelo não altera emissão anterior. Hash ou imagem não equivale a assinatura válida. Não emitir diagnóstico/atestado automaticamente por presença ou pagamento.

Arquivos privados, autorização por download, validação de conteúdo/tamanho e proteção de renderização. Não adicionar upload ou assinatura sem armazenamento e contratos adequados. Prazos de guarda, instrumentos e templates exigem fontes oficiais atuais e validação profissional; esta skill não certifica conformidade.

## Incrementos posteriores

Metas e monitoramento são opcionais por caso, abordagem e faixa etária. Registrar fonte, unidade, data e motivos de ausência; não inferir eficácia, diagnóstico ou alta de gráficos. Instrumentos dependem de licença e aprovação de uso. Alertas sensíveis dependem de protocolo e responsável real de resposta.

IA, gravação e transcrição estão fora do núcleo inicial. Não adicionar SDK, flag que habilite processamento externo ou envio de registros sem autorização específica, avaliação de privacidade e contrato. O prontuário funciona integralmente sem IA.

## Verificação e entrega

Testar próprio/outro paciente, profissional sem vínculo, responsável pendente, maioridade, financeiro/suporte, sessão expirada, finalização repetida, conflitos e falha de gravação. Testar constraints/transações em PostgreSQL local conforme `AGENTS.md`. Fixtures exclusivamente sintéticas. Não afirmar cobertura de casos ainda não implementados.

Entregar apenas o incremento verificado, atualizar `docs/clinical-record.md` e `docs/retomada.md` e declarar pendências. Adaptada da referência clínica fornecida pelo usuário, sem incorporar seus exemplos como dados ou políticas aprovadas.
