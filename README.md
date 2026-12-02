# NetNeuro

Base de uma plataforma de psicologia online: pacientes escolhem uma profissional, agendam e acessam o atendimento na própria plataforma. **Ainda é uma base de desenvolvimento, não um sistema pronto para operar.**

## Stack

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
  src/components/      Protótipo navegável
backend/
  config/              Django, API e Celery
  apps/accounts/       Usuários e perfis de acesso
  apps/professionals/  Cadastro e revisão das profissionais
compose.yaml           PostgreSQL e Redis locais
```

O Next.js apresenta a interface; o Django será a autoridade para permissões, agenda, pagamentos e repasses. Não haverá um segundo backend de regras comerciais no Next.js.

## Desenvolvimento com IA

As instruções para agentes estão em [`AGENTS.md`](AGENTS.md). Skills locais, MCPs e cuidados de privacidade estão descritos em [`docs/ai-tooling.md`](docs/ai-tooling.md). As configurações valem apenas para este projeto; não foi alterada a configuração global do OpenCode.

## Iniciar o ambiente

Requisitos: Node.js 20.9+ (recomendado 24 LTS), npm, Python 3.12+ (recomendado 3.13), [uv](https://docs.astral.sh/uv/) e Docker Compose. No WSL, habilite a integração da distribuição no Docker Desktop.

### 1. Infraestrutura

Na raiz do projeto:

```sh
docker compose up -d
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

Celery e Redis estão configurados; ainda não há tarefas de envio, cobrança ou repasse. O agendamento periódico será implementado com as regras definitivas, não está ativo nesta base.

### 3. Frontend

Na raiz, em outro terminal:

```sh
npm ci
cp frontend/.env.example frontend/.env.local
npm run dev
```

Acesse http://localhost:3000. É possível explorar o protótipo sem iniciar a API. Use o seletor do cabeçalho para alternar entre visitante, paciente, psicóloga e administrador **fictícios**.

O Next.js encaminha `/api/*` para o Django, conforme `DJANGO_API_URL`. Por exemplo, http://localhost:3000/api/v1/health/. Esse proxy prepara uma origem única; não implementa login. A interface demonstrativa ainda usa dados locais e **não consome o cadastro real da API**.

## API inicial

| Método | Endpoint | Acesso |
| --- | --- | --- |
| GET | `/api/v1/health/` | Público; liveness do processo, não testa banco/Redis |
| GET | `/api/v1/professionals/` | Público; apenas aprovadas, CRP verificado e conta ativa de profissional |
| GET | `/api/v1/professionals/{id}/` | Público, com as mesmas restrições |
| GET | `/api/v1/me/` | Autenticado; dados básicos da própria conta |

A listagem suporta `?search=termo` e `?specialty=Ansiedade`. Cadastros são criados por enquanto pelo Django Admin. Uma profissional nasce pendente; aprovação sem data de verificação do CRP é bloqueada. Essa data registra uma conferência administrativa, **não uma validação automática no conselho nem garantia permanente de CRP ativo**. Não existe integração oficial configurada.

A API usa autenticação por sessão e exige autenticação por padrão. Não há endpoints públicos de cadastro/login, edição de papéis ou agendamento nesta etapa. O Django Admin usa as permissões nativas (`is_staff`, grupos e permissões); o campo `role` não concede poderes administrativos. Não há prontuários nesta base.

## Interface demonstrativa

O protótipo anterior foi preservado e migrado do Vite para Next.js:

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

O protótipo interativo é carregado no navegador por depender do armazenamento local. Os metadados estão configurados com `noindex` para evitar indexação de perfis fictícios. O site público definitivo deverá renderizar os perfis reais no servidor antes de habilitar indexação.

## Validações

Frontend, a partir da raiz:

```sh
npm run lint
npm run typecheck
npm run build
```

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
- Profissional: **R$ 40 por atendimento concluído**.
- Plataforma: **R$ 60 antes de taxas e impostos**.
- Plataforma recebe o pagamento; repasse **mensal no dia 5**, mediante nota fiscal aprovada, com envio solicitado até o dia 20.
- A relação entre mês atendido, prazo da nota e mês do repasse ainda precisa ser definida. Não implementamos um calendário presumido ou split imediato.

## Próximas entregas

1. Cadastro/login, recuperação de senha, consentimentos e permissões por vínculo de atendimento.
2. Fluxo de cadastro/revisão de profissionais e publicação dos perfis reais no site.
3. Disponibilidade, reserva transacional com expiração e confirmação após pagamento.
4. Pix/cartão por provedor compatível com recebimento pela plataforma e repasse mensal, webhooks idempotentes e conciliação.
5. WhatsApp Business oficial, com consentimento e mensagens sem conteúdo clínico.
6. Videochamada integrada e autenticada, por exemplo LiveKit, com salas privadas e tokens temporários. Provedor ainda não integrado.
7. Notas fiscais em armazenamento privado, revisão e fechamento mensal.
8. Prontuário com acesso clínico restrito, auditoria, backups, criptografia e políticas de retenção. Revisão de LGPD e das normas profissionais antes de operar.

Para produção também serão necessários HTTPS, gestão de segredos, storage privado, monitoramento, revisão de segurança e implantação apropriada (não `runserver`). A configuração recusa chave de desenvolvimento em modo de produção. O proxy reverso e os cookies/CSRF do fluxo de login deverão ser configurados e testados antes de liberar sessões reais.
