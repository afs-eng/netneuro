# Prontuário e documentos — contrato de construção

Status: vínculo adulto implementado conforme `care-relationships.md`. **Prontuário e documentos clínicos ainda não implementados.** As skills locais orientam implementação, não habilitam atendimento. Não representa validação normativa ou jurídica.

## Pré-condições bloqueantes

Ativação aprovada: paciente solicita, profissional aceita. A profissional registra o encerramento, inclusive quando solicitado pelo paciente. Após encerramento, poderá consultar o histórico do cuidado que prestou, sem editar registros finalizados nem acessar os de outras profissionais. Registros e relatórios finalizados não poderão ser apagados ou sobrescritos pela profissional; correções exigirão adendos justificados, datados e com autoria. Estas regras de prontuário ainda precisam ser implementadas; o incremento atual preserva apenas o histórico do vínculo.

Permanecem bloqueantes: custódia e transferência; representação e autorização escrita para menores; classificação e entrega de registros. Cadastro, pagamento, publicação profissional ou papel administrativo não concedem acesso clínico por si sós. Reutilizar `Patient` e `Responsibility` existentes.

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

## Integridade e perda de texto

Rascunhos ficam no backend autorizado, sem localStorage ou cache público. Controle de versão e conflito para gravações concorrentes; indicar última confirmação e falha de salvamento. Aviso antes de abandonar conteúdo não salvo e limpeza de estado ao sair/trocar de paciente. Finalização transacional e protegida contra repetição; correção não sobrescreve o original. Atendimentos concluídos podem ter evolução pendente.

## Classificação e acesso

Prontuário, material técnico restrito com classificação fundamentada, documentos emitidos e registros administrativos têm escopos próprios. Titular/representante legitimado poderá solicitar e receber registros pelo procedimento aprovado; ausência de editor clínico no portal do paciente não é negação genérica do direito de acesso. Financeiro/recepção não têm acesso indiscriminado; outra profissional exige fundamento autorizado.

Para menores, seguir `minors-care.md`: vínculo cadastral pendente não libera atendimento ou prontuário. Maioridade encerra acesso derivado exclusivamente da responsabilidade pelo menor sem excluir história. Representação posterior necessita fundamento próprio.

## Documentos

Tipo e finalidade → destinatário → rascunho → revisão profissional → finalização → assinatura aprovada quando cabível → entrega privada rastreável. Templates, cadastro e conteúdo emitido têm versões/snapshots. Documento emitido é preservado; correção referencia versão anterior. Hash/imagem não significa assinatura válida. Tipos, campos, guarda e entrega exigem validação profissional e normativa antes de liberação.

Armazenamento privado e autorização por download são pré-condições de anexos; não usar uploads públicos. Renderização deve impedir conteúdo ativo e buscas remotas arbitrárias. Provedor de assinatura, formatos de exportação e infraestrutura privada continuam pendentes.

## Sequência e aceite

1. Vínculos, custódia e autorização por objeto, com testes negativos.
2. Anamnese/evolução com rascunho, conflitos, finalização e adendos.
3. Templates aprovados, emissão, arquivos privados e entrega.
4. Metas e monitoramento opcional, com fontes e lacunas explícitas.
5. Instrumentos/alertas somente com licença, validação e protocolo operacional.

IA, gravação e transcrição não fazem parte do núcleo inicial; nenhuma integração ou envio externo de dados clínicos foi autorizado. O funcionamento não depende desses recursos.

Verificar isolamento entre famílias/profissionais, acessos do titular/representante, papéis administrativos, concorrência, perda de texto, falha de armazenamento, finalização repetida, histórico e downloads. Constraints e transações exigem testes PostgreSQL. Não usar dados de `aux/` em testes. As fontes normativas citadas na referência não foram revalidadas nesta adaptação.
