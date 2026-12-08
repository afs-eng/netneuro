# Separação das jornadas — paciente e profissional

Direção confirmada pelo usuário em 07/12/2026: divulgação/busca e contratação ficam na jornada do paciente; a profissional tem um ambiente de trabalho próprio para tudo relacionado ao atendimento. Não são papéis intercambiáveis nem um seletor de áreas.

## Organização do produto

Atualização em 08/12/2026: a página inicial `/` passa a abrir com o catálogo existente, busca por nome/abordagem, filtro por especialidade, perfis e calendários. Não exige clicar em outra página ou pesquisar antes de ver as profissionais publicadas. Temas, apresentação e dúvidas ficam abaixo. Filtros/paginação preservam a raiz e os parâmetros; `/psicologas` continua disponível. O banner ilustrado grande foi retirado da abertura por solicitação do usuário, mantendo roxo/lavanda e as áreas privadas separadas. Sem alteração das regras de aprovação, contratos da API, dados ou disponibilidade de reservas.

Verificação desse incremento: lint, typecheck, build, 18 testes SSR/HTTP, 8 de calendário e 3 de configuração de deploy aprovados. Chromium com API exclusivamente sintética local: 1440×900 e 390×844, busca/limpeza de filtros na raiz, catálogo antes do conteúdo institucional, primeiro card dentro da viewport e sem overflow horizontal global; filtros rápidos têm rolagem horizontal no celular. Atalho de conteúdo e foco por teclado conferidos, sem erros de console na navegação final. Não prova operação do ambiente publicado nem aprovação de perfis reais. Sem alteração no backend ou deploy executado.

| Ambiente | Público e finalidade | Situação |
| --- | --- | --- |
| Site público (`/`, `/psicologas`, `/psicologas/{id}`) | Divulgação de profissionais, busca, perfil e horários; destino da jornada: escolher, agendar e pagar | Catálogo/perfis/horários implementados; reserva e pagamento pendentes |
| Conta do paciente/responsável (`/conta`) | Dados da própria conta, menores, futuras consultas, pagamentos e documentos disponibilizados | Conta e cadastro inicial de menores implementados; demais fluxos pendentes |
| Portal profissional (`/profissional`) | Agenda, pacientes vinculados, atendimento, prontuário, documentos, perfil e repasses | Perfil e disponibilidade implementados; módulos assistenciais e financeiro pendentes |

A profissional deve acessar apenas pacientes vinculados e os dados necessários ao cuidado, com autorização no backend. Esta direção **não** autoriza listar todos os pacientes cadastrados. O primeiro vínculo adulto está implementado conforme `care-relationships.md`: paciente solicita e profissional aceita/encerra. Cadastro do menor pelo responsável não cria vínculo com qualquer profissional.

Incremento posterior: `/conta/acompanhamentos` e `/profissional/pacientes` agora apresentam solicitações, vínculos e histórico administrativo reais por API autenticada. Os relatos de verificações anteriores abaixo descrevem seus respectivos incrementos, não o estado final; ver `care-relationships.md` para contrato e verificação atual. Prontuário, consultas e financeiro continuam pendentes.

Incremento seguinte de rascunhos: `/profissional/pacientes/{vinculo_id}/prontuario` possui identificação contextual, lista de rascunhos, anamnese/evolução e salvamento versionado via API privada. Somente desenvolvimento, profissionais autorizadas e pacientes adultos; menores e módulos de finalização/documentos continuam bloqueados. Detalhes e evidências em `clinical-record.md`. Entrada/saída dessa página usa navegação nativa para isolar o formulário e suportar avisos de texto não salvo; demais páginas preservam navegação existente.

Atualização posterior: o núcleo adulto agora também permite finalização interna explícita e adendos justificados. O original é exibido somente para leitura, com identificação preservada e datas separadas; os adendos aparecem em ordem de lançamento com paginação. Vínculo encerrado mantém todo o histórico próprio somente para consulta. Documentos, assinatura, menores autorizados e uso real continuam pendentes; ver contrato atual em `clinical-record.md`.

## Alteração entregue nesta etapa

- `/profissional` tem moldura, cabeçalho e rodapé próprios; não reutiliza menus de busca/marketing ou rodapé do paciente.
- Marca do portal leva ao próprio portal; um link explícito permite sair para o site público.
- Formulários identificam o destino: acesso do paciente versus portal profissional. Não há atalhos de troca de público dentro desses formulários.
- Site público preserva a divulgação e o acesso “Sou psicóloga”, como entrada intencional para o portal; “Área do paciente” substitui o “Entrar” genérico no cabeçalho desktop.
- Agenda existente permanece íntegra. Não há menus clínicos vazios, consultas falsas ou acesso a pacientes como efeito colateral desta mudança.

Separação de interface não substitui autorização, não cria outra stack, outro banco ou outro sistema de sessão. Regras, dados e permissões continuam no backend existente. Nada foi alterado nos contratos da API ou nas contas nesta etapa.

## Contrato visual e estados

Referência local: o site V5 existente é uma vitrine; o calendário profissional existente é uma ferramenta de trabalho. Por isso o portal usa moldura discreta, fundo neutro e identifica o contexto antes do formulário/calendário, sem navegação promocional. Preservar cores semânticas, foco, acesso por teclado e largura disponível da agenda. Alvos: desktop 1440×900 e celular 390×844.

Estados a conferir no portal: carregamento da sessão; formulário sem sessão; conta de outro público com retorno seguro; falha de sessão/API com recarga; perfil disponível com agenda vazia; perfil disponível com falha parcial da agenda. O sucesso nesta etapa é carregar o espaço profissional, não realizar consulta ou pagamento.

## Sequência funcional restante

### Incremento de páginas próprias — 07/12/2026

- `/profissional` passa a ser visão geral, com atalhos reais, situação e limites da versão; não monta todos os editores na entrada.
- `/profissional/agenda`: disponibilidade e preferências de duração/intervalo existentes.
- `/profissional/perfil`: visualização e edição do perfil existente.
- `/profissional/cadastro`: situação administrativa e publicação existentes.
- Navegação profissional lateral no desktop e flexível no celular, somente após sessão do público correto; item atual marcado com `aria-current`.
- `/conta` mantém visão inicial, busca e navegação da conta; `/conta/menores` reúne cadastro e pendências familiares existentes. O formulário não é montado na página inicial.
- URLs novas verificam sessão e público pelo mesmo componente existente, sem alterar contratos de API. A autorização de dados continua no backend; não foi criado acesso clínico.

Skills adaptadas e instaladas: `netneuro-experience-architecture` e `netneuro-intelligent-clinical-record`. O contrato do prontuário está em `clinical-record.md`, sem endpoints, editor clínico, IA ou emissão de documentos implementados.

Verificação deste incremento: lint, typecheck, build, 14 testes HTTP/SSR e 8 de calendário aprovados. Chromium local com API exclusivamente sintética: navegação da visão geral à agenda/perfil/cadastro, abrir/cancelar edição do perfil, conta de responsável no portal, rota anônima, início da conta separado do formulário e navegação até menores. Dimensões 1440×900 e 390×844, sem overflow global nas telas verificadas; atalho de conteúdo recebeu foco por Tab. Console da jornada na origem sintética sem erros. Esse QA não prova autorização do backend nem persistência das mutações; backend inalterado e suíte não reexecutada. Guias locais solicitados em `node_modules/next/dist/docs/` não estavam disponíveis (pacote resolvido na raiz); Context7 foi consultado para navegação/rotas.

1. Consolidar vínculo profissional–paciente e autorização por objeto, incluindo responsabilidade/autorizações para menores.
2. Reserva real com prevenção de sobreposição, expiração e políticas aprovadas; confirmar depois do pagamento verificado.
3. Agenda de consultas e lista de pacientes vinculados da profissional, sem expor outras famílias.
4. Atendimento, prontuário, evoluções e documentos com acesso/autoria/histórico próprios.
5. Pagamentos, conciliação e repasse mensal conforme regras confirmadas; dependem de contratos e políticas ainda pendentes.

Não antecipar todos esses módulos como abas vazias. A separação estrutural entregue não significa que o ciclo de consulta esteja pronto.

## Verificação desta entrega

Lint, typecheck e build aprovados; 12 testes HTTP/SSR públicos e 8 testes da agenda aprovados. Novo teste protege a ausência dos menus/rodapé de pacientes no portal. QA Chromium em 1440×900 e 390×844 com API fictícia local: login sem sessão, carregamento, perfil/agenda vazia, navegação interna, conta de paciente no portal, falha total, falha parcial e recuperação. Sem overflow horizontal do documento; Tab/atalho de conteúdo/foco visível e modo de movimento reduzido conferidos. Evidências locais ignoradas pelo Git em `.opencode/artifacts/playwright/portal-evidence.json`; seu verificador aprovou a estrutura do registro, não certifica acessibilidade ou segurança.

Esta etapa não alterou o backend nem reexecutou sua suíte; o mock de navegador não prova autorização real. Não houve nova migração, commit, publicação ou integração externa. Serviços temporários de QA foram encerrados sem encerrar o servidor de desenvolvimento preexistente.
