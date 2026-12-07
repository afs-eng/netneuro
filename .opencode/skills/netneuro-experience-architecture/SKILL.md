---
name: netneuro-experience-architecture
description: Use ao organizar as jornadas, rotas e navegação pública, do paciente/responsável, da profissional e da gestão da NetNeuro, preservando contratos e autorização no backend.
compatibility: opencode
---

# NetNeuro — arquitetura de experiência

## Antes de agir

Leia `AGENTS.md`, `README.md`, `docs/retomada.md` e o Git. Preserve trabalho existente. Consulte `docs/workspaces.md` para rotas implementadas e `docs/architecture.md` para capacidades propostas. Carregar esta skill não autoriza implementar todos os módulos, mudar políticas, integrar provedores ou publicar.

Escolha o incremento dentro do pedido atual. Para regras pendentes, apresente a decisão necessária em vez de inventá-la. Não inicie subagentes sem pedido explícito do usuário.

## Fronteiras da experiência

- Público: `/`, `/psicologas`, `/psicologas/{id}`; divulgação e horários livres, nunca dados clínicos.
- Paciente/responsável: `/conta`; ações próprias, responsabilidade e futuras consultas/documentos destinados. Cadastro de responsável não cria paciente adulto; menor não recebe login automaticamente.
- Profissional: `/profissional`; navegação operacional própria, sem marketing. Exibir apenas módulos funcionais. Disponibilidade não equivale a consulta reservada.
- Gestão: reutilizar o painel existente quando adequado. Revisão cadastral, suporte, financeiro e responsabilidade clínica têm escopos diferentes; administração não recebe acesso clínico universal.

Rotas são apresentação, não autorização. Uma única arquitetura de dados e sessão serve ambientes diferentes. Django verifica papel, objeto, vínculo e estado em cada operação; nunca carregar pacientes globalmente para filtrar no navegador.

## Implementação

1. Mapeie importadores, APIs e estados afetados antes da edição.
2. Preserve URLs existentes; crie páginas próprias para funções reais em vez de misturar todos os formulários na entrada.
3. Preserve V5 roxo/lavanda público e calendário profissional inspirado no Google Agenda. Não imponha as referências visuais do material original.
4. Use `netneuro-nextjs` e `netneuro-ui` para frontend; `netneuro-django-api` para backend; `netneuro-security` e `netneuro-testing` em cada incremento.
5. Prontuário/documentos: carregue `netneuro-intelligent-clinical-record`. Menores: consulte `docs/minors-care.md`. Financeiro: carregue `netneuro-payments`, sem split imediato nem calendário de competência inventado. CRP: carregue `netneuro-crp-verification`, sem simular consulta automática.
6. Trate carregamento, falha recuperável, vazio, conta de outro público e sessão expirada. Não apresente indisponibilidade como ausência de registros.
7. Verifique teclado, foco, navegação direta/recarga e desktop/celular com dados sintéticos. Execute as verificações de `AGENTS.md` conforme a superfície alterada.

## Entrega

Atualize documentação existente, sem criar uma segunda árvore de arquitetura. Informe funções implementadas, propostas, integrações e decisões pendentes separadamente. Links ou telas não comprovam funcionamento do ciclo assistencial. Não crie métricas fictícias, menus clínicos vazios ou botões que simulem pagamento/atendimento.

Adaptada do material de arquitetura de experiência fornecido pelo usuário; políticas locais prevalecem. Não copiar dados de referência de `aux/` nem enviar seu conteúdo a serviços externos.
