# NetNeuro

Base de uma plataforma de psicologia online: pacientes escolhem uma profissional, agendam e acessam o atendimento na própria plataforma. **Ainda é uma base de desenvolvimento, não um sistema pronto para operar.**

Para continuar o trabalho entre sessões, consulte [`docs/retomada.md`](docs/retomada.md): estado da entrega, decisões pendentes e próximo incremento recomendado.

Para preparar uma **homologação temporária gratuita** na Vercel e no Render, siga [`docs/deployment.md`](docs/deployment.md). Configuração versionada, prontuário remoto bloqueado e PostgreSQL Free com expiração em 30 dias. Não usar para dados reais.

## Stack

Homologação hospedada PayPal Sandbox para todos os pacientes adultos com cadastro
completo e profissionais aprovadas, sem lista de IDs. Use dados fictícios:
[ordem de publicação e configuração](docs/deployment.md#4-ativar-homologação-paypal-nos-serviços-existentes).
Backup/restauração do banco existente precisam ser confirmados antes do push que
executará migrações. Este modo amplia a restrição histórica de reservas somente locais.

Asaas foi escolhido para o futuro recebimento e repasse mensal via Pix. O
[incremento atual](docs/asaas.md) permite cobrança Pix de teste e verificação pelo
backend no sandbox local ou em homologação hospedada explícita, desativado por
padrão. O novo incremento local cria cliente individual usando o CPF recebido no
cadastro e reutiliza seu vínculo nas cobranças, sem guardar CPF em claro; contas
antigas regularizam em **Meus dados**. O log fornecido pelo operador confirma
`patients/0013_asaassandboxcustomer` aplicada e build bem-sucedido no Render.
Aceite funcional do cliente individual hospedado ainda pendente; veja o
[roteiro e registro de evidências](docs/asaas.md#aceite-hospedado--registro-em-27122026).
No Render, manter `DJANGO_DEBUG=false`.
Preserva PayPal; não envia repasses. Webhook autenticado, conciliação por comando e
tratamento conservador de estornos implementados localmente; ativação/validação do
webhook hospedado pendentes. Cadastro de chaves, notas, transferências e uso com dinheiro
real continuam pendentes. Veja [ativação e limites](docs/asaas.md).

Calendário financeiro acordado: **corte dia 20 às 17h, em Brasília**, atendimentos
concluídos depois entram no fechamento seguinte; nota até o dia 20 do fechamento e
repasse previsto no dia 5 seguinte, mediante aprovação. Primeiro ciclo: 01–20/01/2027.
[Regras e procedimento](docs/repasses.md) documentados; notas e
transferências ainda não implementadas. Conclusão auditável e lançamento
único de remuneração integrados localmente: término declarado pela profissional,
autoria, registro separado e valor histórico. Lançamentos são provisórios ou de
revisão, nunca saldo liberado. Requer migração `patients/0014` e frontend atualizado.
Fechamento mensal **manual** e extrato implementados localmente, com nova migração
`patients/0015`: gestão autorizada em `/gestao/financeiro` e extrato próprio em
`/profissional/financeiro`. Pendências ficam separadas no ciclo original; histórico
fechado não é saldo liberado nem transferência. Exige permissões financeiras
específicas, descritas no [contrato e aceite](docs/repasses.md#fechamento-manual-e-extrato--contrato-implementado).
Logs fornecidos pelo operador confirmam build do backend e aplicação de `0014` e
`0015` no Render; não comprovam frontend atualizado, permissões concedidas ou aceite
funcional hospedado. O novo incremento local adiciona filtros por profissional,
ciclo/situação e resumo de todas as páginas, sem nova migração. R2 e upload de notas
estão pausados a pedido do operador; não há armazenamento fiscal habilitado.

O primeiro [vínculo de acompanhamento adulto](docs/care-relationships.md) possui solicitação, aceite e encerramento com histórico nas áreas do paciente e da profissional. Não é prontuário nem reserva de consulta; requer novas migrações em desenvolvimento. Menores continuam sem ativação clínica.

O [núcleo de reservas e consultas adultas](docs/consultations.md) permite escolher horário, reservar, cancelar e remarcar em desenvolvimento e homologação. A confirmação exige pagamento de teste pelo PayPal Sandbox ou Pix Asaas Sandbox quando configurado. Não há dinheiro real, reembolso efetivo ou videochamada integrada.

Atendimento de teste por WhatsApp: em consultas pagas e confirmadas, o acesso abre 10 minutos antes e termina no fim previsto. O paciente pode iniciar a conversa ou autorizar a profissional a acessar seu telefone naquela consulta. A chamada é manual e não comprova presença. [Contrato e limites](docs/consultations.md#contato-externo-pelo-whatsapp).

O projeto funcional integral e suas pendências estão em [`docs/architecture.md`](docs/architecture.md). O plano de construção está em [`plans/netneuro-completo.md`](plans/netneuro-completo.md), com vocabulário em [`GLOSSARY.md`](GLOSSARY.md). São propostas para validação, não uma declaração de que os módulos já existem.

O fluxo para menores está em [`docs/minors-care.md`](docs/minors-care.md). O [cadastro separado de responsável e menor](docs/patient-registration.md) foi implementado, com vínculo pendente e sem login do menor. Verificação, autorização escrita, avaliação profissional e acesso ao prontuário continuam pendentes.

O portal profissional organiza disponibilidade, perfil e revisão em páginas próprias (`/profissional/agenda`, `/profissional/perfil`, `/profissional/cadastro`). O cadastro de menores fica em `/conta/menores`, separado do início da conta. O [núcleo adulto do prontuário](docs/clinical-record.md) fica em `/profissional/pacientes/{vinculo_id}/prontuario`: anamnese/evoluções em rascunho, finalização interna, original preservado e adendos justificados. Somente desenvolvimento com dados fictícios, sem assinatura, documentos ou habilitação de menores; o backend bloqueia o módulo quando DEBUG está desativado. As skills não substituem autorização ou validação profissional.

O [checklist do prontuário](docs/clinical-record.md#checklist-de-execução-e-evidência) separa governança/RT, menores, registros e preparação operacional, com fontes oficiais e pendências. Administração não equivale a responsabilidade clínica; a indicação de uma psicóloga não formaliza RT nem certifica conformidade LGPD/CFP.

| Camada | Tecnologias |
| --- | --- |
| Frontend | Next.js 16 (App Router), React 19, TypeScript |
| Interface | Tailwind CSS 4, shadcn/ui, Radix UI, Lucide |
| Backend | Python 3.12+, Django 5.2 LTS, Django REST Framework |
| Banco | PostgreSQL 17 |
| Tarefas assíncronas | Celery + Redis |

```text
frontend/
  src/app/             Rotas, layout e estilos
  src/components/ui/   Componentes shadcn/ui
  src/components/      Site público, acesso por perfil e protótipo isolado
backend/
  config/              Django, API e Celery
  apps/accounts/       Usuários e perfis de acesso
  apps/professionals/  Cadastro e revisão das profissionais
compose.yaml           PostgreSQL e Redis locais
```

O Next.js apresenta a interface; o Django é a autoridade das permissões e será a autoridade de agenda, pagamentos e repasses. Não haverá um segundo backend de regras comerciais no Next.js.

## Desenvolvimento com IA

As instruções para agentes estão em [`AGENTS.md`](AGENTS.md). Skills locais, MCPs e cuidados de privacidade estão descritos em [`docs/ai-tooling.md`](docs/ai-tooling.md). As configurações valem apenas para este projeto; não foi alterada a configuração global do OpenCode.

## Iniciar o ambiente

Requisitos: Node.js 24.x, npm, Python 3.12+ (o arquivo `backend/.python-version` seleciona 3.14), [uv](https://docs.astral.sh/uv/) e Docker Compose. No WSL, habilite a integração da distribuição no Docker Desktop.

### 1. Infraestrutura

Na raiz do projeto:

```sh
docker compose up -d --wait
```

As portas 5432 (PostgreSQL) e 6379 (Redis) são expostas somente em localhost. As credenciais do Compose são exclusivas de desenvolvimento. Se já usa essas portas, ajuste o Compose e o `.env` correspondente.

### 2. API Python

```sh
cd backend
cp .env.example .env
uv sync --locked
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

- API: http://127.0.0.1:8000/api/v1/
- Administração Django: http://127.0.0.1:8000/admin/

Em outro terminal, dentro de `backend/`, para iniciar o worker:

```sh
uv run celery -A config worker --loglevel=info
```

Recuperação de senha, confirmação de e-mail e avisos de consulta usam Brevo por HTTPS ou SMTP. Envio desativado por padrão. Na homologação, a própria API processa a fila enquanto estiver ativa. [Configuração e roteiro de teste](docs/authentication.md#e-mails-da-conta-e-de-agendamentos).

Monitor operacional em `/gestao/emails`: somente leitura, permissão própria
`accounts.view_mail_monitor`, sem códigos ou destinatários. Requer migração
`accounts/0006_mail_monitor`. Aceite pelo provedor não significa entrega.
[Contrato, limites e publicação pendente](docs/authentication.md#monitor-operacional--implementação-local).

Fila operacional em `/gestao/consultas`: consultas com pagamentos em análise,
pedidos de reembolso, ausências e outras pendências. Somente leitura, com permissão
`patients.view_consultation_queue`, filtros e histórico mínimo, sem conteúdo clínico.
Requer `patients/0009_consultation_queue_permission`; não executa reembolsos nem
confirma pagamentos manualmente. [Contrato e limites](docs/consultations.md#fila-operacional-da-gestão--implementação-local).

Rastreabilidade Pix implementada localmente: última verificação, origem e contador
de tentativas; criação incerta e falhas técnicas aparecem na fila de gestão.
O comando de conciliação distingue pagamentos aguardando, recebidos, em análise,
estornados e falhas, com retomada por `--retry-failures`. Requer migração
`patients/0012_asaas_verification_tracking`; o operador confirmou sua aplicação
no Render pelo log do deploy. O agente não acessou o banco remoto.
Não instala agendamento, resolve alertas ou valida o webhook hospedado.
[Uso, testes e limites](docs/asaas.md#rastreabilidade-e-retomada-da-conciliação--26122026).

### 3. Frontend

Na raiz, em outro terminal:

```sh
npm ci
cp frontend/.env.example frontend/.env.local
npm run dev
```

Acesse http://localhost:3000. O site público é voltado a pacientes e carrega apenas profissionais aprovadas pela API. Não há seletor de papéis na página inicial.

| Página | Finalidade |
| --- | --- |
| `/` | Busca e catálogo de profissionais publicados logo na entrada, com perfis e horários; temas e apresentação abaixo, mantendo roxo/lavanda |
| `/psicologas` | Catálogo de psicólogas publicadas, filtros, paginação e agenda mensal ao lado de cada perfil |
| `/psicologas/{id}` | Perfil público, calendário mensal e escolha de horário; selecionar não reserva |
| `/conta/consultas` | Revisão, reserva e consultas do paciente adulto, somente testes locais |
| `/profissional/consultas` | Reservas/consultas dos próprios pacientes e registro de desfecho; somente testes locais |
| `/conta` | Cadastro/login de paciente ou responsável; cadastro separado de menores e acompanhamento do vínculo pendente |
| `/conta/dados` | Meus dados: editar nome, e-mail de acesso, nascimento cadastrado e telefone do paciente com a senha atual. Trocar o número revoga autorizações de WhatsApp vigentes. |
| `/profissional` | Cadastro/login profissional, dados do próprio perfil e situação da análise |
| `/demonstracao` | Protótipo anterior, com perfis e operações fictícias; não depende da API |

A página inicial já lista as profissionais publicadas sem exigir uma busca prévia. Busca, filtros e paginação permanecem na raiz; `/psicologas` continua disponível. Sem perfis publicados, informa o estado vazio; com falha da API, informa indisponibilidade sem inventar perfis. Cadastro pendente não aparece automaticamente. Agendamento real continua indisponível.

O link **Sou psicóloga** leva à área profissional. Cada formulário cadastra o perfil correspondente à sua página; não há seletor de papéis misturando as áreas. A autorização real continua no Django. Se a conta conectada pertence ao outro perfil, a interface mostra um link para a área correta, sem conceder novas permissões.

A interface pública segue a composição do modelo V5, com ilustrações locais em vez das fotografias externas do modelo. Nomes, CRPs, biografias e horários vêm exclusivamente da API; não foram copiados os perfis demonstrativos. Links antigos com filtros na raiz continuam funcionando. Detalhes e limites da revisão visual em [`docs/interface.md`](docs/interface.md).

Em `/profissional`, a disponibilidade é configurada em grade semanal ou diária, com blocos editáveis, rotina recorrente, dias especiais e bloqueio por data. A referência visual é o Google Agenda, sem integração externa; os blocos ainda não representam consultas reservadas. Detalhes em [`docs/professional-calendar.md`](docs/professional-calendar.md). Os oito testes de transformação da agenda podem ser executados com `npm run test:calendar` (Node.js 24).

O portal profissional tem cabeçalho e rodapé próprios, sem os menus promocionais do site público. Pacientes/responsáveis usam `/conta`; busca e divulgação ficam no site público. Os limites estão em [`docs/workspaces.md`](docs/workspaces.md). Vínculos adultos e núcleo de registros clínicos de desenvolvimento estão implementados; documentos, agendamento real e pagamento ainda não.

O Next.js encaminha `/api/*` para o Django, conforme `DJANGO_API_URL`, preservando a barra final das rotas. Por exemplo, http://localhost:3000/api/v1/health/. As áreas de acesso usam esse proxy para autenticação por sessão. O catálogo público é renderizado no servidor, sem cookies da conta e sem cache persistente de perfis. Falhas da API e catálogo vazio têm mensagens distintas; não há substituição automática por perfis fictícios. A interface em `/demonstracao` ainda usa dados locais e **não consome o cadastro real da API**.

Para cadastro/login pelo frontend, o backend confia em `http://localhost:3000` e `http://127.0.0.1:3000` por padrão **somente com `DJANGO_DEBUG=true` e sem `DJANGO_CSRF_TRUSTED_ORIGINS` definida**. Uma configuração explícita, inclusive vazia, substitui esse padrão. Se mudar a porta do Next.js, configure a origem exata conforme `backend/.env.example` e reinicie a API. Não use curingas nem desative CSRF. Produção não recebe essas origens por padrão: exige origens HTTPS explícitas e configuração de proxy revisada.

## API inicial

| Método | Endpoint | Acesso |
| --- | --- | --- |
| GET | `/api/v1/health/` | Público; liveness do processo, não testa banco/Redis |
| GET | `/api/v1/ready/` | Público, sem cache; verifica conexão com banco e retorna 200/503 sem detalhes internos |
| GET | `/api/v1/professionals/` | Público; apenas aprovadas, CRP verificado e conta ativa de profissional |
| GET | `/api/v1/professionals/{id}/` | Público, com as mesmas restrições |
| GET | `/api/v1/me/` | Autenticado; dados básicos da própria conta |
| GET, PATCH | `/api/v1/me/profile/` | Somente titular. Enviar `revision` da leitura, `current_password` e campos alterados. CPF não editável. Revisão desatualizada retorna 409. |
| GET/POST | `/api/v1/me/guardian/` | Próprios dados de responsável; criação com CSRF, sem verificação automática |
| GET/POST | `/api/v1/me/minors/` | Próprios cadastros de menores; criação com CSRF e vínculo sempre pendente |
| GET | `/api/v1/me/minors/{id}/` | Somente o vínculo da própria conta, enquanto menor; sem acesso clínico |
| GET | `/api/v1/me/professional/` | Profissional autenticada; somente seu perfil, incluindo situação da revisão; sem cache |
| PATCH | `/api/v1/me/professional/` | Próprio perfil, com CSRF e versão atual; alterações voltam para análise |
| GET/PATCH | `/api/v1/me/professional/scheduling/` | Preferências da própria profissional; escrita com CSRF e versão atual |
| GET/PATCH | `/api/v1/me/professional/availability/` | Rotina semanal e exceções da própria profissional; escrita com CSRF e versão |
| GET | `/api/v1/professionals/{id}/availability/` | Horários calculados de profissional publicada; sem dados de pacientes |
| GET | `/api/v1/auth/csrf/` | Público; prepara cookie e token CSRF, sem cache |
| POST | `/api/v1/auth/register/` | Público com CSRF; cadastro de paciente, responsável ou profissional pendente |
| POST | `/api/v1/auth/login/` | Público com CSRF; usuário/senha e cookie de sessão HttpOnly |
| POST | `/api/v1/auth/logout/` | Com CSRF; encerra a sessão, sem aceitar GET |

A listagem suporta `?search=termo`, `?specialty=Ansiedade` (correspondência exata sem diferenciar maiúsculas) e `?page=2`. Cadastros de pacientes podem ser criados em `/conta`; profissionais, em `/profissional`; ambos também podem ser criados pelo Django Admin. Uma profissional nasce pendente; aprovação sem data de verificação do CRP é bloqueada. Essa data registra uma conferência administrativa, **não uma validação automática no conselho nem garantia permanente de CRP ativo**. Não existe integração oficial configurada.

O painel profissional permite consultar e editar nome público, especialidade, abordagem e apresentação. Pacientes, inclusive com `is_staff`, não recebem acesso a esse endpoint. Alterações efetivas retiram o perfil do catálogo e o devolvem à análise; salvar sem mudanças mantém a aprovação. Perfis suspensos não podem editar. CRP e campos administrativos não são editáveis pela profissional. Reservas, sala de atendimento, documentos e financeiro ainda não estão implementados.

A edição exige `revision`, obtida na leitura do próprio perfil. Uma versão desatualizada retorna HTTP 409, sem sobrescrever o conteúdo mais recente. O Django Admin também recusa revisões abertas antes de outra alteração, e cada salvamento administrativo incrementa a versão. A conferência anterior do CRP é preservada na edição dos textos, mas a publicação depende de nova aprovação. Aplique a migração de versão com `uv run python manage.py migrate` dentro de `backend/` antes de usar esta entrega.

Em **Preferências de agenda**, cada profissional escolhe a duração (50–60 minutos) e o intervalo (15–30 minutos), em minutos inteiros. Não há escolha automática: até salvar, os dois valores ficam não configurados (`null`, `revision: 0` na API). O PATCH exige os dois valores e a versão atual; versões antigas retornam HTTP 409. Essas preferências são privadas, independentes dos textos do perfil e não alteram a aprovação. Profissionais suspensas podem consultá-las, mas não editá-las.

Em **Minha disponibilidade**, a profissional configura faixas semanais e exceções por data, no horário de Brasília. Uma exceção substitui a rotina daquele dia; uma exceção sem faixas bloqueia o dia inteiro. O perfil público apresenta os horários calculados, considerando consulta e intervalo inteiramente dentro das faixas. Horários passados não aparecem e alterações são refletidas na próxima consulta/recarga, sem cache persistente. **Não há reservas ou atendimentos reais registrados ainda, nem bloqueio decorrente de consulta ou pagamento.** Aplique as migrações com `uv run python manage.py migrate` em `backend/`; detalhes e limites em [`docs/availability.md`](docs/availability.md).

A API usa autenticação por sessão e login com e-mail único. O cadastro profissional exige `crp`, `specialty` e `approach`; o formato do CRP não verifica sua regularidade. Campos administrativos e desconhecidos são rejeitados.

Senhas passam pelos validadores Django e são armazenadas com hash. Login inválido e conta inativa retornam a mesma mensagem. Há limites básicos por IP (10 tentativas/minuto no login e 10 cadastros/hora) e, no login, por identificador informado (10/minuto, independentemente do IP), usando o cache local padrão. Esses limites são por processo e não atômicos, não proteção distribuída contra abuso: cache compartilhado, proxy confiável e limites na borda precisam ser definidos antes de produção. `X-Forwarded-For` não é usado como identidade; atrás do proxy local, usuários podem compartilhar o mesmo limite. O parser JSON limita a entrada a 512 KiB antes da desserialização; veja [escopo e limites](docs/authentication.md#endurecimento-inicial--login-e-entrada-json).

As respostas de autenticação e da conta não podem ser armazenadas em cache. Sessão usa cookie HttpOnly; senhas, tokens de sessão e dados da conta não são persistidos em localStorage. O CSRF é renovado antes de cada POST e rotacionado pelo Django no login. O Django Admin usa as permissões nativas (`is_staff`, grupos e permissões); o campo `role` não concede poderes administrativos.

## Interface demonstrativa

O protótipo anterior foi preservado em `/demonstracao` (não faz parte do fluxo real de paciente ou profissional):

- Busca e filtro de perfis fictícios.
- Agendamentos demonstrativos, cancelamento e conclusão simulada.
- Cálculo mensal demonstrativo dos valores por profissional.
- Seleção local de PDF, **sem upload**.

Os agendamentos ficam no `localStorage`, chave `netneuro-demo-appointments`. Não são enviados ao Django, não têm autenticação nem bloqueio de horários entre dispositivos. Não inserir dados pessoais, clínicos ou fiscais reais.

Tailwind e shadcn/ui estão configurados (`frontend/components.json`), com o componente `Button` utilizado na interface. Os estilos legados foram preservados para não perder as telas; sua substituição por componentes Tailwind/shadcn será gradual. Para adicionar novos componentes:

```sh
cd frontend
npx shadcn@latest add dialog input card
```

O protótipo interativo é carregado no navegador por depender do armazenamento local. Os metadados continuam com `noindex` durante o desenvolvimento. O catálogo e os perfis públicos já são renderizados no servidor; indexação só deverá ser habilitada após revisão de produção, sem indexar a demonstração ou áreas de conta.

## Validações

Frontend, a partir da raiz:

```sh
npm run lint
npm run typecheck
npm run build
npm run test:public
```

`test:public` exige o build anterior. Executa 11 testes HTTP/SSR do site com uma API fictícia em loopback e um processo Next.js temporário; não acessa o banco nem as contas de desenvolvimento. Valida catálogo, busca, paginação, perfil, calendário mensal e consulta por data, estados vazios/indisponíveis, navegação acessível e separação das entradas. Não substitui testes de interação no navegador. A direção visual e os limites da revisão estão em [`docs/interface.md`](docs/interface.md).

Backend, dentro de `backend/`, sem precisar de PostgreSQL ou Redis:

```sh
uv run python manage.py test --settings=config.test_settings
uv run ruff check .
```

Esses testes isolados usam SQLite em memória. Para validar também o comportamento com PostgreSQL, com a infraestrutura iniciada e o `.env` configurado:

```sh
uv run python manage.py test
uv run python manage.py makemigrations --check --dry-run
```

O usuário local do PostgreSQL pode criar o banco de testes. Não execute testes com credenciais ou banco de produção.

## Regras comerciais registradas

- Consulta inicial: **R$ 100**.
- Cada profissional escolhe a duração de **50 a 60 minutos** e o intervalo de **15 a 30 minutos**. A reserva preserva duração/intervalo e protege sobreposições; o bloco completo precisa caber na faixa configurada.
- Profissional: **R$ 40 por atendimento concluído**.
- Plataforma: **R$ 60 antes de taxas e impostos**.
- Plataforma recebe o pagamento; repasse **mensal no dia 5**, mediante nota fiscal aprovada, com envio solicitado até o dia 20.
- Calendário financeiro e primeiro ciclo estão definidos em [repasses](docs/repasses.md); não usar split imediato. Notas atrasadas/rejeitadas, dias não úteis e ajustes permanecem sem política de regularização.

## Próximas entregas

1. Validar entrega externa de e-mails, completar consentimentos e proteção distribuída contra abuso.
2. Edição e revisão profissional com histórico implementadas; aceite operacional e notificações de revisão continuam como próximos itens de avaliação.
3. Preferências, rotina semanal, exceções, calendário público, reservas transacionais, proteção de intervalos, expiração e confirmação após pagamento de teste implementados. Ampliar o aceite hospedado sem modificar consultas confirmadas por alterações de disponibilidade.
4. Preservar Pix Asaas e PayPal Sandbox existentes; contratação, habilitação Live e repasses continuam pendentes, sem operação com dinheiro real.
5. WhatsApp Business oficial, com consentimento e mensagens sem conteúdo clínico.
6. Videochamada integrada e autenticada, por exemplo LiveKit, com salas privadas e tokens temporários. Provedor ainda não integrado.
7. Fechamento mensal manual/extrato implementados; notas fiscais e revisão privada pausadas até retomar armazenamento. Beneficiário e transferência permanecem pendentes.
8. Prontuário com acesso clínico restrito, auditoria, backups, criptografia e políticas de retenção. Revisão de LGPD e das normas profissionais antes de operar.

Para produção também serão necessários HTTPS, gestão de segredos, storage privado, monitoramento, revisão de segurança e implantação apropriada (não `runserver`). A configuração recusa chave de desenvolvimento em modo de produção. O proxy reverso e os cookies/CSRF do fluxo de login deverão ser configurados e testados no ambiente de destino antes de liberar contas com dados reais.
