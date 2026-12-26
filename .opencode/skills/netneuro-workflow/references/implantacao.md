# Implantação incremental do processo

Leia somente no modo `implantar`. Caminhos abaixo são da raiz do projeto.
A instalação da skill/comando não autoriza implementar estas oito frentes.
Inventarie o existente, proponha o delta e aplique apenas o escopo aprovado.

| Frente | Reutilizar primeiro | Incremento possível mediante escopo aprovado |
| --- | --- | --- |
| Contexto e memória | `AGENTS.md`, `README.md`, `docs/retomada.md`, `docs/architecture.md`, `GLOSSARY.md` | Corrigir referências pontuais; não criar um mapa paralelo em `docs/engenharia/`. |
| Especificação/testes | Contrato do módulo em `docs/` e testes atuais | Acrescentar critérios e regressões; evitar especificações duplicadas. |
| Orquestração | Tabela da skill e execução sequencial | Descrever responsabilidades; agentes novos/delegação exigem pedido explícito. |
| Ferramentas/autonomia | `docs/ai-tooling.md` e `.opencode/scripts/check_setup.py` | Checagem focada manual; preservar permissões, MCPs e hooks do usuário. |
| Avaliação | `scripts/avaliar.py`, `scripts/exemplo.csv`, `scripts/test_avaliar.py` desta skill | Tarefas sintéticas aprovadas por categoria; não confundir resumo com benchmark executado. |
| Qualidade/segurança | Comandos de `AGENTS.md`, skills e testes locais | Cobrir lacunas comprovadas sem introduzir scanner/serviço externo automaticamente. |
| CI/revisão/entrega | Scripts atuais e configuração de publicação existente | CI somente com pedido próprio, dependências travadas, leitura mínima e testes isolados, separada de deploy. |
| Operação/triagem | Contratos operacionais em `docs/` e modo `triar` na resposta | Automação de coleta/deduplicação apenas em incremento aprovado com fixtures sintéticas e testes. |

Na segunda execução, compare arquivos e estado antes de propor novas mudanças.
Sem delta, informe que o escopo já está instalado e encerre. Documentação não é
implementação de coletor, CI, autorização ou integração remota. Informe evidência,
bloqueio e próximo passo para cada frente solicitada, sem declarar as demais prontas.
