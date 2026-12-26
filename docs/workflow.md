# Workflow NetNeuro no OpenCode

Instalação local adaptada do pacote indicado em
`aux/netneuro-workflow-opencode`, cujo original foi preservado. A versão ativa
está em `.opencode/skills/netneuro-workflow/` e o comando em
`.opencode/commands/netneuro.md`. Não copiar novamente a referência sobre a versão
adaptada. Não há dependências adicionais, alteração global ou IA no atendimento.

## Uso diário

Na raiz do projeto, use:

```text
/netneuro
/netneuro diagnosticar reservas e pagamento Pix
/netneuro implementar <resultado esperado e limites do incremento>
/netneuro revisar alterações locais de agenda e autorização por objeto
/netneuro triar serviço agenda, código RESERVA_CONFLITO, versão v2, 12 ocorrências em 24 horas
```

Sem argumentos, apenas diagnóstico **sem escrita ou execução de testes**. Revisão
não corrige o produto e triagem produz rascunho na resposta, sem criar issue.
Implementação segue critérios → regressão → alteração mínima → verificação →
autorrevisão/documentação. Regras e decisões abertas continuam em `AGENTS.md` e
nos contratos de cada módulo, confrontadas com os arquivos atuais.

`/netneuro implantar` não significa deploy: inventaria o processo já instalado e
propõe o que falta. Para modificá-lo, informe o escopo, por exemplo
`/netneuro implantar somente um modelo de critérios de aceite`. CI, hooks,
coletores, agentes ou os oito módulos do pacote não são criados automaticamente.
As oito frentes continuam como referência sob demanda, não um plano de execução
autorizado. Subagentes exigem pedido explícito; comando não fixa agente/modelo.

## Correções em relação ao pacote

- Roteamento usa `netneuro-payments` e as demais skills instaladas.
- Removida a hipótese de assinatura SaaS/recebimento profissional; preservados
  recebimento pela plataforma, repasse mensal e integrações Sandbox existentes.
- Documentação de continuidade existente é reutilizada, sem mapas concorrentes.
- Instalação deixa de ordenar construção automática de CI, agentes e triagem.
- Guardrails explicitam `aux/`, dados sensíveis, delegação e push com deploy.
- Links e comando seguem a documentação OpenCode V2; `subagent: false` mantém a
  execução na sessão atual. Não há interpolação shell dos argumentos.
- Avaliador mantém métricas do exemplo, ganha testes e erro de CLI sanitizado.

## Verificação local

Na raiz, com Python 3.9+ e somente biblioteca padrão:

```sh
python3 -B .opencode/scripts/check_setup.py
python3 -B -m unittest discover -s .opencode/skills/netneuro-workflow/scripts -p 'test_*.py'
python3 -B .opencode/skills/netneuro-workflow/scripts/avaliar.py .opencode/skills/netneuro-workflow/scripts/exemplo.csv
git diff --check
```

`check_setup.py` valida estrutura, referências e invariantes locais, não o schema
completo nem o comportamento do modelo. Testes usam casos inteiramente fictícios.
Não substituem os comandos de frontend/backend de `AGENTS.md` quando o produto
for alterado. Instalação documental não exige build ou banco do produto.

### Avaliador opcional

O CSV exige as colunas na ordem do exemplo, uma linha por caso na primeira
tentativa (`tentativa=1`), resultado `ok`, `falha` ou `incompleta`, retrabalho e
segundos inteiros não negativos, `critica=1` para falha crítica pendente.
Categoria, versão, agente e caso devem ser códigos técnicos sem dados pessoais.
O validador restringe formato, **não anonimiza**: um nome ou identificador real
ainda pode caber na sintaxe. Use apenas dados sintéticos ou já anonimizados.

O exemplo retorna 66,67% de acerto para `ficticio-a` e bloqueio crítico para
`ficticio-b`. Não são avaliações de modelos reais. `mesmos_casos` só identifica
igualdade de conjuntos entre agentes da mesma categoria/versão; não prova amostra
suficiente, qualidade do critério ou equivalência das condições. Sem ranking,
chamada a modelos, concessão de permissão, persistência ou acesso à rede.

## Descoberta e limites

OpenCode V2 descobre a skill e o comando nos diretórios acima. Confira `/netneuro`
na interface. Se não aparecer, confirme raiz/permissões e abra nova sessão; como
alternativa peça “Carregue netneuro-workflow e execute diagnosticar”. A leitura
direta do `SKILL.md` é alternativa apenas se permitida. Validação estática não
comprova que sua sessão recarregou os arquivos nem que o agente obedecerá ao fluxo.

Para remover, revise e retire somente os arquivos da extensão e suas referências
em `AGENTS.md`, `docs/ai-tooling.md` e `check_setup.py`; preserve alterações
posteriores e arquivos do produto. Não use reset/limpeza global.

## Evidência desta adaptação — 26/12/2026

- `check_setup.py`: aprovado, reconhecendo 14 skills e os guardrails locais.
- `unittest discover` indicado acima: sete testes aprovados, incluindo CLI,
  erro sanitizado, entradas inválidas e separação dos conjuntos comparáveis.
- Execução do CSV de exemplo: métricas fictícias esperadas confirmadas.
- `git diff --check`: aprovado; skill carregada pela ferramenta real do OpenCode.
- Testes escritos antes do avaliador inicialmente falharam por módulo ausente;
  após instalação, passaram. Isso verifica a instalação, não reproduz um defeito
  do sistema clínico ou financeiro.
- Sem build/testes do produto: frontend/backend não foram alterados nesta tarefa.
  Exibição/execução do slash command na TUI ainda não observada.

Autoavaliação da entrega, não certificação do sistema:

| Eixo | Nota / 5 | Evidência e limite |
| --- | --- | --- |
| Precisão | 4 | Documentação V2 e carregamento real conferidos; comando na TUI pendente. |
| Completude | 4 | Pacote adaptado e testes locais passando; falta o aceite do comando na interface. |
| Clareza | 4 | Modos e critérios explícitos; a referência às oito frentes ainda exige leitura separada. |
| Ação | 4 | Comandos e guia disponíveis; operador precisa conferir `/netneuro` na sua interface. |
| Concisão | 4 | Implantação detalhada fica sob demanda; guardrails repetem alguns limites por segurança. |

Média: 4,0/5. Melhoria prioritária: confirmar `/netneuro diagnosticar` na TUI sem
alterações ao projeto. A avaliação depende desse aceite do usuário; não presume
que ele já concordou nem comprova obediência futura do agente.

Referências oficiais consultadas:
- https://opencode.ai/v2/docs/commands
- https://opencode.ai/v2/docs/skills
