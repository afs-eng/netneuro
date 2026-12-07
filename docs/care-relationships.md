# Vínculo profissional–paciente — primeiro incremento

Implementado para autocadastro de paciente adulto, com dados autodeclarados e exclusivamente fictícios nesta fase. Não habilita operação clínica real, prontuário, consultas ou pagamentos.

## Fluxo

- Catálogo → perfil público → solicitar acompanhamento → `/conta/acompanhamentos`.
- Paciente informa seu próprio nome e nascimento; a conta recebe um `Patient` separado. Não associa pacientes existentes por ID e não cria perfil para conta de responsável.
- Solicitação compartilha apenas o nome com a profissional. Não contém texto clínico.
- Profissional aprovada, com conferência administrativa de CRP registrada, aceita em `/profissional/pacientes`. Conferência não é consulta automática ao conselho.
- Paciente pode retirar solicitação pendente, preservando os eventos. Só o aceite ativa o vínculo.
- Paciente solicita encerramento; profissional registra a conclusão com motivo estruturado. Também pode encerrar por decisão profissional. Não conclui atendimentos, cancela consultas ou gera relatórios automaticamente.
- Vínculos encerrados/retirados permanecem no histórico. Nova solicitação para o mesmo par e reabertura não estão disponíveis neste incremento.

## Contrato privado

- `GET/POST /api/v1/me/patient/`: próprio autocadastro adulto, sem edição neste incremento.
- `GET/POST /api/v1/me/care-relationships/`: próprios vínculos/solicitação.
- `POST /api/v1/me/care-relationships/{id}/withdraw/` e `request-closure/`.
- `GET /api/v1/me/professional/care-relationships/`: somente vínculos da profissional autenticada.
- `POST /api/v1/me/professional/care-relationships/{id}/accept/` e `close/`.

Listas paginadas, respostas privadas sem cache, sessão/CSRF e campos de entrada explícitos. Sem listagem global de pacientes, acesso administrativo genérico ou endpoints de exclusão/edição de vínculos. Transições e eventos (autor, tipo, data) são gravados na mesma transação, com locks e constraints. Eventos não são uma trilha inviolável contra operadores do banco.

Menores não são ativáveis, mesmo por associação direta de um registro no banco: faltam verificação de representação, autorização escrita e avaliação profissional. Idade/identidade de adultos ainda são autodeclaradas; documentos de identidade não são coletados neste fluxo.

## Entrega e limites

Aplicar as migrações geradas em desenvolvimento antes de usar as novas telas: em `backend/`, `uv run python manage.py migrate`. Não foi executado migrate no banco de desenvolvimento por este incremento; testes criam banco isolado.

Prontuário, finalização imutável/adendos, documentos privados, transferência/custódia, recusa profissional, notificações e verificação documental continuam pendentes. O histórico aqui é exclusivamente administrativo do vínculo; não representa implementação das garantias de prontuário previstas em `clinical-record.md`.

## Verificação — 07/12/2026

- 101 testes backend aprovados no PostgreSQL local de desenvolvimento, em banco de teste isolado. Incluem concorrência de aceite duplo e aceite versus retirada, isolamento, CSRF, campos indevidos, bloqueio de menores, encerramento e rollback quando falha a auditoria.
- Em `config.test_settings`, 101 encontrados, 96 aprovados e 5 específicos de PostgreSQL pulados.
- Ruff, verificação de migrações sem alterações, lint, typecheck, build e `git diff --check` aprovados; 15 testes HTTP/SSR e 8 de calendário aprovados.
- Chromium local com API sintética: aceite, pedido de encerramento sem encerramento imediato, encerramento profissional, histórico preservado e ausência de botão de repetição; foco no retorno da operação. Sem overflow global a 1440×900 e 390×844; console sem erros. Não prova persistência/autorização real da API, verificadas separadamente pelos testes backend. Não foi auditoria completa de acessibilidade.

Autoavaliação do incremento: precisão 4/5 (testes reais aprovados, mas QA de navegador usa mock); completude 4/5 (fluxo aprovado entregue, sem cobertura visual de todos os estados de falha); clareza 4/5 (limites explícitos, documentação histórica ainda extensa); acionabilidade 4/5 (comando de migração documentado, aplicação manual pendente); concisão 4/5 (componente concentra formulários e listagem). Média 4,0/5. Melhorias prioritárias: QA integrado com backend isolado e cobertura visual de erros/retirada. Avaliação limitada ao primeiro vínculo, não à prontidão clínica da plataforma.
