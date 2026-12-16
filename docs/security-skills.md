# Skills de auditoria de segurança

## Escopo instalado

Quatro adaptações locais em `.opencode/skills/`, sem plugins, scripts dos fornecedores,
dependências novas ou configuração global. São instruções para revisão assistida,
não scanners instalados, auditoria executada ou garantia de segurança/LGPD.
As skills existentes foram preservadas. `netneuro-security` continua sendo a base
de privacidade; `AGENTS.md` mantém os limites de execução e acesso a dados.

## Origem e licenças

Fontes examinadas na configuração, fixadas por commit para revisão futura:

| Adaptação local | Skill de origem | Fonte fixada | Licença |
| --- | --- | --- | --- |
| `netneuro-differential-review` | `differential-review` | [Trail of Bits](https://github.com/trailofbits/skills/blob/c8b882174a4a67ef0ff56ea9eb1f02fd62e764e5/plugins/differential-review/skills/differential-review/SKILL.md) | CC BY-SA 4.0 |
| `netneuro-variant-analysis` | `variant-analysis` | [Trail of Bits](https://github.com/trailofbits/skills/blob/c8b882174a4a67ef0ff56ea9eb1f02fd62e764e5/plugins/variant-analysis/skills/variant-analysis/SKILL.md) | CC BY-SA 4.0 |
| `netneuro-supply-chain-review` | `supply-chain-risk-auditor` | [Trail of Bits](https://github.com/trailofbits/skills/blob/c8b882174a4a67ef0ff56ea9eb1f02fd62e764e5/plugins/supply-chain-risk-auditor/skills/supply-chain-risk-auditor/SKILL.md) | CC BY-SA 4.0 |
| `netneuro-threat-model` | `openai-security-threat-model` | [OpenAI, distribuída por Trail of Bits](https://github.com/trailofbits/skills-curated/blob/6d05be4889017b06fb15069f371afd220daffb62/plugins/openai-security-threat-model/skills/openai-security-threat-model/SKILL.md) | Apache 2.0, conforme LICENSE do plugin |

As três adaptações Trail of Bits são distribuídas sob
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), incluindo suas
modificações. A licença Apache 2.0 da quarta acompanha sua pasta. Essas licenças
identificam os materiais adaptados, sem relicenciar o código da aplicação.
Materiais sem garantia; não há endosso ou auditoria da NetNeuro pelos autores.

Modificações: tradução/redução, IDs próprios, revisão local e relatórios em português;
remoção de delegação automática, comandos específicos de outros agentes, instalação
de ferramentas e obrigação de escrever relatórios sem destino acordado. Não foram
copiados agentes, hooks, workflows, scripts ou referências auxiliares dos plugins.
As adaptações são autocontidas, sem apontar para arquivos auxiliares ausentes.

**Limite específico de dependências:** o original exige coletor/renderizador para
medições. Eles não foram instalados nem executados. A adaptação realiza inventário e
revisão assistida; só pode relatar advisories e métricas efetivamente consultados,
com cobertura e lacunas explícitas. Não equivale ao relatório automatizado original.

## Avaliação dos links fornecidos

Foi feita leitura dos READMEs das coleções e das quatro skills selecionadas,
além do SKILL.md do Easy OpenCode. Isso não é auditoria integral dos repositórios.

| Fonte | Decisão nesta configuração |
| --- | --- |
| [trailofbits/skills](https://github.com/trailofbits/skills) | Três metodologias adaptadas; ferramentas de análise estática não instaladas |
| [trailofbits/skills-curated](https://github.com/trailofbits/skills-curated) | Modelagem de ameaças adaptada; restante do marketplace não instalado |
| [mukul975/anthropic-cybersecurity-skills](https://github.com/mukul975/anthropic-cybersecurity-skills) | Não instalado em massa: biblioteca comunitária, não afiliada à Anthropic, com conteúdo ofensivo/dual-use fora do escopo |
| [Easy OpenCode security-review](https://github.com/shutu-ai/easy_opencode/blob/main/skills/security-review/SKILL.md) | Não duplicado: sobreposição com `netneuro-security`; contém exemplos de outras stacks e comandos de atualização automática que não serão adotados |
| [snyk/studio-mcp](https://github.com/snyk/studio-mcp) | README consultado; MCP não instalado/configurado, nenhuma autenticação ou varredura executada |
| [snyk/agent-scan](https://github.com/snyk/agent-scan) | README consultado; CLI não instalado/executado |

O README do Agent Scan documenta envio de conteúdo das skills e informações dos
componentes para a API de análise, além de execução de servidores stdio/conexões
remotas para obter descrições. Redação de segredos pelo fornecedor não substitui
autorização. O README do Studio MCP também alerta que SCA pode executar ferramentas
do ecossistema. Não foi presumido que qualquer scanner é exclusivamente local.

Para adicionar essas ferramentas, obter autorização separada com versão fixada,
arquivos permitidos, destino e dados transmitidos, autenticação feita pelo operador,
limites de execução e revisão da configuração. Não usar descoberta de toda a máquina
ou flags que ignorem consentimento como padrão. Esta instalação não concede isso.

## Uso

```text
Use @netneuro-differential-review para revisar as alterações locais de autenticação, sem corrigir arquivos.
Use @netneuro-variant-analysis para procurar variantes da falha já identificada em <arquivo:linha>.
Use @netneuro-supply-chain-review para inventariar dependências npm/PyPI, sem consultas externas.
Use @netneuro-threat-model para modelar as ameaças do módulo indicado, sem implementar controles.
```

Skills são descobertas pelo diretório do projeto, sem novas entradas em `opencode.json`.
Se a sessão não as listar, reabra a sessão no projeto e peça pelo ID exato.
Validação estrutural local: `python3 .opencode/scripts/check_setup.py`.
Ela não executa auditorias, não prova descoberta pelo runtime nem eficácia das skills.
Atualizações devem repetir a leitura da origem e a comparação das adaptações;
não há sincronização automática com `main` dos fornecedores.

## Verificação desta configuração

- `python3 .opencode/scripts/check_setup.py`: aprovado, 13 skills e 3 MCPs existentes.
- `uv run ruff check ../.opencode/scripts/check_setup.py`, em `backend/`: aprovado.
- `git diff --check`: aprovado.
- As quatro novas skills foram carregadas por ID nesta sessão, confirmando descoberta
  e leitura pelo OpenCode. Carregamento não executou seus procedimentos de auditoria.
- Frontend/API não foram alterados por esta configuração; suas suítes não foram
  reexecutadas. Nenhuma varredura de código/dependências ou análise Snyk foi executada.

Autoavaliação (1–5): precisão 4 (estrutura/carregamento verificados, eficácia não
medida); completude 4 (skills configuradas, coletores deliberadamente ausentes);
clareza 4 (limites explícitos, documentação de origem extensa); ação 4 (exemplos
prontos, SCA automatizada exige etapa autorizada); concisão 4 (quatro workflows
separados, com guardrails repetidos para leitura independente). Média 4,0.
Melhorias prioritárias: avaliar os workflows com casos sintéticos; se solicitado,
revisar um scanner e seu fluxo de dados antes de integrar. Esta avaliação se limita
à configuração entregue, não à segurança da aplicação; o aceite do usuário segue pendente.
