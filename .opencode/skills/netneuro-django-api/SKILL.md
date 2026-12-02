---
name: NetNeuro Django API
description: Use ao criar ou revisar modelos Django, endpoints DRF, autenticação, permissões, consultas PostgreSQL ou tarefas Celery no backend da NetNeuro.
---

# API Django / DRF

## Fluxo

1. Leia `backend/pyproject.toml`, os modelos, serializers, views e testes afetados. Confirme as versões pelo `backend/uv.lock`.
2. Identifique o ator, os dados públicos, os campos privados e o vínculo exigido para cada operação. Carregue também `netneuro-security` para autenticação, documentos ou conteúdo clínico.
3. Consulte documentação com Context7 para dúvidas de Django 5.2/DRF 3.16; confira versão e fonte antes de copiar exemplos.
4. Defina o contrato mínimo da API e os testes de sucesso, acesso negado e validação antes da implementação.

## Regras

- Preserve `AUTH_USER_MODEL`; não substitua o usuário customizado já migrado.
- Endpoints são autenticados por padrão; `AllowAny` exige justificativa e serializer público explícito.
- Filtre o queryset por usuário e vínculo. Não confie apenas em IDs enviados pelo cliente ou no campo `role`.
- Separe serializers de leitura pública e escrita privada. Não use `fields = '__all__'` em dados de usuários.
- Não aceite campos administrativos como `is_staff`, aprovação, verificação do CRP ou valores de repasse em cadastros públicos.
- A conta da profissional deve estar ativa, com papel correto e aprovação válida antes da publicação.
- Mantenha sessões e CSRF coerentes com o proxy de origem única. Não use `csrf_exempt` como solução de integração.
- Use migrations, constraints e transações para invariantes. Em reservas, proteja também sobreposição e concorrência; apenas comparar horários no frontend não resolve.
- Use `select_related`/`prefetch_related` quando apropriado e paginação em listagens.
- Dispare tarefas relacionadas a gravações com `transaction.on_commit`; tarefas devem tolerar retries sem duplicar efeitos.
- Registre horários com timezone e apresente a referência de Brasília quando aplicável.

## Validação

Execute Ruff, testes da app afetada, suíte geral e verificação de migrações. Use PostgreSQL para validar constraints e concorrência. Não gere migrações apontando para produção nem aplique mudanças destrutivas sem aprovação.

Referências oficiais: https://docs.djangoproject.com/en/5.2/ e https://www.django-rest-framework.org/.
