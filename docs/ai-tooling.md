# IA no desenvolvimento da NetNeuro

## Escopo

Configuração local para OpenCode V2, sem alterar modelos, provedores, chaves ou configuração global. Não adiciona IA ao atendimento clínico e não autoriza envio de dados de pacientes a serviços externos.

- `AGENTS.md`: arquitetura, regras comerciais, segurança e comandos de verificação.
- `.opencode/skills/*/SKILL.md`: workflows especializados, adaptados a este projeto e carregados sob demanda.
- `opencode.json`: MCPs e permissões locais.
- `.opencode/playwright.json`: navegador isolado e preferências de teste.

Não foram instalados pacotes externos, plugins ou agentes autônomos. A skill de CRP foi adaptada de material local indicado pelo usuário. Skills são instruções, não modelos adicionais, certificações ou garantias de qualidade.

## Skills disponíveis

| ID | Quando usar |
| --- | --- |
| `netneuro-workflow` | `/netneuro`: diagnóstico, processo local, incremento, revisão e triagem; [guia de uso](workflow.md) |
| `netneuro-django-api` | Django, DRF, modelos, permissões e PostgreSQL |
| `netneuro-nextjs` | Next.js, React, TypeScript e integração com a API |
| `netneuro-ui` | Tailwind 4, shadcn, Radix e acessibilidade |
| `netneuro-layout` | Briefing para IA de layout: funcionalidades, telas, jornadas, estados, identidade e limites por público |
| `netneuro-testing` | Testes da API e exploração pelo navegador |
| `netneuro-security` | Autenticação, arquivos, privacidade e dados clínicos |
| `netneuro-payments` | Recebimentos, webhooks, notas e repasses |
| `netneuro-crp-verification` | Descoberta de API oficial, revisão manual de CRP, identidade e histórico de verificações |
| `netneuro-experience-architecture` | Separação das jornadas e navegação |
| `netneuro-intelligent-clinical-record` | Prontuário longitudinal, autoria e histórico |
| `netneuro-differential-review` | Segurança de diffs/commits e impacto nos consumidores |
| `netneuro-variant-analysis` | Variantes de uma causa raiz conhecida |
| `netneuro-supply-chain-review` | Manifestos/lockfiles npm/PyPI e advisories autorizados |
| `netneuro-threat-model` | Fronteiras de confiança e caminhos de abuso |

As quatro skills de auditoria são **adaptações locais**, não instalações integrais
dos plugins. Fontes fixadas, licenças, limitações e avaliação dos seis links
fornecidos estão em [Skills de segurança](security-skills.md). Não instalam scanners,
executam correções ou autorizam transmissão externa. Snyk Studio MCP e Agent Scan
continuam não instalados; `opencode.json` não foi alterado nesta configuração.

### Verificação de CRP

A skill `netneuro-crp-verification` foi adaptada do arquivo indicado pelo usuário em `aux/netneuro-crp-verification-opencode/`, preservado sem alterações. A instalação ativa está em `.opencode/skills/netneuro-crp-verification/`, com guia de implementação em `references/implementation.md`.

Utilidade: evita confundir estatísticas com consulta individual, separa registro/identidade/aprovação e orienta revisão manual, evidências, tratamento de falhas e testes. O contrato CRP 01 examinado na conversa não documentou busca individual; isso não prova inexistência de outras APIs. A integração automática continua não implementada.

A adaptação retirou a ordem de implementar o módulo inteiro ao carregar a skill, a suposição de hospedagem Render/Vercel e o cron alternativo. Prazos 7/14/3 dias, selo, múltiplas inscrições e bloqueio por vencimento não viraram políticas ativas. Não foram criados endpoints, tabelas, tarefas, variáveis ou verificações reais de profissionais.

Exemplo de uso: `Use @netneuro-crp-verification para propor um incremento de revisão administrativa auditável, sem alterar a publicação atual.` Pedir configuração ou análise da skill não autoriza executar o módulo descrito no material de referência.

O OpenCode descobre as skills pelo diretório `.opencode/skills/`. Você pode pedir explicitamente, por exemplo:

```text
Use @netneuro-django-api e @netneuro-security para planejar o cadastro de pacientes.
Use @netneuro-ui para revisar o formulário de agendamento.
Use @netneuro-testing para verificar o protótipo com dados fictícios.
```

Nenhuma skill manda abrir subagentes automaticamente. Não configuramos um modelo novo nem alteramos sua assinatura ou consumo de modelos.

### Briefing para uma IA de layout

A skill de produto está em [netneuro-layout](../.opencode/skills/netneuro-layout/SKILL.md),
acompanhada do [mapa funcional](../.opencode/skills/netneuro-layout/references/produto.md).
Ela complementa as skills de UI e arquitetura de experiência: explica o que desenhar,
para quem e com quais limites, sem criar um módulo ou alterar a identidade atual.
Para uso em outra ferramenta, forneça os **dois arquivos** como briefing sanitizado;
isso não autoriza enviar código proprietário, dados pessoais, segredos ou `aux/`.
Sem acesso ao repositório, a proposta deve marcar o estado técnico como não verificado.

Exemplo: `Use netneuro-layout para propor a área profissional em desktop e celular,
preservando agenda, consultas e vínculos existentes. Separe funcionalidades futuras
das disponíveis; entregue wireframes e estados, sem implementar nem publicar.`

## MCPs configurados

| Servidor | Uso | Execução |
| --- | --- | --- |
| Context7 | Consultar documentação de bibliotecas | Remoto: `https://mcp.context7.com/mcp` |
| shadcn | Consultar componentes e comandos do registry | Local: `shadcn@4.23.1`, dentro de `frontend/` |
| Playwright | Explorar a aplicação no navegador | Local: `@playwright/mcp@0.0.86` |

As versões dos executáveis locais estão fixadas em vez de `@latest`; as dependências transitivas do cache do npm não são um lockfile do projeto. Atualizações devem ser deliberadas e novamente verificadas. O npm pode precisar de rede para a primeira execução.

Para conferir as conexões na raiz:

```sh
opencode mcp list
```

No OpenCode, use `/mcps` para inspecionar os servidores. Se Context7 solicitar autenticação, selecione-o ali e conclua o login. Não coloque tokens no arquivo do projeto. Atualmente a conexão e uma consulta foram verificadas sem configurar chave adicional; limites e exigências do serviço podem mudar.

### Context7

Envie apenas dúvidas técnicas genéricas, com biblioteca e versão. Nunca envie código proprietário, prontuários, notas fiscais, credenciais ou dados de pacientes. A consulta é enviada a um serviço externo.

### shadcn

O MCP inicia em `frontend/`, onde está `components.json`. Use o registry oficial por padrão. Consulte arquivos e dependências antes de instalar. A base atual é Radix; exemplos novos que usem outra base não autorizam migrar os componentes existentes.

Consultar documentação não equivale a autorizar execução de qualquer comando retornado pelo registry. Instalação e alterações de arquivos devem respeitar as permissões e o pedido do usuário.

### Playwright

- Chromium headless, contexto isolado e sandbox explicitamente habilitado.
- Sem extensão do navegador pessoal, cookies importados ou gravação automática de sessões.
- Solicitações de rede limitadas, como guardrail, a `http://localhost:*` e `http://127.0.0.1:*`.
- WebMCP desabilitado; execução de código arbitrário inseguro pelo MCP negada.
- Ações de navegador pedem autorização. Fechar o navegador e consultar snapshot são permitidos.
- Arquivos automáticos em `.opencode/artifacts/playwright/`, ignorados pelo Git. Arquivos com nome explícito podem ser resolvidos pelo MCP a partir da raiz do workspace; escolha sempre o diretório de artefatos.

**Essas opções não são uma fronteira de segurança.** Allowlist de origens não cobre todos os cenários, como redirecionamentos. O navegador pode receber conteúdo privado por uma aplicação local. Utilize apenas dados fictícios; não aponte para uma base de produção ou um proxy que devolva dados reais.

#### Pendência encontrada no ambiente WSL

Os três servidores MCP conectaram, mas a tentativa de iniciar o Chromium falhou por falta de bibliotecas do Linux. O diagnóstico encontrou `libnspr4.so`, bibliotecas NSS e `libasound.so.2` ausentes. Não instalamos pacotes do sistema nem executamos `sudo`.

Para instalar as dependências oficiais correspondentes à versão usada pelo MCP, execute você mesmo, no terminal WSL:

```sh
npx --yes playwright@1.66.0-alpha-2026-11-18 install-deps chromium
```

Esse comando altera o sistema, pode solicitar senha administrativa e depende de uma distribuição suportada pelo Playwright. A versão corresponde à dependência exata do MCP fixado, não a uma escolha de versão para o sistema NetNeuro. Se também faltar o binário do navegador:

```sh
npx --yes playwright@1.66.0-alpha-2026-11-18 install chromium
```

Depois, inicie `npm run dev` na raiz e peça uma nova verificação em `http://localhost:3000`. Se o sistema bloquear o sandbox, investigue suporte a user namespaces ou um ambiente isolado adequado antes de considerar mudanças; não adicione `--no-sandbox` como correção automática.

## Permissões e limites

- Leitura direta de `.env`/`.env.*` é negada, com exceção de `.env.example`.
- Acesso a `aux/` e diretórios externos pede aprovação.
- Shell pede aprovação, com exceções estreitas para lint, typecheck, build, Ruff e testes isolados.
- Consultas Context7 e consultas de leitura do shadcn são permitidas; outras ações pedem aprovação.
- Não há MCP de banco, acesso de produção, GitHub ou credenciais de terceiros configurados.

Permissões de ferramentas não impedem todas as formas de exposição: shell, grep, scripts, rede e arquivos de referência também podem alcançar segredos. `AGENTS.md` proíbe explicitamente contornar restrições ou enviar dados sensíveis. Não conceda permissões amplas de forma permanente sem revisar o que cobrem. Regras globais, de agente e políticas gerenciadas também podem influenciar a permissão efetiva.

## Validação realizada

- OpenCode V2 carregou a configuração e reconheceu a skill `netneuro-testing`.
- `opencode mcp list`: os três servidores conectados.
- Context7: resolução de biblioteca Django respondida.
- shadcn: consulta ao componente oficial Button e checklist respondidas.
- Playwright: servidor conectado; **navegador ainda bloqueado pelas dependências Linux**. Nenhum fluxo visual foi validado nesta preparação.

Para verificar sintaxe JSON e invariantes locais desta configuração (não substitui o schema completo ou o teste de conexão):

```sh
python3 .opencode/scripts/check_setup.py
```

## Referências

- https://opencode.ai/v2/docs/skills
- https://opencode.ai/v2/docs/mcp-servers
- https://opencode.ai/v2/docs/permissions
- https://ui.shadcn.com/docs/mcp
- https://github.com/microsoft/playwright-mcp

As instruções OpenCode V1 encontradas em documentação de terceiros não devem ser copiadas sobre a configuração V2 deste projeto.
