---
name: netneuro-layout
description: Use para criar um layout ou briefing visual da NetNeuro com base nas funcionalidades, jornadas, estados e permissões reais do sistema, ou orientar uma IA de design sem inventar módulos disponíveis.
---

# NetNeuro — briefing de produto para IA de layout

## Missão e escopo

Transforme o produto existente em telas compreensíveis para paciente/responsável,
psicóloga e gestão. Priorize a tarefa de cada público, não um dashboard genérico.
Esta skill orienta layout, wireframes e especificação visual; carregá-la não autoriza
implementar módulos, mudar regras, acessar serviços externos ou publicar.

Leia [o mapa do produto](references/produto.md) antes de propor telas. Ele contém
funcionalidades, rotas, diferenças de estados e limites que precisam aparecer no layout.
Se receber somente esta skill fora do repositório, solicite também esse arquivo;
sem acesso ao código, produza proposta visual e marque o estado técnico como não verificado.

## Preparação obrigatória

1. Leia `AGENTS.md`, `README.md` e o início de `docs/retomada.md`; confira o Git e os
   arquivos das telas solicitadas. Preserve alterações existentes de outros trabalhos.
2. Defina a entrega: público, telas, desktop/celular e wireframe, mockup ou código.
   Se o pedido for apenas layout, entregue proposta, não um novo backend.
3. Compare cada função com sua rota, componente e contrato atuais. Classifique-a:
   **implementada localmente**, **sandbox/homologação**, **em desenvolvimento**,
   **proposta** ou **pendente**. Publicação e testes externos exigem evidência separada.
4. Apresente uma matriz `tela → tarefa → dados permitidos → ações → estados → fonte`.
   Uma tela só entra na navegação funcional se tiver capacidade real correspondente.
   Conceitos futuros ficam em uma seção de proposta, fora do menu operacional.

Documentos têm histórico de incrementos: frases antigas como “pagamentos pendentes”
não apagam o sandbox posterior. Confronte documentação com código e evidência atual;
divergência não autoriza escolher uma política nova. Registre o conflito e peça decisão
se afetar regra ou acesso. Contratos por módulo estão no mapa de referência.

## Direção visual do produto

- **Identidade atual:** roxo/lavanda, superfícies claras, tipografia de sistema,
  contraste legível e tom acolhedor sem promessas de resultado clínico. Consulte
  `frontend/src/app/globals.css` e os componentes atuais para tokens e padrões.
- A orientação antiga verde/sálvia em material local foi superada pela direção V5
  registrada em `docs/interface.md`; preserve roxo/lavanda, salvo redesign explícito.
  Não abra referências em `aux/` sem autorização específica.
- **Site público:** catálogo e busca logo na abertura, perfis e horários em destaque;
  conteúdo institucional abaixo. Evite recolocar um hero que esconda a busca.
- **Portal profissional:** espaço de trabalho discreto, navegação própria, agenda
  com boa área útil. Referência de interação da agenda: Google Agenda, não integração.
- **Paciente:** linguagem simples, próxima ação clara, data/hora, situação da consulta
  e pagamento separados. Histórico acessível sem competir com a ação principal.
- **Gestão:** filas, filtros, totais verificáveis, detalhe e trilha operacional mínima;
  não uma visão clínica global nem indicadores fictícios de receita ou pacientes.
- **Celular:** navegação compacta, cards e formulários empilhados, ações alcançáveis;
  tabelas podem rolar dentro de região identificada sem alargar o documento.

Preserve URLs, parâmetros de busca/seleção, atalhos de conteúdo, sessão e contratos
de dados. Mudança estética não altera o significado de botões nem concede permissões.

## Estados fazem parte do layout

Para cada tela, desenhe o caminho principal e os estados aplicáveis: carregando,
vazio, falha com tentativa novamente, sucesso, processamento, validação por campo,
sessão expirada, perfil de outro público, acesso negado e conflito de versão/horário.
Falha da API não é “nenhum registro”. Em pagamento, falha técnica não prova recusa nem
autoriza criar cobrança de novo. Em salvamento, preserve edição quando recuperável.

Use rótulos dos contratos existentes. Disponibilidade, reserva, pagamento, realização,
vínculo clínico e remuneração são eixos diferentes. Não resuma tudo em um selo “ativo”.
Exiba Brasília nas datas de agenda, conclusão e financeiro; não recalcule slots,
elegibilidade, saldo ou prazos comerciais no layout.

## Privacidade e acessibilidade

- Paciente vê seus próprios dados; profissional vê o escopo autorizado por vínculo;
  responsável não recebe acesso clínico automático ao menor. Gestão não recebe prontuário.
- Mockups usam somente dados sintéticos marcados como exemplo. Nunca use `.env`,
  credenciais, cookies, documentos reais ou material de `aux/`; não envie código
  proprietário ou dados sensíveis para ferramentas externas de design.
- Labels visíveis, erros associados aos campos, foco evidente, teclado, hierarquia
  de títulos e estado também em texto/ícone. Preveja zoom, nomes longos, movimento
  reduzido e confirmação explícita de operações relevantes.
- Prontuário exige contexto do vínculo, autoria, histórico e proteção de texto não
  salvo; melhorias visuais não removem avisos ou tornam original finalizado editável.

## Entrega e critérios de conclusão

Entregue: mapa de navegação do escopo, composição por tela, componentes reutilizáveis,
variações desktop/celular, estados e pendências. Identifique o CTA principal e seu
resultado real em cada tela. Liste suposições e o que depende de contrato/API.

Se for autorizado implementar, use `netneuro-nextjs`, `netneuro-ui`,
`netneuro-experience-architecture`, `netneuro-security` e `netneuro-testing` conforme
o escopo; leia também as instruções locais do frontend. Reutilize a stack e componentes
existentes. Consulte documentação técnica antes de introduzir APIs novas.

Conclua somente após conferir: nenhuma função atual escondida sem justificativa,
nenhuma capacidade futura tratada como pronta, dados por público respeitados e estados
negativos previstos. Para código, execute os checks de `AGENTS.md` e navegador local
desktop/celular com fixtures sintéticas. Para briefing documental, verifique links,
rotas e consistência; não declare testes de aplicação como executados.

## Exemplo de solicitação

> Use netneuro-layout para propor o layout de Minhas consultas do paciente e da
> profissional. Preserve funcionalidades e URLs existentes. Entregue wireframes
> desktop/celular, estados de reserva/pagamento e inventário dos componentes, sem
> implementar nem publicar. Separe propostas futuras das funções disponíveis.
