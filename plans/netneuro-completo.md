# Construção integral da NetNeuro

Status: plano proposto, aguardando validação de escopo e decisões. Não iniciar implementação automaticamente. Especificação principal: [`../docs/architecture.md`](../docs/architecture.md); vocabulário: [`../GLOSSARY.md`](../GLOSSARY.md). As entregas existentes não serão apagadas ou recriadas por padrão.

## Estratégia

Desenhar todo o produto agora e executar incrementos verticais com backend, interface e testes. Cada etapa abaixo é um marco: antes de implementá-lo, dividi-lo em mudanças menores de um PR, com contrato e critérios específicos aprovados. Não fazer um único PR com o sistema inteiro nem criar todas as tabelas por antecipação.

Sem delegação, publicação, migração operacional ou troca de stack nesta fase. GitNexus e material de `aux/` não são necessários para este plano. Revisão independente permanece pendente.

## Marcos e dependências

### 1. Fechar o contrato do produto

- Contexto: só cadastro, publicação e disponibilidade estão implementados; o destino é uma plataforma assistencial completa.
- Trabalho: decidir os oito grupos de pendências de `docs/architecture.md`; aprovar atores, jornadas e escopo de lançamento; registrar decisões duradouras em ADRs quando aprovadas.
- Dependência: nenhuma. Saída: regras confirmadas e pendências bloqueantes associadas aos módulos; nenhuma regra clínica/financeira presumida.
- Verificação: revisão humana das jornadas, matriz de permissões e casos de exceção. Retorno: revisar o documento, sem efeito sobre dados existentes.

### 2. Identidade, pacientes e autorização assistencial

- Contexto atualizado: conta com papéis em `backend/apps/accounts/models.py`; primeiro incremento aprovado e implementado em `backend/apps/patients/`, com responsável, menor separado e vínculo pendente. Detalhes em [`../docs/patient-registration.md`](../docs/patient-registration.md). Ainda sem autorização clínica, verificação ou vínculo profissional–paciente.
- Trabalho: contrato de paciente e vínculo, permissões por objeto, onboarding e recuperação de acesso conforme decisões; interface mínima correspondente. Incluir a regra confirmada de atendimento online a menores de 18 anos, com cadastros separados de responsável e menor e vínculo de responsabilidade. Separar conta de acesso do cadastro assistencial; não presumir login próprio do menor. Definir verificação, autorizações e transição à maioridade antes de implementar. Separar suporte/financeiro de acesso clínico.
- Dependência: 1. Saída: profissional A não vê paciente de B; paciente não altera vínculo/autoridades; suspensão e encerramento seguem política aprovada.
- Contrato de menores: seguir [`../docs/minors-care.md`](../docs/minors-care.md), incluindo autorização escrita, avaliação profissional, separação de prontuário/materiais exclusivos e maioridade. Fluxo acolhido não substitui as validações ainda pendentes.
- Verificação: testes de autorização por ator, vínculo e ID; responsável não acessa menor sem legitimidade verificada; representante legitimado exerce o direito de acesso ao prontuário sem receber materiais exclusivos; identidades de responsável/paciente não se confundem; recuperação sem enumeração ou exposição de credenciais. Retorno: desabilitar novos fluxos sem apagar vínculos auditáveis.

### 3. Reserva e consulta reais

- Contexto: disponibilidade existente em `backend/apps/professionals/`; agenda privada atual mostra janelas, não compromissos.
- Trabalho: contrato de reserva, prazo e consulta; ocupação com intervalo, cancelamento/remarcação atômicos; agendas de paciente/profissional; criação pela profissional somente se aprovada no marco 1.
- Dependência: 2. Saída: disputa pelo mesmo horário admite apenas uma ocupação válida; expiração e repetição de requisição são seguras; mudança de rotina não cancela compromisso.
- Verificação: cenários concorrentes no PostgreSQL local, teste de relógio/expiração e navegador. Retorno: suspender criação, mantendo consultas existentes consultáveis; não liberar ocupações sem conciliação.

### 4. Cobrança e conciliação

- Contexto: recebimento pertence à plataforma; pagamento e reserva são estados distintos.
- Trabalho: contrato e aprovação de provedor, sandbox, idempotência, verificação de eventos, pagamento tardio e estorno; integrar confirmação à consulta sem confiar no navegador.
- Dependência: 3 e escolha autorizada de provedor. Saída: evento duplicado/fora de ordem não duplica confirmação; pagamento de vaga expirada é tratado explicitamente.
- Verificação: sandbox, assinatura inválida, timeout, duplicidade e concorrência. Retorno: interromper novas cobranças, manter conciliação das já iniciadas.

### 5. Atendimento e sala privada

- Contexto: consulta confirmada não comprova sessão realizada.
- Trabalho: jornada profissional–paciente, sala autorizada conforme provedor aprovado, contingência, marcação de desfechos e auditoria.
- Dependência: 3–4. Saída: somente participantes autorizados entram; conclusão/falta/cancelamento têm regras e autoria; ausência de vídeo não produz conclusão automática.
- Verificação: permissões da sala, janela temporal, repetição de conclusão e falha externa. Retorno: desabilitar sala mantendo instruções operacionais de contingência aprovadas.

### 6. Prontuário e evolução

- Contexto: nenhum conteúdo clínico está persistido hoje; vínculo e atendimento já devem existir.
- Trabalho: campos mínimos aprovados, rascunhos, finalização, adendos, linha do tempo e auditoria de leitura/exportação. Definir tratamento de edição concorrente.
- Dependência: 2 e 5. Saída: registros finalizados não sofrem reescrita silenciosa; conteúdo não aparece a terceiros, financeiro ou logs; nenhum storage clínico no navegador.
- Verificação: testes negativos por vínculo, concorrência de edição, autoria e preservação do original. Retorno: bloquear novas alterações sem remover registros assistenciais ou interromper acesso autorizado necessário.

### 7. Documentos e relatórios

- Contexto: evolução interna, documento clínico e relatório operacional são objetos distintos.
- Trabalho: tipos aprovados, revisão profissional, versionamento, arquivos privados, entrega ao destinatário e relatórios operacionais sem conteúdo clínico. Assinatura e guarda conforme decisão validada.
- Dependência: 6; indicadores operacionais podem avançar após 5 se contratos estiverem estáveis. Saída: não há emissão automática sem responsável; download e exportação respeitam objeto/finalidade.
- Verificação: upload inválido, download por terceiro, versão final e conteúdo dos relatórios. Retorno: suspender emissão nova preservando arquivos emitidos e rastreabilidade.

### 8. Fechamento, notas e repasses

- Contexto: R$ 40 por consulta concluída; corte dia 20 às 17h em Brasília, conclusão após corte no fechamento seguinte, nota antes das 00h do dia 21 e repasse no dia 5 seguinte mediante nota aprovada. Primeiro ciclo 01–20/01/2027 às 17h. Contrato/procedimento e decisões restantes em `docs/repasses.md`.
- Trabalho: lançamentos históricos, extrato profissional, fechamento, aprovação fiscal, transferência e conciliação, sem split imediato; indicadores financeiros separados da clínica.
- Primeiro incremento local implementado: conclusão declarada auditável + lançamento único e período de referência (`patients/0014`). Não fecha períodos nem libera valores. Evidências e próximo incremento em `docs/repasses.md`.
- Dependência: 4–5 e decisões restantes de corte, atribuição e exceções fiscais de `docs/repasses.md`. Saída: 21 consultas elegíveis resultam em R$ 840; repetição não duplica repasse; nota aprovada não marca pagamento sem confirmação.
- Verificação: precisão monetária, nota rejeitada/atrasada, estorno, transferência incerta e concorrência. Retorno: pausar novas transferências e conciliar as pendentes; nunca apagar histórico liquidado.

### 9. Comunicação e operação administrativa

- Contexto: confirmação e lembrete são efeitos da consulta, não fonte de seu estado.
- Trabalho: contratos de comunicação, consentimento/preferências, envios mínimos, trabalho pendente durável, retentativa e painel de suporte com privilégio mínimo.
- Dependência: 3 e provedores autorizados; adicionar notificações de 4–8 conforme esses módulos existirem. Saída: indisponibilidade de mensagem não desfaz consulta; retentativa não envia informação clínica nem notificação indevida de estado antigo.
- Verificação: falhas parciais, retry, destinatário e eventos obsoletos. Retorno: pausar envios, manter registro de pendências e consultas.

### 10. Aceite integrado e prontidão operacional

- Contexto: ter módulos isolados não torna o produto pronto para uso real.
- Trabalho: jornadas ponta a ponta, acessibilidade, segurança, restauração, alertas, runbooks, revisão profissional/jurídica e plano de implantação/retorno.
- Dependência: 1–9. Saída: critérios da seção 9 de `docs/architecture.md` comprovados, decisões fechadas e aceite humano; nenhuma promessa de conformidade baseada só em testes.
- Verificação: comandos abaixo mais ensaio integrado e sandbox. Retorno: plano aprovado por release, preservando dados e conciliação; deploy depende de autorização explícita.

## Verificações comuns às mudanças

Frontend na raiz: `npm run lint`, `npm run typecheck`, `npm run build`, `npm run test:public`, `npm run test:calendar`; navegador local desktop e celular com dados fictícios.

Backend em `backend/`: `uv run ruff check .`, `uv run python manage.py test --settings=config.test_settings`, `uv run python manage.py makemigrations --check --dry-run --settings=config.test_settings`. Mudanças de transação/constraint/consulta exigem também `uv run python manage.py test` com PostgreSQL exclusivamente local de desenvolvimento, sem imprimir credenciais.

Cada mudança deve acrescentar testes específicos da capacidade e regressões dos consumidores afetados; passar a suíte antiga não substitui critérios novos. Os comandos acima são um plano de validação futura, não testes executados nesta entrega documental.

## Manutenção do plano

Antes de cada marco: reler arquitetura, arquivos afetados e estado real; fechar suas pendências; definir contratos e testes; solicitar aprovação quando houver decisão de produto. Ao terminar: registrar evidência executada, limites e status. Se uma decisão mudar, atualizar dependências e módulos afetados antes de continuar. Nenhuma etapa autoriza commit, push ou deploy automaticamente.

## Autoavaliação desta proposta

| Eixo | Nota | Evidência e limite |
| --- | --- | --- |
| Precisão | 4/5 | Estado atual fundamentado nos modelos, rotas e documentos lidos; não foi auditado todo o código. |
| Completude | 3/5 | Jornada integral mapeada; regras de relatórios, vínculo e financeiro ainda impedem especificação fechada. Resolver no marco 1. |
| Clareza | 4/5 | Implementado e proposto separados; diagramas detalhados de sequência ainda serão necessários nos contratos. |
| Acionabilidade | 4/5 | Marcos com dependências, saídas e verificação; cada marco ainda precisa de decomposição em PRs após decisões. |
| Concisão | 4/5 | Arquitetura centralizada e plano separado; há repetição intencional das condições de segurança. |

Média: 3,8/5. Melhorias prioritárias: obter as decisões do marco 1, detalhar contratos por incremento e submeter a revisão independente quando autorizada. O usuário deve avaliar esta entrega como desenho integral inicial, não como projeto executivo já fechado ou software concluído.
