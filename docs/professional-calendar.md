# Agenda da área profissional

## Escopo e direção

A pedido do usuário, somente a agenda em `/profissional` foi redesenhada com referência de interação ao Google Agenda: grade semanal, trilho de horas, navegação por datas, minicalendário lateral, visualização diária e edição por blocos. Não existe integração com o Google. O calendário público não foi alterado.

O trabalho principal é consultar e configurar períodos de disponibilidade, não simular consultas confirmadas. A primeira seção da área autenticada agora é a agenda; perfil e situação administrativa continuam abaixo. A largura foi ampliada para comportar sete colunas. Direção: ferramenta de uso diário, discreta, com linhas leves e cores semânticas; roxo para recorrência, verde para dia especial e hachura para bloqueio, sempre acompanhados por texto.

Alvos: desktop 1440 × 900 e celular 390 × 844; reflow adicional em 320 e 768 px. A semana pode ser deslizada dentro da grade no celular; a opção **Dia** mostra uma coluna sem rolagem horizontal. Sem nova dependência.

## Contrato implementado

- Clicar em espaço vazio ou **+ Disponibilidade** abre o editor. Clicar em bloco edita aquela faixa.
- **Somente nesta data** preserva as demais faixas daquele dia e cria/atualiza uma exceção completa. **Toda semana neste dia** altera a rotina recorrente e preserva exceções.
- O escopo fica explícito e não pode ser trocado ao editar um bloco existente. Para mudar seu escopo, remova e crie outra faixa.
- **Bloquear este dia** salva exceção vazia. **Restaurar rotina** remove a exceção daquela data. Remover a última faixa de uma exceção deixa o dia bloqueado; não restaura a rotina silenciosamente.
- A seleção de dias especiais permite localizar todas as exceções cadastradas, inclusive fora da semana visível.
- Cada gravação usa o endpoint privado existente, com sessão, CSRF e `revision`. A visualização só muda após resposta de sucesso; uma data criada no editor passa a ser selecionada ao salvar.
- Falha de validação ou rede mantém os campos para correção. HTTP 409 impede novas gravações até recarga e orienta a anotar os campos. Perfil suspenso mantém consulta/navegação e bloqueia edição.
- O editor usa diálogo nativo modal, título/descrição, foco inicial no horário, ciclo de Tab/Shift+Tab, Escape e retorno de foco ao acionador quando ele continua disponível.
- Preferências de duração e intervalo continuam no componente existente, em seção expansível. Falha ao carregá-las não remove a grade de disponibilidade.

As faixas são janelas de trabalho, não atendimentos individuais. O Django continua responsável pelos limites, sobreposições, duração/intervalo, autorização e publicação. Não foram adicionados pacientes aos blocos, reservas, arrastar/redimensionar, sincronização externa ou regras financeiras. Não há persistência de agenda em localStorage.

## Arquivos

- `frontend/src/components/professional-availability-editor.tsx`: carga/gravação privada, navegação, editor e mensagens.
- `frontend/src/components/professional-calendar-board.tsx`: grade temporal e blocos.
- `frontend/src/components/professional-calendar.module.css`: estilos restritos à agenda profissional.
- `frontend/src/lib/professional-calendar.ts`: montagem imutável dos documentos e datas semanais.
- `frontend/tests/professional-calendar.test.mjs`: oito regressões das transformações.

## Verificação

- `npm run test:calendar`: requer Node.js 24 para executar o TypeScript com remoção nativa dos tipos; não instala pacotes. O Node pode emitir aviso `MODULE_TYPELESS_PACKAGE_JSON` ao importar o helper; não altera o resultado dos testes nem exige mudar o tipo de módulo do projeto.
- Verificação geral na raiz: `npm run lint`, `npm run typecheck`, `npm run build`, `npm run test:public`, `git diff --check`.
- Testes de navegador com frontend temporário em 3102 e API sintética em 8101, sem cookies pessoais, contas reais ou acesso ao banco. O servidor do usuário em 3000 não foi parado.
- Criação de exceção manteve as duas faixas recorrentes daquele dia; edição semanal preservou outros dias e exceções. Bloqueio/restauração exercitados, além de recarga, seleção de data, navegação e alternância Semana/Dia.
- Estados observados: carregamento, vazio, erro de leitura, falha parcial das preferências, sucesso, validação rejeitada, conflito de versão, perfil suspenso e acesso de paciente sem agenda profissional.
- Semana e Dia sem overflow do documento em 320, 390, 768 e 1440 px; rolagem semanal fica contida na grade.

Artefatos locais em `.opencode/artifacts/playwright/prof-calendar-*`, ignorados pelo Git. O registro JSON acompanha as observações e as capturas em desktop/mobile. As fixtures verificam apresentação e montagem das requisições, não provam autorização ou gravação em Django. Não houve mudança de backend ou migrações.

Não foram executados leitor de tela, axe, Safari/Firefox ou medição formal de desempenho. A inspeção de teclado e contraste é pontual, não uma certificação de acessibilidade. O aceite estético cabe ao usuário; não há baseline visual automatizada aprovada.

### Autoavaliação

| Eixo | Nota | Evidência / melhoria |
| --- | --- | --- |
| Precisão | 4/5 | Blocos representam disponibilidade e o contrato privado foi preservado; faltou repetir a gravação contra Django real nesta entrega. |
| Completude | 4/5 | Grade, edição, repetição, exceções e bloqueio implementados; não inclui arrastar/redimensionar ou integração Google. Consultas reservadas continuam pendentes e não foram simuladas. |
| Clareza | 4/5 | Escopo de repetição explícito no editor; a distinção entre disponibilidade e consulta ainda depende de avisos enquanto reservas não existem. |
| Acionabilidade | 4/5 | Edição e regressões executáveis; testes de navegadores adicionais permanecem necessários. |
| Concisão | 4/5 | Helpers e CSS isolados; o componente de edição pode ser subdividido caso ganhe novos fluxos. |

Média: 4,0/5. Prioridades: colher retorno visual do usuário, ampliar testes de acessibilidade/navegadores e tratar reservas reais em uma etapa própria. A autoavaliação não substitui o aceite do usuário.
