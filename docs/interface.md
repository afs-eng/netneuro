# Interface pública — referência V5

## Direção e escopo

A revisão anterior em verde/sálvia foi rejeitada pelo usuário. Esta implementação adota a composição de `aux/netneuro-v5.html`, cuja leitura foi autorizada especificamente: roxo/lavanda, abertura em duas colunas, faixa de busca separada, temas, etapas, convite profissional, dúvidas e rodapé escuro. O arquivo de referência não foi alterado e nenhum outro material de `aux/` foi necessário.

- `/`: apresentação e busca; não mistura todos os resultados com a página de abertura.
- `/psicologas`: catálogo SSR com apresentação à esquerda e cartão independente de agenda à direita; empilhamento no celular.
- `/psicologas/{id}`: apresentação, especialidade/abordagem, agenda lateral e atalho fixo **Ver agenda** no celular.
- `/conta` e `/profissional`: preservam os formulários existentes e recebem os tokens e navegação compartilhados.
- `/demonstracao`: preservado, isolado do site real por `.prototype-scope`.

Fotos externas não estavam disponíveis na inspeção do modelo. As duas cenas são SVGs locais em `frontend/public/images/`, sem dependências, chamadas de imagem externas ou retratos que possam ser confundidos com profissionais cadastradas. A tipografia é de sistema. Portanto, esta é uma adaptação da composição, não uma reprodução fotográfica idêntica.

## Contrato funcional

- Somente profissionais publicadas pela API aparecem no catálogo. Não há fallback fictício.
- Busca e filtro por especialidade preservam o contrato existente; links antigos com parâmetros na raiz continuam válidos.
- O calendário consulta um mês por vez, limitado a 31 dias por chamada e ao horizonte de hoje até 90 dias adiante. Datas civis e horários são exibidos em Brasília.
- A primeira consulta é renderizada no servidor. Trocas de mês são feitas pelo proxy `/api/*`, sem cookies ou credenciais; cada calendário tem estado independente.
- Selecionar uma data somente mostra os horários calculados pela API. Não há botão de reserva ou pagamento.
- Durante carregamento e após falha, horários anteriores ficam ocultos. Uma falha não é tratada como agenda vazia. **Tentar novamente** repete o mês solicitado, não o anterior.
- Mudanças de mês cancelam requisições anteriores; desmontar o calendário também cancela a requisição. As respostas não são persistidas no navegador.
- A consulta por data no perfil continua disponível por formulário GET, inclusive sem JavaScript. A navegação mensal interativa requer JavaScript.
- Agendamento, pagamento, WhatsApp e videochamada permanecem pendentes. Não foram adicionados campos de serviços, avaliações ou biografias do modelo.

## Verificação em 04/12/2026

Comandos na raiz: `npm run lint`, `npm run typecheck`, `npm run build`, `npm run test:public` e `git diff --check`. Os resultados finais são registrados na entrega; a suíte HTTP/SSR contém 11 regressões com API sintética local, sem banco ou contas reais.

Exploração com Chromium/Playwright em `127.0.0.1`, frontend temporário e API inteiramente sintética:

- Inicial, catálogo e perfil sem overflow horizontal em 320, 390, 768 e 1440 px.
- Ilustrações locais carregadas; capturas da inicial e catálogo desktop e do perfil e inicial mobile.
- Mês seguinte da primeira profissional alterou somente sua própria agenda; a segunda permaneceu no mês original.
- Falha de consulta simulada no navegador ocultou os horários anteriores e desabilitou os dias; ao restaurar a fixture, **Tentar novamente** carregou o mês que havia falhado.
- Busca por especialidade submetida até o estado sem resultados, preservando o filtro na URL.
- Menu móvel aberto e fechado por Escape com retorno de foco ao summary.
- Atalho fixo **Ver agenda** posicionou a agenda abaixo do cabeçalho fixo.

Capturas ficam em `.opencode/artifacts/playwright/v5-*.png`, ignoradas pelo Git, com dados exclusivamente fictícios. Nenhum dado de `aux/` foi usado como fixture.

### Limites e aceite

Esta conferência não certifica acessibilidade, segurança ou fidelidade visual integral. Não foram executados axe, leitor de tela, outros motores de navegador ou medição formal de Core Web Vitals. Não existe baseline visual automatizada aprovada: o aceite estético permanece **inconclusivo até revisão do usuário**. Cadastro/login reais, gravação de agenda e autorização Django não foram repetidos nesta revisão de frontend. Não houve implantação, commit ou publicação.

### Autoavaliação

| Eixo | Nota | Evidência e melhoria |
| --- | --- | --- |
| Precisão | 4/5 | Dados reais seguem o contrato da API e estados de falha foram exercitados; falta teste integral entre proxy e Django nesta entrega. |
| Completude | 3/5 | Composição, catálogo e perfil foram adaptados; ilustrações substituem as fotografias do V5. Imagens aprovadas podem aproximar o resultado do modelo. |
| Clareza | 4/5 | Calendário distingue consulta de reserva; o aceite visual ainda depende do usuário. |
| Acionabilidade | 4/5 | Páginas utilizáveis localmente e regressões executáveis; Safari/Firefox e leitor de tela permanecem sem validação. |
| Concisão | 4/5 | Busca, catálogo e calendário compartilhados; marcação extensa da inicial pode ser separada se crescer. |

Média: 3,8/5. Prioridades: colher aceite visual; substituir ilustrações por fotografias aprovadas se desejado; ampliar a validação de acessibilidade e navegadores. A autoavaliação não substitui a opinião do usuário sobre a aparência.
