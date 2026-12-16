---
name: netneuro-threat-model
description: Use quando solicitado modelar ameaças, fronteiras de confiança ou caminhos de abuso de um módulo; não substitui revisão de código ou auditoria de dependências.
license: Apache-2.0
---

# Modelagem de ameaças

Adaptação modificada de `openai-security-threat-model`, originalmente da OpenAI,
distribuída por Trail of Bits em `skills-curated`. Traduzida e reduzida para os
limites da NetNeuro; não é uma instalação integral do plugin original.
Origem fixada: `docs/security-skills.md`, na raiz do projeto.
Licença: [Apache 2.0](LICENSE). Sem garantia ou endosso dos autores originais.

## Procedimento

1. Leia `AGENTS.md` na raiz e carregue `netneuro-security`. Confirme módulo,
   ambiente e superfícies no escopo. Trabalhe com código permitido e dados
   fictícios, sem abrir segredos ou `aux/`, enviar código a terceiros ou delegar.
2. Identifique componentes, armazenamento, atores e entradas com referência aos
   arquivos atuais. Separe implementação, protótipo e integração pendente,
   assim como runtime, CI, desenvolvimento e exemplos.
3. Mapeie fronteiras concretas: navegador/API, API/banco, worker/fila e serviços
   externos que realmente existam. Para cada aresta, registre dados, autenticação,
   autorização, validação e controles de transporte comprovados pelo código.
4. Liste ativos e capacidades realistas dos atacantes, inclusive o que não podem
   fazer. Distinga dados públicos, conta, financeiro e clínico; privilégio
   administrativo não comprova acesso legítimo a prontuário.
5. Descreva poucos caminhos de abuso prioritários: ator, entrada, fronteira,
   pré-condições, ativo afetado e consequência. Justifique probabilidade e impacto
   qualitativamente, considerando controles existentes com evidência.
6. Antes de fechar a classificação, peça confirmação de até três hipóteses que
   mudem materialmente o risco, como exposição pública e ambiente analisado.
   Aguarde resposta. Se o usuário dispensar a validação ou não souber responder,
   mantenha essas hipóteses e recomendações explicitamente condicionais.
7. Relacione mitigação proposta, componente responsável e teste negativo. Mantenha
   controles implementados separados das recomendações. Não implemente controles,
   ataque serviços externos ou altere permissões como parte da modelagem.

## Entrega

Informe escopo/exclusões, evidência arquitetural, ativos, fronteiras, capacidades,
ameaças priorizadas, controles existentes, mitigações e questões abertas.
Confira que cada entrada/fronteira identificada foi analisada ou explicitamente
excluída. Registre limitações e ambiente; não declare segurança ou conformidade.
Grave relatório somente no destino acordado, preservando arquivos existentes.
