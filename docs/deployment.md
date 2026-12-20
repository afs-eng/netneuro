# Homologação gratuita — Vercel + Render

Preparação do repositório, não deploy executado. Não foram criados serviços, contas, recursos pagos, administrador remoto ou dados reais. Publicação e migrações remotas exigem revisão e autorização do operador. Usar somente dados sintéticos; manter o repositório privado e revisar o que será enviado.

## Escopo e limites

- **Vercel Hobby:** Next.js, com Root Directory `frontend`. Confirmar elegibilidade e termos do plano para o projeto da clínica antes de publicar; um plano gratuito não prova adequação para uso comercial ou clínico.
- **Render Free:** uma API Python e um PostgreSQL Free, definidos em `render.yaml`. Não cria Redis, worker, cron, disco persistente ou serviço de pagamento. Celery permanece configurado no código, mas sem execução de tarefas nesta publicação.
- O PostgreSQL Free expira **30 dias após a criação**, tem limite de 1 GB e não oferece backups gerenciados. Só pode existir um banco Free ativo por workspace. Conferir recursos existentes antes de criar o Blueprint; não apagar nem substituir um banco existente. Não prometer persistência permanente ou renovar o plano burlando limites.
- A API Free adormece após 15 minutos sem tráfego; a retomada pode levar cerca de um minuto. A busca pública tem timeout de 5 segundos, portanto pode mostrar indisponibilidade na primeira abertura: aguardar a API retomar e recarregar. Não adicionar pings para contornar a suspensão.
- O disco local é efêmero. Não usar SQLite remoto, nem salvar documentos, fotos, prontuários ou notas fiscais em arquivos locais. WhiteNoise serve exclusivamente assets empacotados do Django Admin, não uploads.
- Free não tem shell remoto, one-off jobs nem `preDeployCommand`. Por isso, neste ambiente temporário, migrações revisadas são executadas no **build**. Com deploy automático habilitado, cada push na `main` pode aplicar migrações: revisar antes do push. Isso não é um fluxo de zero downtime para migrações destrutivas ou produção clínica.
- `DJANGO_DEBUG=false` mantém cookies seguros e o prontuário bloqueado (`CLINICAL_DRAFTS_ENABLED=False`). Não existe variável para liberar registros clínicos em produção. Não usar DEBUG na internet para testar prontuário: esse fluxo continua local até um contrato separado de homologação clínica protegida. Menores, documentos/assinatura/entrega, pagamento e videochamada continuam pendentes.

## 1. Revisão antes de publicar

### Atualização automática autorizada em 08/12/2026

O usuário solicitou que `git push` na `main` atualize Vercel e Render. A configuração versionada agora habilita esse fluxo; isso supera a configuração inicial de deploy manual. Nenhuma alteração remota foi executada pelo agente. O ambiente continua de homologação sintética, com DEBUG desativado e prontuário bloqueado.

Para ativar nos serviços **já existentes**:

- **Vercel:** enviar `frontend/vercel.json` atualizado ao GitHub; conferir repositório conectado, Production Branch `main`, Root Directory `frontend` e `DJANGO_API_URL` no ambiente Production. Se a versão atual ainda não disparar automaticamente, criar uma publicação da `main` em Deployments → Create Deployment. Não reconstruir somente um commit antigo.
- **Render criado manualmente:** o `render.yaml` não atualiza automaticamente esse serviço. Em Settings → Build & Deploy, selecionar Branch `main` e Auto-Deploy **On Commit**. Em Build Filters, definir Included Paths como `**`, sem Ignored Paths que excluam mudanças; isso permite disparar deploy mesmo com Root Directory `backend` e mudanças apenas no frontend. Preservar os comandos de build/start e a conexão existente com o banco.
- **Render já gerenciado por Blueprint:** sincronizar a alteração somente após revisar o preview. Não criar outro Blueprint para converter o serviço manual: os nomes do banco de exemplo podem diferir dos recursos existentes, e não autorizam criar/substituir banco ou mudar a conexão atual.
- Após um push, comparar o SHA do commit no GitHub com o SHA de cada deploy e confirmar **Ready/Live**; build iniciado não garante publicação bem-sucedida. Falha do build ou integrações Git sem acesso ao repositório exigem diagnóstico próprio.

Deploys continuam independentes, sem ordem garantida entre frontend e backend. Preservar compatibilidade entre versões. O build do Render aplica migrações automaticamente; revisar mudanças de banco antes de enviá-las à `main`. Backups automáticos e restauração testada continuam pendentes. Não considerar os deploys como cópias de segurança, nem usar este fluxo para produção clínica.

1. Conferir Git e permissões do repositório. `aux/`, arquivos `.env`, credenciais, cookies e dados pessoais não podem ser rastreados nem enviados. Não enviar todo o diretório local por upload manual. Os exemplos `.env.example` contêm somente configuração fictícia/local.
2. Usar a integração Git com o repositório privado revisado; não copiar o banco de desenvolvimento para a nuvem. O banco novo deve começar vazio e receber apenas testes sintéticos.
3. Executar as verificações ao final deste documento. Conferir todas as migrações pendentes — não apenas as clínicas — antes do primeiro deploy. Não executar `build-render.sh` contra um banco existente sem revisão: ele aplica migrações.
4. Confirmar os planos **Free/Hobby**, sem trial Pro, cartão, complemento pago ou mudança automática de plano. Caso uma opção gratuita não esteja disponível no workspace, parar; não fazer upgrade automaticamente.
5. Conferir o domínio estável atribuído ao projeto Vercel. Nunca cadastrar uma origem de exemplo, presumida ou pertencente a terceiros no CSRF. Não autorizar `https://*.vercel.app`, `*` ou todas as previews.

## 2. Backend no Render

O arquivo `render.yaml` é um Blueprint da **raiz do repositório**. A API usa Root Directory `backend`, `uv.lock`, Python 3.14 (último patch da série via `.python-version`) e PostgreSQL 17. Os nomes no Blueprint são sugestões; revisar conflitos com serviços existentes. API e banco precisam estar na mesma região para usar a conexão interna.

| Campo | Valor preparado |
| --- | --- |
| Serviço | `netneuro-api-homolog`, runtime Python, plano Free |
| Root Directory | `backend` |
| Build Command | `bash build-render.sh` |
| Start Command | definido no Blueprint: Gunicorn, 1 worker/2 threads, porta `$PORT` |
| Health Check Path | `/api/v1/ready/` |
| Automatic deploys | a cada commit na `main` (`autoDeployTrigger: commit`), incluindo mudanças fora de `backend/` via `buildFilter.paths: ["**"]` |
| Banco | `netneuro-db-homolog`, plano Free, PostgreSQL 17 |
| Acesso externo ao banco | bloqueado por `ipAllowList: []`; conexão interna para a API |

O build instala dependências bloqueadas sem ferramentas de desenvolvimento, executa `check --deploy`, coleta assets e aplica migrações. O start **não** roda migrações. Não há usuário/senha padrão nem bootstrap automático de administrador.

### Variáveis do Render

Configurar valores reais **somente no painel seguro**, nunca no Git, chat ou capturas:

| Variável | Configuração |
| --- | --- |
| `DJANGO_DEBUG` | `false`, já definido |
| `DJANGO_SECRET_KEY` | entrada manual privada, aleatória, com pelo menos 64 caracteres; sem reutilizar a chave local. O código rejeita prefixo `dev-only` ou menos de 50 caracteres. |
| `DATABASE_URL` | conexão interna injetada pelo Blueprint; não copiar/publicar a URL |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | origem HTTPS **exata e já confirmada** do frontend, sem caminho nem barra final; separar por vírgula apenas origens explicitamente aprovadas |
| `DJANGO_TRUST_PROXY_SSL_HEADER` | `true` no Render, após conferir a terminação HTTPS/proxy; localmente deve continuar `false` |
| `RENDER_EXTERNAL_HOSTNAME` | fornecida pelo Render; adicionada aos hosts permitidos, sem curingas |
| `DJANGO_ALLOWED_HOSTS` | opcional, apenas se houver domínio próprio da API; nomes de host separados por vírgula, sem protocolo/caminho |

Não definir variáveis Celery apontando para um Redis inexistente nem criar o serviço só por constar na arquitetura. Nenhuma integração assíncrona atual exige worker.

O Django confia em `X-Forwarded-Proto` somente com a variável explícita. Essa opção pressupõe uma borda confiável que normalize o header: não transportar a configuração para um servidor diretamente exposto sem revisar esse contrato. `USE_X_FORWARDED_HOST` e domínios globais de cookie não são habilitados.

O readiness retorna apenas `200 {"status":"ok"}` ou `503 {"status":"unavailable"}`, após `SELECT 1`, sem detalhes da conexão. É a única rota isenta do redirect HTTPS para que a sonda interna não receba um 301 que esconda falha do banco. `/api/v1/health/` continua sendo apenas liveness do processo. Nenhum desses endpoints prova segurança, disponibilidade de Redis ou conclusão das migrações.

### Administração inicial — passo humano separado

O plano Free não fornece shell remoto. Se for necessário administrar perfis fictícios, definir primeiro quem terá a conta administrativa e como será provisionada, sem criar uma conta a partir da indicação de RT.

Uma opção manual é permitir temporariamente apenas o IP do operador no acesso externo do PostgreSQL e executar `uv run python manage.py createsuperuser` localmente em um **ambiente separado**, configurado para o banco remoto correto. Não sobrescrever o `.env` de desenvolvimento, não publicar a conexão e nunca liberar `0.0.0.0/0`. Depois, revogar a permissão externa e usar HTTPS no endereço direto da API `/admin/`. O agente não executou esse procedimento nem consultou credenciais.

Não adicionar criação automática de administrador no build, senha fixa em fixtures, migração com conta privilegiada ou endpoint público de bootstrap. A aprovação cadastral fictícia continua restrita à homologação; não representa conferência de CRP de pessoa real.

## 3. Frontend na Vercel

Importar o mesmo repositório revisado e configurar:

| Campo | Valor |
| --- | --- |
| Plano | Hobby, sujeito à confirmação dos termos/limites |
| Framework Preset | Next.js |
| Root Directory | `frontend` |
| Include source files outside Root Directory | habilitado: o workspace usa `package.json`/`package-lock.json` da raiz |
| Node.js | `24.x`, fixado nos dois `package.json` |
| Install Command | `cd .. && npm ci`, definido em `frontend/vercel.json` |
| Build Command | `npm run build`, executado em `frontend` |
| Output Directory | padrão do Next.js; não configurar exportação estática |
| Git deployments automáticos | habilitados somente para `main` em `frontend/vercel.json`; demais branches desativadas |

Habilitar a exposição das variáveis de sistema da Vercel. Com `VERCEL=1`, configuração ausente/inválida de `DJANGO_API_URL` interrompe o build, em vez de usar localhost. Configurar, antes de publicar:

| Variável | Valor |
| --- | --- |
| `DJANGO_API_URL` | origem HTTPS da API Render confirmada no painel, sem `/api`, credenciais ou barra final |

Usar a variável somente no servidor, **sem** prefixo `NEXT_PUBLIC_`. Definir em cada ambiente que será usado. Não apontar previews de colaboradores não confiáveis para o mesmo banco de homologação. Se mudar origem/variável, fazer novo deploy manual e revisar o CSRF antes do teste.

Não duplicar rewrites em `vercel.json`: o `next.config.ts` já encaminha `/api/*` ao Django e preserva barras finais. O catálogo SSR usa a mesma origem validada e não encaminha cookies da conta. O navegador usa `/api/*` no domínio do frontend; não são necessárias permissões CORS amplas nem tokens em localStorage.

Login via frontend e login direto no Django Admin têm cookies host-only distintos. Não definir `SESSION_COOKIE_DOMAIN=.vercel.app`/`.onrender.com` ou compartilhar cookies entre todos os projetos. A permanência da sessão, a rotação de CSRF e o encaminhamento dos cookies precisam ser conferidos no ambiente hospedado: testes locais não validam a infraestrutura Vercel/Render.

### Transição para acesso por e-mail

Os formulários passam a cadastrar nome, sobrenome, e-mail e senha, sem pedir username; o login público usa e-mail e senha. Nomes podem se repetir. O banco impede e-mails não vazios repetidos, ignorando caixa e espaços externos. Identificadores internos, senhas e vínculos existentes não são reescritos. Contas antigas sem e-mail ficam preservadas, mas precisam de correção administrativa autorizada para usar o novo formulário. O Admin continua aceitando seu username atual.

Antes de publicar o frontend, concluir e verificar a atualização do backend: `accounts/0003` bloqueia a migração se encontrar duplicidades, sem imprimir endereços nem escolher uma conta; `accounts/0004` instala a restrição. Se o build bloquear, interromper a publicação e revisar as contas por procedimento autorizado, sem apagar registros, inventar e-mails ou expor dados nos logs. Não houve inspeção ou migração do banco hospedado pelo agente. A API mantém temporariamente cadastro/login por username para clientes antigos durante a transição; não enviar email e username juntos no login. Esta mudança não verifica a posse do e-mail nem implementa recuperação de senha.

## 4. Ativar homologação PayPal nos serviços existentes

Para o Pix Asaas Sandbox no mesmo backend/banco, consultar
[`docs/asaas.md`](asaas.md#render--habilitar-nos-serviços-existentes).
O código suporta homologação explícita com `DJANGO_DEBUG=false`; ativação,
publicação e aceite externo continuam sendo etapas separadas. Não substitui
PayPal, não envia repasses e não habilita dinheiro real.

Preparado no código, **ainda não ativado remotamente**. Não criar outro Blueprint,
banco ou serviço. Preservar `bd-netneuro`, as contas existentes e a conexão atual.

### Ordem obrigatória

1. Antes do push na `main` (que dispara migrações no build), confirmar backup
   protegido do banco atual e restauração testada em ambiente separado. Destino,
   retenção e rotina automática ainda precisam de decisão do operador. Não usar
   dump no Git, chat ou artefatos públicos. Não destruir o original ao testar restore.
2. Revisar migrações pendentes e publicar inicialmente com
   `NETNEURO_HOMOLOGATION=false` e `DJANGO_DEBUG=false` no serviço existente.
   Conferir SHA em ambos os deploys e readiness `{"status":"ok"}`. Não declarar
   sucesso só porque o build começou.
3. No app PayPal **Sandbox**, cadastrar webhook para
   `https://netneuro-api-homolog.onrender.com/api/v1/payments/paypal/sandbox/webhook/`,
   após confirmar que essa continua sendo a API do projeto. Selecionar
   `CHECKOUT.ORDER.APPROVED` e `PAYMENT.CAPTURE.COMPLETED`. Copiar o webhook ID
   pessoalmente para o Render; não enviar segredos/capturas ao agente.
4. No serviço **netneuro-api-homolog → Environment**, configurar Client ID, Secret,
   Merchant ID e webhook ID de Sandbox. Definir
   `PAYPAL_SANDBOX_RETURN_ORIGIN=https://netneuro-six.vercel.app` e conferir essa
   origem exata em `DJANGO_CSRF_TRUSTED_ORIGINS`. Confirmar o domínio atual antes
   de salvar. Não configurar credenciais PayPal na Vercel.
5. Usar contas fictícias de paciente adulto e profissional aprovada com agenda.
   A nova API aceita contas novas e existentes sem configurar IDs. A variável
   `SANDBOX_TEST_USER_IDS` é ignorada e pode ser removida após atualizar a API.
6. Só com esses requisitos completos, definir `NETNEURO_HOMOLOGATION=true`,
   mantendo `DJANGO_DEBUG=false` e `DJANGO_TRUST_PROXY_SSL_HEADER=true`.
   Salvar/reimplantar a API e conferir readiness. Configuração incompleta ou
   insegura impede inicialização, sem imprimir os valores das credenciais.
7. Executar pelo domínio da Vercel: cadastro adulto completo, primeira consulta sem
   vínculo prévio, pagamento com Personal de Sandbox e verificação automática no retorno.
   Conferir uma única consulta/recebimento e contato após confirmação. Testar
   abandono, repetição, expiração, webhook e isolamento entre duas contas.
   Não registrar senhas, cookies, HAR ou payloads PayPal no relatório de QA.

O prontuário remoto continua respondendo 404. Cada participante só acessa
suas próprias consultas; criação e captura exigem profissional elegível.
O adaptador tem host Sandbox fixo e não possui seleção Live. Cancelamentos não
executam estorno. A migração futura para plano pago é uma decisão de infraestrutura,
não autoriza dinheiro real, dados clínicos nem troca de provedor.

**Desativação:** definir `NETNEURO_HOMOLOGATION=false` e reimplantar; não apagar
consultas, recibos, usuários ou migrações. Isso bloqueia também webhook e
conciliação: revisar pedidos em trânsito antes de desativar e preservá-los para
conciliação posterior. Não restaurar dump sobre banco em uso como rollback de código.

## 5. Smoke test após deploy autorizado

### PayPal Sandbox — configuração e teste externo pendente

Adaptador de checkout, captura, verificação, webhook e comando de conciliação
implementado. Comunicação com PayPal ainda não foi testada externamente; testes
automatizados usam respostas fictícias. Configurar credenciais **não** remove
`BOOKINGS_ENABLED = DEBUG`, não habilita dinheiro real e não publica nada.

No app **NetNeuro**, em Apps & Credentials → **Sandbox**, obter Client ID e Secret
REST, sem usar NVP/SOAP, senha da conta Personal/Business ou credenciais Live.

- Local: editar pessoalmente o `backend/.env` ignorado pelo Git, adicionando
  `PAYPAL_SANDBOX_CLIENT_ID` e `PAYPAL_SANDBOX_CLIENT_SECRET` com os valores correspondentes.
  Não substituir o arquivo inteiro nem alterar as outras configurações. Reiniciar a API.
- Render: quando for preparar a integração hospedada, no serviço **da API existente**,
  em Environment, adicionar os mesmos dois nomes com os respectivos valores de teste.
  Não adicionar à Vercel ou a variáveis `NEXT_PUBLIC_`; não criar outro serviço/banco.
  Salvar variáveis pode iniciar um deploy: fazer isso somente quando desejar publicá-lo.
- Não enviar valores/capturas com segredos ao agente, versionar o `.env` ou usar
  comandos que imprimam seu conteúdo. O agente não lê nem preenche credenciais reais.
- A conta Personal será usada pelo operador no checkout externo de teste, depois da
  configuração; sua senha não deve ser configurada no backend.

Completar pessoalmente no `backend/.env`, sem mostrar valores ao agente:

| Nome | Conteúdo |
| --- | --- |
| `PAYPAL_SANDBOX_CLIENT_ID` | Client ID REST do app Sandbox NetNeuro |
| `PAYPAL_SANDBOX_CLIENT_SECRET` | Secret REST do mesmo app |
| `PAYPAL_SANDBOX_MERCHANT_ID` | Identificador da conta Business recebedora de Sandbox, não e-mail, Client ID ou conta Personal |
| `PAYPAL_SANDBOX_RETURN_ORIGIN` | Origem exata do frontend local, por exemplo `http://localhost:3000` (ajustar à porta real) |
| `PAYPAL_SANDBOX_WEBHOOK_ID` | ID do webhook registrado no mesmo app Sandbox; pode ficar vazio no teste local de retorno/verificação manual |

Não é necessário webhook para testar manualmente criação → aprovação → verificação.
Para testar entrega de webhook será necessária URL HTTPS alcançável pelo PayPal;
localhost não é acessível ao provedor. Não foi criado túnel nem ativado modo
hospedado: eventual exposição temporária exige autorização e ambiente revisado,
exclusivamente sintético. Quando houver URL aprovada, registrar no app Sandbox o
caminho `/api/v1/payments/paypal/sandbox/webhook/`, assinar
`CHECKOUT.ORDER.APPROVED` e `PAYMENT.CAPTURE.COMPLETED`, e configurar o webhook ID.
Não usar evento do simulador como prova de pagamento autêntico.

Roteiro local do operador, depois de proteger o banco de desenvolvimento e revisar
as migrações pendentes, inclusive `patients/0007` (somente identificadores PayPal):

1. Aplicar migrações e iniciar API/frontend pelo README, apontando exclusivamente
   para banco local sintético. Reiniciar a API depois de configurar as variáveis.
2. Usar paciente adulto fictício, profissional aprovada com agenda/preferências,
   WhatsApp cadastrado e vínculo ativo aceito. Reservar horário futuro.
3. Em Minhas consultas, Preparar pagamento de teste → Abrir PayPal Sandbox.
4. Entrar no checkout com a conta Personal **de sandbox**, aprovar o teste e retornar.
5. Clicar Verificar pagamento. O backend consulta/captura/verifica; não confiar em
   query string, tela de sucesso ou comprovante. Consulta só fica confirmada após
   recebimento válido. Conferir a mesma consulta na área profissional e o contato.
6. Repetir verificação, recarregar, testar abandono/expiração e cancelamento sem
   duplicar cobrança/consulta. Após expiração, não inicia captura; recebimento já
   ocorrido pode exigir análise. Reembolso permanece apenas solicitação, não estorno.
7. Se necessário, conciliar pedidos já capturados, sem criar nova cobrança:
   `uv run python manage.py reconcile_paypal_sandbox --limit 100 --after-id 0`
   dentro de `backend/`, somente no ambiente local revisado. O comando imprime
   contagens e cursor, falha se houver pendências e não foi agendado automaticamente.

Credenciais inválidas/ausentes, restrições da conta, falha do PSP ou payload
incompatível não devem confirmar reserva. Não compartilhar resposta bruta do PayPal,
HAR, cookies, tokens, senha ou `.env` ao relatar falha. Informar apenas etapa e erro
sanitizado. Teste externo/registro de webhook/restauração de backup ainda pendentes;
não habilitar produção ou DEBUG na hospedagem como atalho.

### Verificação manual

Usar exclusivamente contas e perfis sintéticos. A publicação **não foi feita pelo agente**. Playwright deste projeto fica limitado a serviços locais; as verificações remotas abaixo são manuais pelo operador, sem compartilhar cookies ou credenciais:

1. Abrir a API Render `/api/v1/ready/`: 200 após banco disponível. Uma resposta 503 não pode conter host, usuário, senha ou trace.
2. Abrir o frontend `/api/v1/health/` e `/api/v1/ready/`: proxy operacional, sem loop HTTPS, HTML de erro ou cache indevido.
3. Verificar site público, catálogo vazio (ou apenas profissionais sintéticas aprovadas), indisponibilidade após suspensão e recuperação após cold start.
4. Cadastrar uma conta fictícia, entrar, recarregar e sair. Verificar cookies Secure/HttpOnly no navegador sem copiar valores; validar POSTs com origem correta e negativa de origem não autorizada. Não desabilitar CSRF para resolver 403.
5. Conferir `/admin/` **diretamente no domínio Render**, com CSS/JS estáticos e acesso somente à conta autorizada. Não há proxy de `/admin` na Vercel.
6. Conferir que `/profissional/pacientes/{id}/prontuario` não abre conteúdo clínico com DEBUG desativado. Não confundir a página carregada com a API habilitada.
7. Revisar logs sem exportar cabeçalhos, corpos de requisições, cookies ou dados pessoais. Manter noindex; não habilitar analytics, IA, uploads ou integrações por consequência do deploy.
8. Registrar data de criação/expiração do PostgreSQL Free e o descarte de dados sintéticos. Para operação real, interromper este roteiro e revisar infraestrutura/contratos/backups conforme `clinical-record.md`.

### Falhas comuns

- **Build sem `DJANGO_API_URL`:** definir a origem real da API na Vercel e publicar novamente, não usar localhost.
- **Loop 301/HTTPS:** conferir proxy de borda e `DJANGO_TRUST_PROXY_SSL_HEADER`, sem desligar cookies seguros ou DEBUG.
- **400 de host inválido:** conferir `RENDER_EXTERNAL_HOSTNAME` e eventual domínio próprio em `DJANGO_ALLOWED_HOSTS`; não usar `*`.
- **403 no login/cadastro:** conferir a origem exata do frontend no CSRF e cookies do mesmo domínio. Preview/hash diferentes não estão automaticamente autorizados.
- **Catálogo indisponível na primeira abertura:** considerar cold start do Free e testar readiness. Não trocar indisponibilidade por dados fictícios de fallback.
- **Admin sem CSS:** conferir WhiteNoise, `collectstatic` e logs do build; não expor `media/` para corrigir assets.
- **Banco expirado:** não realizar atendimento, recriar banco silenciosamente ou assumir recuperação. Rever a decisão de hospedagem sem contratar upgrade automaticamente.

## Verificação local antes da publicação

Na raiz:

```sh
npm run lint
npm run typecheck
npm run build
npm run test:deploy
npm run test:public
npm run test:calendar
bash -n backend/build-render.sh
```

Dentro de `backend/`:

```sh
uv run ruff check .
uv run python manage.py test --settings=config.test_settings
uv run python manage.py makemigrations --check --dry-run --settings=config.test_settings
```

Executar também os testes com PostgreSQL local confirmado, como em `AGENTS.md`. Não executar testes contra a nuvem. O build inclui `check --deploy`; avisos sobre HSTS em subdomínios/preload precisam de decisão do domínio, não habilitação automática para silenciá-los. A preparação não certifica conformidade ou prontidão clínica.

## Fontes conferidas

- [Render: Free](https://render.com/docs/free), [Blueprint](https://render.com/docs/blueprint-spec), [Django](https://render.com/docs/deploy-django), [uv](https://render.com/docs/uv-version), [Python](https://render.com/docs/python-version).
- [Vercel: monorepos](https://vercel.com/docs/monorepos), [Hobby](https://vercel.com/docs/plans/hobby), [Git deployments](https://vercel.com/docs/project-configuration/git-configuration), [Node.js](https://vercel.com/docs/functions/runtimes/node-js/node-js-versions).
- [Django: deployment](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/), [WhiteNoise](https://whitenoise.readthedocs.io/en/stable/django.html).

Consulta em 07/12/2026. Planos, disponibilidade no workspace, preços e termos podem mudar; reconfirmar nos painéis antes de criar recursos.
