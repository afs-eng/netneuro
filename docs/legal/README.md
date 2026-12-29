# Termos, privacidade e registros de aceite

## Estado desta etapa — 28/12/2026

**Rascunhos internos para revisão. Não são documentos aprovados nem publicados.**
Não inserir estes arquivos no cadastro ou solicitar sua aceitação como condição de
uso. Não constituem parecer jurídico, comprovação de conformidade ou autorização
para tratar dados reais. Trechos marcados como pendentes precisam ser resolvidos
antes de qualquer ativação. A data desta pasta não é data de vigência.

Decisões do operador nesta sessão:

1. Preparar rascunhos de termos e privacidade para revisão.
2. Quando existirem documentos aprovados, avisar contas sem registro da versão
   vigente, **sem bloquear os fluxos existentes** nesta primeira implementação.

| Documento | Público proposto | Estado |
| --- | --- | --- |
| [Termos de uso](termos-rascunho.md) | Paciente adulto e responsável por conta | Rascunho interno |
| [Aviso de privacidade](privacidade-rascunho.md) | Titulares cujos dados sejam tratados | Rascunho interno |
| Condições profissionais | Psicólogas | Não redigidas; exigem instrumento próprio |

As condições profissionais precisam disciplinar vínculo contratual, deveres,
custódia, remuneração e desligamento. Não aplicar os termos do paciente como
substituto desse instrumento. A visualização administrativa de documentos não
representa aceite em nome de pacientes ou profissionais.

## Pendências para aprovação

- Identificação da pessoa jurídica, CNPJ, endereço e canais de atendimento e
  privacidade; confirmar quem é o controlador em cada operação e a relação com as
  profissionais, sem presumir controlador único ou mera operação por terceiros.
- Política de cancelamento, remarcação, ausência e reembolso, com análise dos
  direitos aplicáveis; a existência de um botão não define uma regra contratual.
- Governança clínica, responsabilidade técnica, custódia e retenção dos registros.
- Inventário de dados, bases legais por finalidade e categorias de titulares;
  tratamento de menores exige avaliação própria, não um checkbox genérico.
- Provedores efetivamente contratados, localização do tratamento, transferências
  internacionais, salvaguardas e prazos de retenção, inclusive backups.
- Definir canal e procedimento de direitos dos titulares, verificação proporcional
  de identidade e resposta a incidentes. Não prometer prazos operacionais que ainda
  não possam ser cumpridos.
- Revisão jurídica e profissional, aprovação explícita do operador e versão final
  preservada de cada documento antes da implementação de sua publicação.

## Contrato proposto para a próxima implementação

Este contrato é uma **proposta técnica**, não funcionalidade disponível. Não foram
criados modelos, migrações, endpoints, telas de aviso ou registros de aceite.

### Documentos e versões

- Cada documento terá tipo, público, identificador de versão, conteúdo preservado,
  estado de publicação e instante de vigência. O identificador apontará para o texto
  exato exibido; não será apenas uma string de versão enviada pelo navegador.
- Rascunho não é documento vigente e nunca poderá receber aceites. A implantação
  não publicará documentos por padrão, nem criará versões aprovadas por migração.
- Versão publicada não terá seu conteúdo alterado. Correções exigirão nova versão;
  retirar uma versão da vigência não apagará o histórico de quem a recebeu/aceitou.
- A aprovação/publicação dependerá de autorização específica. Nesta fase não há
  editor, upload, geração automática ou publicação de documentos pela gestão.
- A política de reserva existente (`policy_version`) continuará separada destes
  documentos; não será interpretada como aceite geral de termos ou privacidade.

### Manifestação do titular

- Termos: ação afirmativa de concordância com uma versão identificada, sem caixa
  previamente marcada e sem aceitar por visita, login ou continuação da navegação.
- Aviso de privacidade: registro separado de ciência, se adotado após revisão;
  ciência não será chamada de consentimento geral para tratamento de dados.
- Consentimentos específicos, quando necessários, terão finalidade e escolhas
  próprias, inclusive procedimento de revogação. Marketing, dados sensíveis,
  autorização clínica e atendimento de menores não serão agregados ao aceite dos
  termos. A base legal de cada tratamento ainda precisa ser definida e revisada.
- A conta autenticada poderá registrar apenas sua própria manifestação. Não haverá
  aceite implícito por pagamento, confirmação administrativa ou criação da conta.
- Serão registrados titular autenticado, documento/versão, tipo de manifestação e
  horário do servidor. Não coletar IP, user-agent ou outros identificadores extras
  por rotina: eventual necessidade exige finalidade e retenção justificadas.
- Reenvio da mesma manifestação será idempotente. Uma versão antiga enviada após
  troca da vigente não será atribuída silenciosamente à nova versão: informar o
  conflito e pedir nova leitura/ação explícita.
- Não preencher aceites retroativos para contas antigas. O registro da conta de um
  responsável não provará representação legal, autorização clínica do menor ou
  concordância de uma profissional com um contrato diferente.

### Aviso sem bloqueio

- Somente documentos aprovados, vigentes e aplicáveis ao público poderão gerar
  aviso. Sem documento publicado, não haverá pendência fictícia ou chamada para
  aceitar rascunho.
- Após login, exibir aviso não modal com documento, versão, acesso ao texto e ação
  explícita correspondente. A pessoa poderá continuar usando a conta sem clicar.
- O aviso poderá reaparecer enquanto não houver manifestação; não gravar dispensa
  ou estado de aceite em localStorage. Não usar modal obrigatório ou redirecionamento
  que impeça acesso a consultas já existentes, novas reservas, extrato ou prontuário
  já autorizado. Regras atuais de autorização permanecem em vigor.
- Cadastro, login e reservas não receberão uma nova exigência de aceite nesta fase.
  A API de aceites não poderá servir como nova permissão clínica ou financeira.
- API indisponível não significará aceite nem recusa. Exibir possibilidade de tentar
  novamente, sem derrubar o restante da conta e sem inventar estado confirmado.

### Critérios de aceitação previstos

| ID | Dado / Quando / Então | Verificação futura |
| --- | --- | --- |
| ACE-01 | Só existem rascunhos; ao consultar documentos aplicáveis, nenhum é oferecido para aceite | API e tela sem aviso |
| ACE-02 | Há versão aprovada aplicável sem manifestação; ao entrar, aparece aviso sem bloquear a navegação | API, desktop, celular e teclado |
| ACE-03 | Titular manifesta concordância/ciência; então apenas sua conta e a versão exibida são registradas | API própria, outro usuário, anônimo e CSRF |
| ACE-04 | Mesma ação é repetida ou simultânea; então existe um único registro equivalente | PostgreSQL, unicidade e concorrência |
| ACE-05 | Versão vigente muda durante a leitura; ao enviar a anterior, não se aceita a nova automaticamente | Teste de conflito e nova leitura |
| ACE-06 | Versão publicada é substituída; então conteúdo e manifestações anteriores permanecem consultáveis ao titular | API de histórico e preservação |
| ACE-07 | Conta antiga nunca se manifestou; então não existe aceite fabricado e os fluxos existentes continuam disponíveis | Cadastro, login, reserva, consulta e extrato |
| ACE-08 | Usuário apenas lê privacidade; então não existe consentimento genérico, clínico ou de marketing | API, textos e controles separados |
| ACE-09 | Consulta usa política de reserva; então o registro não conta como aceite dos termos gerais | Regressão de reservas |
| ACE-10 | Serviço de documentos falha; então aviso trata erro sem bloquear a conta ou confirmar manifestação | Interação com falha simulada |

## Verificação desta entrega documental

Revisados os modelos atuais de conta, a documentação de autenticação, o estado de
retomada e as regras financeiras pertinentes. `git diff --check` deve ser executado
antes da entrega. Não há teste de aplicação novo nesta etapa: os cenários acima são
critérios futuros, não testes executados. Não houve acesso a dados reais, consulta
externa, publicação, migração ou alteração de acesso.
