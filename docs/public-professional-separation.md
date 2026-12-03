# Site público e área profissional

## Contrato da entrega

- **Paciente:** `/` deve comunicar a proposta, oferecer busca e mostrar perfis aprovados, sem seletor de papéis ou dados demonstrativos. A ação principal é conhecer uma psicóloga. Nome, CRP, especialidade e abordagem precedem a apresentação.
- **Profissional:** `/profissional` oferece cadastro/login, perfil e situação administrativa, preferências de duração/intervalo e disponibilidade semanal com exceções. Reservas, videochamada e financeiro permanecem em implantação, sem ações fictícias.
- **Paciente autenticado:** `/conta` preserva a sessão e oferece retorno ao catálogo. Não mostra histórico fictício nem acessa dados de profissionais pendentes.
- **Demonstração:** `/demonstracao` preserva o protótipo antigo, isolado dos fluxos reais.
- **Referência visual local:** tokens sálvia/verde e botão shadcn existentes. Tom acolhedor no site e objetivo no painel. Sem fotos inventadas: cartões usam a inicial do nome.
- **Viewports-alvo:** 390×844 e 1440×900. Navegação e filtros devem quebrar linha; cartões em uma coluna no celular. Nomes e apresentações longas podem quebrar palavras. Controles principais têm área mínima de 44 px.
- **Limites:** noindex mantido, sem novas dependências, alterações de provedores, publicação ou deploy.

## Estados e recuperação

| Estado | Gatilho | Feedback e ação |
| --- | --- | --- |
| Carregando | Navegação ou consulta da sessão/perfil | Mensagem de progresso; requisição privada abortada ao desmontar o componente |
| Vazio | Catálogo sem resultados | Distingue filtros sem resultado de ausência de perfis publicados; permite limpar filtros |
| Erro | API indisponível ou resposta inválida | Mensagem própria, sem fallback fictício; botão de recarga |
| Parcial | Perfil sem apresentação | Mostra dados disponíveis e informa a ausência; não inventa biografia |
| Sucesso | Perfis carregados ou sessão autenticada | Links para perfil público ou área correspondente; sem prometer reserva |
| Permissão | Conta do outro papel ou perfil indisponível | Link para área correta; Django nega o endpoint privado e omite perfis não públicos |

## Dados e autorização

`GET /api/v1/me/professional/` usa exclusivamente o usuário autenticado. IDs enviados por query string não selecionam outro perfil. Papel administrativo por si só não concede acesso. Situação da revisão, versão e data da conferência do CRP são privadas; não foram adicionadas ao serializer público.

`PATCH` no mesmo endpoint permite editar nome público, especialidade, abordagem e apresentação, com CSRF e `revision` obrigatórios. Alterações efetivas incrementam a versão e retornam à análise; sem alterações, não despublicam o perfil. CRP, usuário e campos administrativos são rejeitados; perfis suspensos não editam. Bloqueio transacional e verificação da versão impedem sobrescrita concorrente; HTTP 409 orienta a recarregar, preservando o texto no formulário para cópia manual. O Django Admin também confere a versão revisada antes de salvar ou aprovar.

`GET/PATCH /api/v1/me/professional/scheduling/` consulta e grava somente as preferências da profissional da sessão. A duração é escolhida por ela entre 50 e 60 minutos e o intervalo entre 15 e 30, em minutos inteiros, sem valores presumidos. Antes da primeira configuração, a leitura retorna valores nulos e versão zero; não cria registro. O PATCH exige ambos os valores e a versão atual. Constraints no banco restringem as faixas; o bloqueio do perfil também protege duas configurações iniciais simultâneas. As preferências têm versão própria, não mudam a aprovação do perfil e não aparecem no catálogo. Perfis pendentes podem configurar; suspensos apenas consultar. A disponibilidade e sua consulta pública estão descritas em [availability.md](availability.md); reservas reais ainda não existem.

Catálogo e perfil público consultam a API no servidor com `no-store`, sem cookies ou credenciais. O cliente não escolhe quais profissionais estão aprovadas: o filtro permanece no Django. Links de paginação são reconstruídos localmente, sem navegar para URLs arbitrárias recebidas da API.

## Verificação executada

- 69 testes Django: SQLite isolado (66 passaram e 3 testes de concorrência foram ignorados por exigir bloqueio de linhas) e PostgreSQL local de desenvolvimento (69 passaram, incluindo edições simultâneas de perfil e primeiras configurações simultâneas de preferências e disponibilidade), com banco de teste separado. As faixas de duração/intervalo são verificadas na API e nas constraints do banco; rotina semanal, exceções e geração de horários também têm testes.
- 9 testes HTTP/SSR com API fictícia local: catálogo, filtros, paginação, detalhe, perfil ausente, entradas separadas, agenda por data, ausência de cookies encaminhados, vazio, resposta inválida e falha do serviço. Comando: `npm run build`, depois `npm run test:public`.
- Ruff, lint, TypeScript, build e `makemigrations --check --dry-run`.
- Playwright tentou iniciar, mas o Chromium falhou por ausência de `libnspr4.so`. **Revisão visual em desktop/celular e interação React não validadas.** Testes HTTP não simulam teclado nem hidratação.

## Pendências

Reservas transacionais, pagamentos, atendimento por vídeo e documentos não fazem parte desta entrega. Histórico detalhado de revisão e notificações também permanecem pendentes. Revisar a interface nos dois viewports e os fluxos autenticados no navegador assim que as dependências estiverem disponíveis, sem usar dados pessoais reais.
