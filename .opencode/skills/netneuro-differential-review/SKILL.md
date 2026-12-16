---
name: netneuro-differential-review
description: Use para revisão de segurança de diff, commit ou branch, regressões de controles e impacto nos consumidores do código alterado.
license: CC-BY-SA-4.0
---

# Revisão diferencial de segurança

Adaptação modificada de `differential-review`, da Trail of Bits, sob
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
Origem fixada e alterações: `docs/security-skills.md`, na raiz do projeto.
Sem garantia e sem endosso dos autores originais.

## Limites

Leia `AGENTS.md` na raiz e carregue `netneuro-security`. Faça revisão local,
sem correções automáticas, subagentes ou upload de código. Exclua `aux/`,
segredos, dados reais e arquivos gerados antes de ler diffs ou histórico;
não use um diff irrestrito que possa expor esses arquivos.

## Procedimento

1. Confirme a base e o alvo: alterações locais, commit ou comparação entre
   branches. Liste arquivos por nome antes de abrir conteúdo. Inclua arquivos
   não rastreados pertinentes; não confunda mudanças staged com todo o trabalho.
   Se a base for ambígua, pergunte. Registre os commits usados, quando houver.
2. Classifique risco por comportamento, não por quantidade de linhas. Priorize
   autorização por objeto/vínculo, sessão/CSRF, registros clínicos, pagamentos,
   uploads, chamadas externas e retirada de validações. UI e logs também podem
   expor dados; não os considere seguros apenas por serem frontend ou logging.
3. Leia o código anterior e o atual, chamadores e testes dos caminhos críticos.
   Use histórico/blame restrito a arquivos permitidos para entender controles
   removidos e correções anteriores. Registre indisponibilidade do histórico.
4. Trace entradas não confiáveis até a autorização, persistência e resposta.
   Enumere consumidores diretos e indiretos afetados, com caminhos concretos;
   quantidades só podem ser citadas se medidas, com método e limites explícitos.
5. Para cada hipótese, procure controles que a refutem. Descreva ator,
   pré-condições, caminho alcançável e impacto. Separe vulnerabilidade demonstrada,
   hipótese pendente e ausência de testes; falta de teste não prova exploração.
6. Proponha regressões negativas com dados fictícios. Execute apenas testes locais
   dentro do escopo autorizado; concorrência/transações exigem PostgreSQL conforme
   `AGENTS.md`. Uma revisão não autoriza migrações ou alteração de contas.

## Entrega

Relate severidade justificada, arquivo/linha, evidência, cenário, correção sugerida
e teste de regressão. Declare arquivos examinados, omitidos e verificações não
executadas. Se não houver achados, limite a conclusão ao escopo analisado.
Entregue em português; grave relatório apenas no caminho solicitado ou acordado,
sem sobrescrever arquivos existentes. Revisar não autoriza corrigir, commit ou deploy.
