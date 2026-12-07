---
name: netneuro-crp-verification
description: Use ao investigar fontes oficiais para consulta de CRP ou desenvolver revisão cadastral, confirmação de identidade, evidências, revalidação e elegibilidade profissional na NetNeuro.
compatibility: opencode
---

# NetNeuro — verificação de CRP

## Escopo antes da execução

1. Leia `AGENTS.md`, `README.md` e o estado do Git na raiz do projeto. Preserve mudanças existentes.
2. Distinga o pedido: avaliar fontes, planejar um incremento ou implementar um incremento autorizado. Carregar esta skill não autoriza implementar o módulo inteiro, consultar registros pessoais, mudar publicação, bloquear profissionais ou executar deploy.
3. Para mudanças de backend, carregue `netneuro-django-api` e `netneuro-security`; para interface ou testes, as skills locais correspondentes. Reutilize arquitetura e infraestrutura existentes. Não presuma hospedagem, provedor, endpoint ou modelo ainda não adotado.
4. Consulte [o guia de implementação](references/implementation.md) ao desenhar persistência, elegibilidade, revalidação ou testes. Ele contém propostas, não políticas aprovadas.

Critério: escopo solicitado e limites do incremento explícitos antes de editar o sistema.

## Investigar fontes oficiais

- Parta de https://cadastro.cfp.org.br/ e do portal de dados abertos indicado pelo usuário. Siga os links da página oficial até o contrato efetivamente publicado.
- Examine operações, servidores, parâmetros, respostas, situação cadastral, cobertura regional/nacional, atualidade, termos, autenticação e limites. Uma descrição de coleção não comprova um endpoint individual.
- Evidência já observada nesta conversa: o contrato CRP 01 em https://transparencia.cfp.org.br/wp-content/themes/transparencia/inc/swagger/arquivos-swagger/swagger_psicologa_01.yaml documentou concursos, testes, quantitativos por regional e página de denúncia, sem consulta individual por inscrição. Reconfirme ao retomar; isso não prova ausência de qualquer outra API do CFP.
- Uma consulta individual útil precisa identificar inequivocamente regional, número/tipo de inscrição e situação explícita. HTTP 200, nome parecido, número bem formatado ou presença em estatística não provam inscrição ativa.
- Teste registros somente com dados oficiais de teste ou autorização específica do titular. Não envie dados pessoais a MCPs/serviços externos por rotina; não crie fixtures a partir de pessoas reais.
- Respeite permissões e limites. Não contorne CAPTCHA, login, bloqueios, negativas ou controles antiabuso. Endpoint visível no navegador não comprova autorização de integração; não faça scraping ou enumeração massiva.

Critério: relatar o que foi efetivamente confirmado, a fonte, a cobertura e o que falta. Não inventar respostas, contratos ou credenciais.

## Decidir a modalidade

- API individual documentada, autorizada e suficiente: propor adapter no backend; habilitar somente após implementação, teste de contrato autorizado e aceite operacional.
- API agregada, insuficiente, inacessível ou sem permissão: manter revisão administrativa no Cadastro Nacional/CRP competente e registrar limites. Não tratar indisponibilidade como irregularidade.
- Sem confirmação de API: automação permanece desabilitada/ausente. Não adicionar flags ou variáveis apenas por carregar esta skill.
- Separar **inscrição**, **identidade do titular**, **aprovação interna** e **elegibilidade**. Nenhuma substitui as outras. Nome compatível é apenas indício auxiliar; não decidir titularidade, validade ou elegibilidade com LLM.

## Preservar o sistema atual

- Hoje `backend/apps/professionals/models.py` mantém `Professional.crp`, `review_status`, `crp_verified_at` e `revision`. `crp_verified_at` registra conferência administrativa, não integração automática ou prova autônoma de identidade.
- Não reinterpretar dados antigos como verificações automáticas, identidade confirmada ou evidência vigente. Reconfira modelos, serviços e testes antes de planejar migração aditiva.
- Ainda não há reservas, checkout ou salas reais. Não criá-los como efeito colateral de uma tarefa de CRP, nem declarar integração com módulos inexistentes.
- Novos prazos de validade, selo público, múltiplas inscrições, bloqueio de legado e critérios de identidade exigem decisão explícita. Os números 7/14/3 dias da referência original não são exigências do CFP nem regras aprovadas da NetNeuro.
- Falha técnica não deve cancelar consultas, estornar pagamentos ou interromper sessão. Restrição impeditiva confirmada demanda análise tempestiva e procedimento aprovado, sem permitir exercício irregular.

## Entrega e verificação

- Investigações: apresente contrato observado, limites e recomendação, distinguindo fatos de propostas; atualização documental não comprova integração.
- Implementações autorizadas: entregue o incremento funcional com testes e descreva o que permanece pendente. Só indique verificação real quando uma consulta autorizada tiver sido realizada e sustentado o resultado.
- Registre descoberta e contrato em `docs/crp-verification/` quando houver trabalho de integração autorizado; crie apenas os documentos necessários. Não copie informações de `aux/` por rotina.
- Rode os comandos do `AGENTS.md` para arquivos alterados; concorrência, constraints e transações exigem PostgreSQL local de desenvolvimento. Use apenas fixtures sintéticas. Não declarar testes sugeridos como executados.
- Não apresentar conferência pela NetNeuro como certificação do CFP ou garantia de competência clínica. Não afirmar conformidade LGPD porque esta skill foi seguida.
