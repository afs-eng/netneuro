# Aviso de privacidade — rascunho para revisão

**NÃO APROVADO · NÃO PUBLICADO · SEM VIGÊNCIA**

Identificador interno: `privacidade-rascunho-01`. Documento de trabalho, não aviso
vigente nem autorização para tratar dados reais. A homologação atual deve usar
somente dados fictícios.

> A revisão jurídica e profissional deverá confirmar o inventário de dados, as
> responsabilidades e os procedimentos operacionais. Não há declaração de
> conformidade LGPD por meio deste rascunho.

## 1. Responsáveis e contato

**Pendentes:** identidade da pessoa jurídica, CNPJ, endereço, canal de privacidade,
responsáveis pelo atendimento a titulares e papel de cada parte no tratamento.
Confirmar separadamente as operações da plataforma e das profissionais; não
presumir que todas as profissionais sejam operadoras da plataforma ou que exista
um único controlador para todo o ciclo clínico.

## 2. Dados e finalidades a confirmar

O inventário abaixo parte das funcionalidades documentadas e deverá ser validado
antes da publicação. Não é autorização para coletar todas essas categorias de
todas as pessoas.

| Categoria | Finalidade proposta ou observada | Limite a preservar |
| --- | --- | --- |
| Conta, contato e autenticação | Cadastro, acesso, recuperação e avisos operacionais | Não divulgar senhas, códigos de acesso ou existência de contas a terceiros |
| Dados cadastrais do paciente | Identificação e gestão do cadastro | Minimização e acesso pelo titular ou vínculo autorizado |
| Dados profissionais e CRP | Perfil, revisão cadastral e apresentação pública de campos definidos | Conferência administrativa não significa validação automática pelo conselho |
| Agenda, vínculo e consulta | Disponibilidade, reserva e acompanhamento dos estados | Não publicar identidade de pacientes na agenda pública |
| Referências e estados de pagamento | Cobrança de teste, conciliação e conferência | Sandbox não representa operação financeira real |
| Conclusão e remuneração | Registro auditável do término e conferência financeira | Administração financeira não recebe conteúdo clínico indiscriminado |
| Dados clínicos sensíveis | Núcleo de prontuário adulto somente em desenvolvimento | Não habilitado para operação remota/dados reais pela entrega atual |
| Dados de responsável e menor | Cadastro separado e verificação futura do vínculo | Cadastro não habilita atendimento; análise própria antes de qualquer ativação clínica |
| Registros técnicos e comunicações | Operação, investigação de falhas e segurança | Evitar segredos, conteúdo clínico e dados pessoais desnecessários nos logs |

No fluxo individual Asaas implementado, o CPF informado pelo titular pode ser
usado pelo backend para criar o cliente de teste; o vínculo é reutilizado em novas
cobranças. Isso precisa ser explicado no aviso final com os detalhes contratuais
do provedor e a retenção efetiva. Não prometer ausência de CPF em todos os sistemas
apenas porque um fluxo local não o guarda em claro.

## 3. Bases legais e escolhas

**Pendente de avaliação jurídica:** mapear para cada finalidade sua base legal,
necessidade, dados envolvidos e salvaguardas. Dados sensíveis e dados de crianças
e adolescentes exigem análise específica. Não presumir que a aceitação deste
aviso autorize todo tratamento ou elimine deveres de proteção.

Se alguma finalidade depender de consentimento, ela deverá ser apresentada
separadamente, com escolha específica e informação sobre como revogar. Ciência
do aviso, concordância com termos, autorização de atendimento, divulgação de
telefone e publicidade não são a mesma manifestação. A revogação também não
implica apagamento automático de registros sujeitos a outra obrigação válida.

## 4. Destinatários e serviços externos

A versão final deverá identificar destinatários, finalidades, categorias de dados
compartilhadas e responsabilidades. O projeto documenta integrações de teste com
PayPal e Asaas e uso de provedor de e-mail; isso não prova contratação ou adequação
para operação real. Hospedagem e banco também deverão constar no inventário.

O contato WhatsApp atual é externo e manual, com acesso ao telefone condicionado
ao fluxo da consulta; não equivale a integração de mensagens automatizadas.
Videoconferência e armazenamento fiscal privado não estão habilitados. R2 e notas
fiscais permanecem pausados, sem autorização de envio de arquivos nesta etapa.

Confirmar países/localizações de tratamento, suboperadores e eventual transferência
internacional e mecanismo aplicável. Não afirmar armazenamento exclusivamente no
Brasil ou ausência de transferências sem evidência contratual e técnica.

## 5. Cookies e armazenamento no dispositivo

O acesso autenticado usa sessão e proteção contra requisições indevidas. Os nomes,
finalidades, duração e configuração dos cookies efetivamente usados precisam ser
inventariados antes da publicação do aviso.

A aplicação não deve guardar credenciais de autenticação, documentos reais ou
dados clínicos em localStorage. A demonstração possui dados fictícios e não é uma
sessão autenticada. Não afirmar ausência de rastreamento em todos os fornecedores
sem verificar as páginas publicadas e as ferramentas contratadas. Eventuais usos
não essenciais precisam de avaliação própria, não de autorização genérica.

## 6. Retenção, encerramento e exclusão

**Pendente:** estabelecer prazos e fundamento por categoria, incluindo cadastro,
registros profissionais/clínicos, agendamentos, registros financeiros, e-mails,
logs e backups. Definir quem executa exclusão ou anonimização, como verifica sua
conclusão e quais obrigações justificam retenção.

Não prometer eliminação imediata e integral por exclusão da conta, retenção eterna
ou um prazo único para todos os dados. Encerrar acesso e eliminar registros são
operações distintas. Registros clínicos precisam de avaliação profissional e de
custódia antes de uma política operacional.

## 7. Direitos e solicitações

O aviso final deverá informar como solicitar confirmação de tratamento, acesso,
correção e os demais direitos aplicáveis, inclusive informações sobre compartilhamento
e consentimentos. As condições de cada pedido dependem do tratamento e da lei.

Definir canal, verificação proporcional de identidade, atendimento ao representante,
registro da solicitação e resposta. Não solicitar prontuários ou documentos
sensíveis por canal público para comprovar identidade. Atualmente este rascunho
não habilita exportação, exclusão automática ou um portal de direitos.

## 8. Segurança e incidentes

O projeto possui controles de autenticação e autorização e separa acesso clínico
de funções financeiras; esses controles precisam de revisão e operação contínuas.
Nenhum serviço é descrito como invulnerável. Backups, restauração, retenção,
monitoramento e resposta a incidentes exigem procedimentos e evidências próprios.

Antes da operação real, aprovar o procedimento de incidentes, avaliação de risco
e comunicações exigíveis. Não publicar prazo contratual de resposta ou promessa
de recuperação sem capacidade operacional confirmada.

## 9. Alterações deste aviso

Uma versão aprovada deverá indicar conteúdo preservado e data de vigência. Na
primeira etapa técnica planejada, a conta receberá aviso informativo sem bloqueio
de seus fluxos por falta de ciência. Não converter a navegação em consentimento.
Mudanças de finalidade, fundamento ou compartilhamento exigem nova avaliação,
não apenas troca de um número de versão.
