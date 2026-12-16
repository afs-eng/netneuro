---
name: netneuro-variant-analysis
description: Use após identificar um defeito concreto para buscar outras ocorrências da mesma causa raiz e separar variantes de falsos positivos.
license: CC-BY-SA-4.0
---

# Busca de variantes

Adaptação modificada de `variant-analysis`, da Trail of Bits, sob
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
Origem fixada e alterações: `docs/security-skills.md`, na raiz do projeto.
Sem garantia e sem endosso dos autores originais.

## Entrada e limites

Exija uma ocorrência conhecida ou padrão defeituoso concreto. Sem isso,
use `netneuro-security` ou `netneuro-differential-review` para descoberta inicial.
Leia `AGENTS.md` na raiz e carregue `netneuro-security`. Busque somente em fontes
e testes permitidos; exclua `aux/`, segredos, dados reais e arquivos gerados.
Trabalhe localmente, sem subagentes, scanners externos ou correções automáticas.

## Procedimento

1. Expresse a causa raiz como uma invariante violada, não como nome de função.
   Registre entrada controlável, controle ausente, operação sensível e impacto.
   Exemplo de hipótese: obter objeto por ID sem restringir ao participante autorizado.
2. Crie uma busca exata que encontre a ocorrência conhecida. Se não encontrar,
   investigue a calibração antes de generalizar; zero resultados não prova ausência.
3. Generalize um elemento por vez: nomes, APIs equivalentes, outros endpoints,
   tarefas e tipos de dados. Leia todos os resultados de cada expansão e registre
   o padrão e o conjunto pesquisado. Se mais da metade for ruído, refine a busca
   antes de ampliar novamente. Não restrinja a busca ao módulo original.
4. Classifique cada candidato como confirmado, descartado com controle concreto
   ou pendente de evidência. Verifique autorização no backend, alcance real,
   limites, valores vazios/nulos e concorrência conforme o defeito. Sem executar
   um teste, não descreva a hipótese como reproduzida.
5. Proponha teste negativo ou regra de regressão para a família confirmada.
   Uso de Semgrep/CodeQL exige revisão separada da ferramenta e das regras,
   documentação atual e autorização antes de instalação ou execução.

## Entrega

Informe a ocorrência de origem, causa raiz, buscas realizadas, arquivos cobertos,
variantes com arquivo/linha, descartes fundamentados e lacunas. Diferencie ausência
de candidatos de ausência de vulnerabilidades. Correção e inclusão de regras no CI
dependem de pedido próprio; esta skill não instala os workflows paralelos originais.
