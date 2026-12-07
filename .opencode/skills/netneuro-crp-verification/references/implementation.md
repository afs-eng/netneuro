# Guia para incrementos autorizados de verificação

Referência de projeto, não especificação aprovada nem código já implementado. Os caminhos de implementação devem seguir a estrutura real do repositório.

## Ordem recomendada

1. Descobrir contrato oficial e registrar limites, sem consultar pessoas reais por rotina.
2. Propor um incremento de revisão manual auditável, reutilizando os modelos e o Django Admin existentes quando adequado.
3. Aprovar critérios de identidade, evidências mínimas, retenção e revalidação.
4. Implementar migração aditiva, autorização e testes do incremento aprovado, sem promover profissionais automaticamente.
5. Integrar fonte automática somente se contrato e autorização forem confirmados. Conectar elegibilidade aos demais módulos apenas quando existirem e isso estiver no escopo.

## Dados e domínio

- Preservar CRP original, regional e número como strings; não perder zeros, inventar dígito verificador, tamanho universal ou equivalência de formatos. Formatos especiais, inscrições secundárias e mudanças de regional exigem documentação oficial ou revisão.
- Distinguir última tentativa de consulta e última conferência conclusiva. Preservar fonte, método, data da consulta, data da fonte se disponível, responsável pela revisão, motivo e referência mínima da evidência.
- Guardar histórico de alterações/decisões e versão da inscrição. Não reescrever decisão anterior, armazenar resposta externa integral por padrão ou inventar data de atualização.
- Separar resultado da busca (encontrado, não encontrado, ambíguo, indisponível) de situação cadastral e decisão interna. Os códigos internos não são códigos do CFP; mapear apenas valores documentados.
- Tratar divergência de nome, nome social, homônimos e alteração civil por revisão. Evitar coleta excessiva de documentos/CPF. Confirmar nome não equivale a confirmar identidade.
- Se múltiplas inscrições forem aprovadas para implementação, definir chave canônica, duplicidade e aplicabilidade sem contornar restrições pessoais. Não substituir o campo único atual sem migração planejada.

## Revisão administrativa

Exigir usuário com permissão específica, fonte oficial, data, resultado observado, justificativa e referência da evidência. Proibir autoaprovação e alteração desses campos pelo frontend da profissional. Verificar concorrência com o fluxo de revisão já existente.

Evidências e documentos de identidade são privados, com acesso mínimo e política de retenção. O perfil público não recebe documentos, CPF, motivos disciplinares ou informações sobre outras contas.

Selo futuro, se aprovado: “Registro profissional conferido pela NetNeuro”, com data/método fiéis. Definir condições de exibição e remoção; evitar promessa de atualização contínua, certificação pelo CFP ou garantia clínica. Não criar selo com base somente no timestamp legado.

## Integração e consistência

- Host e URL controlados pelo backend, TLS validado, redirecionamentos controlados e proteção contra SSRF; entrada da profissional não pode escolher destino de rede.
- Timeouts, limite de resposta e validação do contrato. Retentativas limitadas para falhas transitórias, respeitando limites oficiais. Não retentar automaticamente permissão negada, autenticação ou CAPTCHA.
- Diferenciar status desconhecido, HTML com HTTP 200, 404 ambíguo, resposta incompleta, 429, falhas e dados antigos. Ausência na busca não prova exercício ilegal.
- Evitar transações longas durante consulta externa; comparar a versão antes de persistir e descartar resultado obsoleto.
- Revalidação deve usar Celery/Redis existentes se necessária e autorizada. Não introduzir outro agendador ou cron de provedor por conveniência. Prazo e consequência do vencimento exigem aprovação, inclusive capacidade operacional da fila manual.
- Falha não estende validade nem revoga automaticamente evidência ainda vigente. Restrição confirmada deve ser encaminhada pelo procedimento aprovado.
- Ações com escrita/revalidação devem ser idempotentes. Se houver dry-run, definir explicitamente seus efeitos; não gravar ou consultar fontes externas silenciosamente.

## Matriz mínima de testes por incremento

| Área | Cenários |
| --- | --- |
| Cadastro | Preservar zeros; ambiguidades; alteração de inscrição não reutiliza evidência anterior |
| Revisão | Sem permissão; outro usuário; autoaprovação; falta de evidência; conflito de versão; histórico |
| Identidade | Homônimo, divergência e nome social não decidem titularidade automaticamente |
| Adapter | Contrato válido, desconhecido, agregado, HTML, timeout, 429, 401/403, 5xx, 404 ambíguo |
| Concorrência | Duplicidade, resposta de inscrição antiga, decisões simultâneas e idempotência |
| Legado | Sem promoção automática ou bloqueio novo sem política; aprovação e revisão existentes preservadas |
| Privacidade | Sem dados sensíveis em logs/perfil público; evidência privada; destino de rede não controlado pelo usuário |
| Interface | Carregamento, revisão manual, falha e resultado reais; teclado e celular |

Fixtures sintéticas/mocks provam comportamento local, não funcionamento do CFP. Teste de contrato externo depende de autorização e deve ser relatado separadamente. Para módulos ainda inexistentes, registrar dependência em vez de simular integração concluída.
