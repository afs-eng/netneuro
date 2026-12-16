---
name: netneuro-supply-chain-review
description: Use para auditoria de dependências npm/PyPI, versões resolvidas em lockfiles, avisos de vulnerabilidade e riscos de instalação ou manutenção.
license: CC-BY-SA-4.0
---

# Revisão de dependências

Adaptação modificada de `supply-chain-risk-auditor`, da Trail of Bits, sob
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
Origem fixada e alterações: `docs/security-skills.md`, na raiz do projeto.
Sem garantia e sem endosso dos autores originais.

**Escopo reduzido:** revisão assistida de manifestos e lockfiles npm/PyPI.
O coletor, o renderizador e as medições automáticas originais não foram instalados.
Não apresente esta adaptação como execução do auditor original nem como SCA completa.

## Limites

Leia `AGENTS.md` na raiz e carregue `netneuro-security`. Não instale, importe,
compile ou execute dependências para inspecioná-las. Não rode scripts de ciclo
de instalação, correções automáticas, subagentes ou scanners por carregar a skill.
Não leia `.env`, `aux/`, credenciais de registries ou diretórios de dados reais.

## Procedimento

1. Localize manifestos e lockfiles permitidos no projeto, incluindo workspaces.
   Registre caminho, ecossistema e revisão analisada. Separe dependências diretas,
   transitivas, de produção e de desenvolvimento; descreva ambiguidades.
2. Extraia versões efetivamente resolvidas, origem e integridade quando presentes.
   Diferencie faixa declarada de versão resolvida e registre múltiplas versões.
   Dependências Git, caminhos locais e registries privados exigem análise própria;
   não transmita suas URLs ou nomes a serviços externos.
3. Examine alterações de lockfile, scripts declarados nos manifestos e referências
   mutáveis. Sem os metadados dos pacotes transitivos, marque seus scripts como
   não avaliados; não infira ausência de scripts a partir do lockfile sozinho.
4. Antes de consultar advisories ou registries, apresente destino e dados enviados
   e obtenha autorização específica. Envie somente nome público/versão aprovados,
   nunca o manifesto inteiro, árvore privada, código ou credenciais. Consulte docs
   atuais antes de propor comandos de scanners; autorização para instalar skills
   não autoriza executar `npm audit`, Snyk ou outro serviço de auditoria.
5. Para cada advisory consultado, registre fonte, data, identificador, intervalo
   afetado e correspondência com a versão resolvida. Separe presença de versão
   vulnerável de explorabilidade no projeto; esta exige evidência do caminho usado.
6. Sobre manutenção e concentração de publicadores, cite apenas medições verificadas.
   Contribuidores Git não equivalem a quem pode publicar um pacote. Dados ausentes,
   falta de rede e falha de ferramenta são 'não avaliados', não risco comprovado
   nem resultado limpo. Não estime números, abandono ou CVEs pela memória.

## Entrega

Inclua cobertura por ecossistema e tipo: quantos pacotes/versões identificados,
consultados, sinalizados e não avaliados, apenas se contados. Para cada achado,
informe pacote/versão, evidência, impacto, ação proposta e custo de atualização.
Declare consultas externas não realizadas e limitações transitivas.
Recomende atualização pontual com testes e lockfile revisado, sem alterar arquivos
ou executar `audit fix`/atualizações em massa. Sem advisories consultados, a conclusão
é inventário/revisão local, não 'sem vulnerabilidades'.
