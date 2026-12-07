# Atendimento online de menores — contrato para implementação

Status: fluxo acolhido pelo usuário; o [cadastro inicial](patient-registration.md) foi implementado com vínculo pendente, sem login do menor ou acesso clínico. Verificação, autorização escrita e avaliação profissional ainda não implementadas. Detalhes jurídicos, clínicos e de verificação precisam de validação antes da operação com dados reais. Não constitui parecer jurídico ou certificação de conformidade.

Decisão reafirmada na conversa de 07/12/2026: manter menores no escopo desde o início, em vez de limitar a versão a adultos. Isso não autoriza ativar menores com responsabilidade pendente. A sequência consolidada está no checklist de `clinical-record.md`; a indicação de uma psicóloga para RT não verifica representação nem substitui autorização escrita e avaliação do caso.

## Fluxo adotado para o projeto

Conta do responsável → cadastro separado do menor → verificação do vínculo de responsabilidade → autorização escrita → avaliação de adequação pela psicóloga → atendimento.

Cadastro não libera automaticamente atendimento ou acesso clínico. O menor é o paciente e titular de seus registros; responsável, autor do agendamento e pagador são identidades/funções distintas. Não criar login do menor automaticamente: acesso próprio do adolescente permanece pendente de desenho e validação.

## Registros e controles previstos

- **Responsável:** identidade e contato próprios; não precisa ser cadastrado como paciente para representar o menor.
- **Paciente menor:** identificação e nascimento para determinar faixa etária; não misturar suas consultas com as do responsável.
- **Vínculo de responsabilidade:** responsável, paciente, situação da verificação, evidência mínima necessária, quem verificou e quando, restrições e histórico. Autodeclaração não equivale a vínculo verificado. Método e documentos aceitos ainda serão definidos, evitando coleta excessiva.
- **Autorização de atendimento:** documento escrito associado ao menor, responsável verificado e escopo profissional/serviço; versão do texto, manifestação, data e histórico. O mecanismo eletrônico de comprovação será validado; não pressupor que qualquer checkbox satisfaça a exigência.
- **Avaliação profissional:** registrar decisão sobre adequação da modalidade remota e orientações de privacidade/contingência; permitir encaminhamento quando inadequada. Responsável não entra automaticamente em toda sessão.
- **Bases de tratamento de dados:** documentar finalidade, necessidade e base legal por operação; separar autorização terapêutica, contrato, aviso de privacidade e escolhas opcionais. Não usar um aceite genérico como autorização universal.

O responsável poderá realizar ações operacionais expressamente autorizadas no contrato de agendamento. Permissões para agendar, pagar, remarcar e receber notificações devem ser específicas ao vínculo; não conceder poderes apenas por conhecer o ID do menor. As regras financeiras/cancelamento ainda pendentes continuam bloqueantes para sua implementação.

## Prontuário e materiais restritos

Não implementar uma proibição genérica de acesso do representante legal ao prontuário. A Resolução CFP nº 1/2009, art. 5º, II, assegura acesso às informações do prontuário ao usuário ou representante legal, conforme a orientação do CRP-12 consultada.

Separar o prontuário dos materiais de acesso exclusivo da psicóloga, como protocolos de testes e registros técnicos restritos. Não classificar arbitrariamente toda evolução como material exclusivo para esvaziar o direito de acesso. A classificação de conteúdo deve ser validada pela responsável técnica.

Fluxo de acesso: solicitação → verificação de identidade e legitimidade/restrições → preparação do prontuário/documento correspondente → entrega privada → registro de destinatário, data e conteúdo entregue. Não condicionar o direito ao pagamento ou à identidade de quem contratou. O fluxo não pode servir de negativa automática ou atraso indefinido; prazos, exceções e contestação precisam de validação.

Pedidos em conflitos de guarda, oposição de outro responsável, restrições judiciais ou suspeita de violência seguem análise profissional/jurídica e procedimentos de proteção. Não assumir que o primeiro responsável cadastrado seja o único legitimado, nem liberar dados a qualquer familiar. O sistema deve encaminhar situações excepcionais sem decidir disputas de guarda.

## Maioridade, revogação e continuidade

Ao completar 18 anos, encerrar o acesso derivado exclusivamente da condição de responsável por menor; não excluir prontuário, histórico ou obrigações de guarda. A pessoa atendida deve poder assumir seu acesso mediante verificação de identidade. Representação posterior exige fundamento próprio validado.

Mudanças ou contestação do vínculo e retirada de autorização não apagam registros anteriores. Suspender poderes incompatíveis com a situação atual e encaminhar continuidade do cuidado à profissional; não produzir cancelamento, estorno ou encerramento clínico automático sem política aprovada.

Modelar vínculos individualmente para suportar vários menores e mais de um responsável sem compartilhar permissões entre famílias. Procedimentos de inclusão de um segundo responsável, alteração de guarda e divergências continuam sujeitos à validação.

## Critérios de aceite para a implementação futura

1. Responsável A não consegue listar, alterar ou obter documentos de menor vinculado somente a B, mesmo com ID válido.
2. Vínculo pendente/rejeitado não libera atendimento regular; exceções de proteção/urgência seguem procedimento humano validado, não simples bloqueio sem orientação.
3. Autorização de um menor ou serviço não autoriza outro; versões e autoria permanecem auditáveis.
4. Menor e responsável mantêm históricos distintos; pagar não concede acesso clínico.
5. Representante legitimado consegue solicitar e receber prontuário pelo fluxo definido; materiais exclusivos não são incluídos indevidamente nem usados para ocultar o prontuário.
6. Financeiro e suporte não recebem acesso clínico amplo; decisões administrativas de vínculo não precisam expor conteúdo da sessão.
7. A maioridade revoga acesso derivado do vínculo infantil em toda requisição, inclusive sessão antiga e novos downloads; testar a fronteira de data e o fuso definido no contrato.
8. Documento privado não é servido por URL pública; nenhum conteúdo clínico, credencial ou comprovante de identidade aparece em logs, localStorage ou notificações.
9. Alteração concorrente de vínculo/autorização não deixa uma permissão revogada utilizável; testar no banco local adotado.
10. Cadastro, pendência, correção, revisão e acesso a documentos têm testes de navegador com dados sintéticos em desktop/celular e teclado.

O incremento inicial tem testes de isolamento entre famílias, vínculo pendente, ausência de login do menor e corte de acesso aos metadados na maioridade, descritos em `patient-registration.md`. Os critérios clínicos, documentais e de representação acima permanecem futuros; esses testes não comprovam o fluxo completo.

## Base normativa consultada na conversa

- Código de Ética, arts. 8º e 13, e Resolução CFP nº 13/2022: autorização para atendimento continuado/psicoterapia e comunicação aos responsáveis. [Orientação CRP-12 sobre crianças e famílias](https://site.crpsc.org.br/atendimento-a-criancas-adolescentes-e-suas-familias/), atualizada em 11/07/2025.
- Resolução CFP nº 9/2024: adequação e responsabilidade no atendimento remoto. [Orientação CRP-12 sobre atendimento online](https://site.crpsc.org.br/perguntas-frequentes/atendimento-online), atualizada em 03/06/2025.
- Resolução CFP nº 1/2009, art. 5º, II: acesso ao prontuário, conforme orientação CRP-12 acima. Validar classificação e procedimentos com a responsável técnica.
- LGPD e [Enunciado ANPD nº 1/2023](https://www.gov.br/anpd/pt-br/assuntos/noticias/anpd-divulga-enunciado-sobre-o-tratamento-de-dados-pessoais-de-criancas-e-adolescentes): melhor interesse e análise das bases legais, inclusive para dados sensíveis.
- [Lei nº 15.211/2025 — ECA Digital](https://planalto.gov.br/ccivil_03/_ato2023-2026/2025/lei/l15211.htm) e [orientações ANPD](https://www.gov.br/anpd/pt-br/assuntos/eca-digital), página atualizada em 26/11/2026: avaliar obrigações aplicáveis à plataforma, aferição de idade e supervisão compatível com o sigilo clínico. Essa avaliação ainda não foi concluída.

São referências para requisitos, não análise exaustiva de vigência ou de todas as normas aplicáveis. Antes de implementar, validar enquadramento da plataforma/RT, regras de assinatura, guarda, representação, solicitações de acesso, proteção em crises e acesso próprio do adolescente.
