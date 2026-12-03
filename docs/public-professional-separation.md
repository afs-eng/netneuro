# Site público e área profissional

## Contrato da entrega

- **Paciente:** `/` deve comunicar a proposta, oferecer busca e mostrar perfis aprovados, sem seletor de papéis ou dados demonstrativos. A ação principal é conhecer uma psicóloga. Nome, CRP, especialidade e abordagem precedem a apresentação.
- **Profissional:** `/profissional` deve oferecer cadastro/login e, após autenticação, apresentar somente seu perfil e a situação administrativa. Agenda, videochamada e financeiro ficam explicitamente em implantação, sem ações fictícias.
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

`GET /api/v1/me/professional/` usa exclusivamente o usuário autenticado. Aceita apenas leitura; IDs enviados por query string não selecionam outro perfil. Papel administrativo por si só não concede acesso. Situação da revisão e data da conferência do CRP são privadas; não foram adicionadas ao serializer público.

Catálogo e perfil público consultam a API no servidor com `no-store`, sem cookies ou credenciais. O cliente não escolhe quais profissionais estão aprovadas: o filtro permanece no Django. Links de paginação são reconstruídos localmente, sem navegar para URLs arbitrárias recebidas da API.

## Verificação executada

- 29 testes Django em SQLite isolado e PostgreSQL local de desenvolvimento, com banco de teste separado.
- 6 testes HTTP/SSR com API fictícia local: catálogo, filtros, paginação, detalhe, perfil ausente, entradas separadas, vazio e falha do serviço. Comando: `npm run build`, depois `npm run test:public`.
- Ruff, lint, TypeScript, build e `makemigrations --check --dry-run`.
- Playwright tentou iniciar, mas o Chromium falhou por ausência de `libnspr4.so`. **Revisão visual em desktop/celular e interação React não validadas.** Testes HTTP não simulam teclado nem hidratação.

## Pendências

Edição do perfil, disponibilidade, reservas transacionais, pagamentos, atendimento por vídeo e documentos não fazem parte desta entrega. Revisar a interface nos dois viewports e os fluxos autenticados no navegador assim que as dependências estiverem disponíveis, sem usar dados pessoais reais.
