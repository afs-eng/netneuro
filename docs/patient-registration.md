# Cadastro de pacientes, responsáveis e menores

## Cadastro único de paciente adulto

O formulário de paciente envia nome, sobrenome, e-mail, senha e `patient` com
`birth_date`, `cpf` e `phone`. Conta e perfil são criados na mesma transação.
O navegador efetua login em uma segunda requisição e preserva a escolha de horário.
Clientes antigos podem criar só a conta; para pagar, devem completar o perfil no
checkout via `PATCH /api/v1/me/patient/`. Se houver perfil, enviar apenas CPF e
telefone. O servidor não permite substituir dados já cadastrados por esse endpoint.

CPF: validação de dígitos e unicidade por HMAC-SHA256 usando a chave do Django,
sem guardar o número original. Planejar a continuidade da deduplicação antes de
rotacionar essa chave. O telefone fica no perfil privado em formato +55. A API
retorna `registration_complete` sem CPF, hash ou telefone. Não comprova titularidade.
Em homologação usar somente dados fictícios. Não há autorização automática de novos
usuários na lista do Sandbox.

## Responsáveis e menores

Incremento aprovado e implementado em desenvolvimento em 07/12/2026. Não libera operação com dados reais, atendimento, acesso clínico ou verificação de identidade.

## Fluxo implementado

1. Em `/conta`, criar conta para atendimento próprio (`patient`) ou como responsável (`guardian`). Login por nome de usuário e sessão existente.
2. A conta de responsável guarda nome e e-mail próprios, sem criar um paciente adulto. Uma conta de paciente existente também pode cadastrar responsabilidade, sem alterar seu papel.
3. Cadastrar nascimento autodeclarado do responsável; a API exige idade mínima de 18 anos. Isso não equivale à aferição documental de idade/identidade.
4. Cadastrar nome completo e nascimento do menor e vínculo declarado (mãe/pai ou responsável legal). Sem documentos, CPF ou dados clínicos.
5. Criar `Patient` e `Responsibility` atomicamente. O vínculo nasce `pending`, sem login do menor, autorização terapêutica, prontuário, consulta ou poderes clínicos.
6. Acompanhar os próprios cadastros e pendências em `/conta`. Vários menores por responsável, com paginação de 20 itens. Cada POST representa novo cadastro; após falha de rede, consultar a lista antes de repetir. Não há deduplicação ou identificação nacional entre famílias.

## API e permissões

Sessão ativa e papel `patient` ou `guardian` obrigatórios. `is_staff` não concede acesso a outra família. Profissionais, inclusive staff, não acessam esses endpoints. Respostas privadas têm `Cache-Control: no-store`; escritas exigem CSRF.

| Método e rota | Entrada/saída |
| --- | --- |
| GET `/api/v1/me/guardian/` | `{ "profile": null }` antes do cadastro; depois `profile` contém `birth_date` e `created_at` |
| POST `/api/v1/me/guardian/` | Apenas `birth_date`; retorna 201 com o perfil; 409 se já existir |
| GET `/api/v1/me/minors/` | `count`, `next`, `previous`, `results`; aceita `?page=2` |
| POST `/api/v1/me/minors/` | Apenas `full_name`, `birth_date`, `relationship` (`parent` ou `legal_guardian`); exige perfil de responsável |
| GET `/api/v1/me/minors/{id}/` | Próprio vínculo/cadastro, ou 404 sem revelar registros de outra conta |

Cada item contém `id` **do vínculo**, nome e nascimento do menor, vínculo declarado, `status` e `created_at`. IDs de paciente/responsável, situação administrativa e campos extras são rejeitados. O backend define autoria e cria novo paciente. Sem edição, exclusão, aprovação, associação a paciente existente ou inclusão de segundo responsável nesta entrega.

## Maioridade e preservação

Datas são avaliadas a cada requisição no fuso da aplicação (`America/Sao_Paulo`). No aniversário de 18 anos, listagem e detalhe deixam de expor o cadastro ao responsável, sem excluir o histórico. Para nascimento em 29/02, o cálculo usa 01/03 em ano não bissexto; validar a convenção no desenho jurídico/operacional final. Não há ainda fluxo de assumir conta na maioridade nem representação posterior.

Vínculo pendente permite somente acompanhar metadados do cadastro criado na própria conta. Não reutilizar essa permissão como legitimidade de representante em módulos clínicos. O procedimento de solicitação de prontuário continua sendo o de `minors-care.md`, ainda não implementado.

## Instalação e verificação

Migrações aditivas geradas: `accounts.0002_alter_user_role` e `patients.0001_initial`. Nenhuma conta existente é promovida ou convertida. Sem backfill ou registro desses modelos no Django Admin nesta etapa. Antes de usar no banco local, dentro de `backend/`:

```sh
uv run python manage.py migrate
```

As migrações foram exercitadas em bancos temporários SQLite e PostgreSQL. O banco persistente de desenvolvimento não foi migrado nesta entrega.

Cobertura em `backend/apps/patients/tests.py`: criação e isolamento, campos indevidos, contas profissional/inativa/anônima, idade e fronteiras, maioridade, paginação, imutabilidade, unicidade de vínculo, rollback e CSRF. O teste de ausência de perfil valida JSON real para impedir regressão de resposta vazia.

Verificações da entrega: 90 testes backend (SQLite: 3 testes específicos de PostgreSQL ignorados; PostgreSQL local: todos executados), Ruff e checagem de migrações aprovados. Frontend: lint, typecheck, build, 11 testes públicos HTTP/SSR e 8 testes da agenda aprovados. Os serviços temporários de QA nas portas 3102/8102 foram encerrados; o servidor de desenvolvimento preexistente não foi encerrado.

QA Chromium local, dados fictícios e PostgreSQL temporário: cadastro de conta responsável, login, idade inválida, responsável adulto, idade inválida do paciente, primeiro/segundo menor, recarga, saída e nova família sem registros da outra conta. Larguras 1440, 390 e 320 px; sem rolagem horizontal em 390/320; Tab e foco visível entre campos. Sem auditoria formal de leitor de tela, axe ou outros navegadores.

## Pendências

- Correção com autorização e histórico; prevenção de duplicidade e inclusão de outro responsável sem enumeração de famílias.
- Verificação de idade, identidade e responsabilidade, evidências/retenção e revisão auditável.
- Autorização escrita versionada, avaliação profissional, conflitos e transição à maioridade.
- Vínculo profissional–paciente, reservas e prontuário, com permissões próprias.

Validar bases de tratamento e procedimentos profissionais/jurídicos antes de operar. Este cadastro e os testes não atestam conformidade LGPD/ECA Digital.
