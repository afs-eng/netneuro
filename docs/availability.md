# Disponibilidade semanal e exceções

## Entrega implementada

- A profissional escolhe a duração (50–60 minutos) e o intervalo (15–30 minutos).
- Em `/profissional`, configura até quatro faixas por dia da semana e até 90 exceções por data.
- Cada exceção substitui **todo** o dia: lista vazia bloqueia o dia inteiro; faixas específicas permitem um dia especial ou um bloqueio parcial, deixando abertas somente as faixas informadas.
- Remover a exceção restaura a rotina semanal. Todas as mudanças só entram em vigor ao salvar.
- Horários em `HH:MM`, no mesmo dia, sem virada de meia-noite. Faixas sobrepostas são rejeitadas; faixas adjacentes são unidas no cálculo.
- O bloco completo de consulta **mais intervalo** deve caber na faixa, inclusive no último atendimento. Uma faixa curta pode ser salva, mas não gera horários.
- A consulta pública usa `America/Sao_Paulo`, exclui inícios passados e não expõe motivos de bloqueio, revisões, rotina bruta ou dados de pacientes.

## Contrato privado

`GET/PATCH /api/v1/me/professional/availability/`

Exemplo fictício: segunda e quarta à tarde, com bloqueio de uma quarta e liberação de um sábado:

```json
{
  "revision": 0,
  "weekly": [
    { "weekday": 0, "start": "14:00", "end": "18:00" },
    { "weekday": 2, "start": "14:00", "end": "18:00" }
  ],
  "exceptions": [
    { "date": "2030-01-09", "windows": [] },
    { "date": "2030-01-12", "windows": [{ "start": "09:00", "end": "12:00" }] }
  ]
}
```

`weekday` vai de 0 (segunda) a 6 (domingo). Sem configuração, a leitura retorna listas vazias e versão zero. O PATCH exige as duas listas e a versão atual e substitui o documento inteiro, atomicamente. Salvar sem alterações preserva a versão. HTTP 409 indica versão antiga; o formulário mantém os campos, para a profissional anotar as mudanças antes de recarregar.

O documento JSON tem esquema validado pelo serializer, sem endpoint de escrita por ID. Apenas a profissional da sessão pode alterá-lo, com CSRF; campos desconhecidos são rejeitados também nas listas internas. Pendentes podem configurar; suspensas apenas consultar. Papel administrativo isoladamente não concede acesso. A rotina é independente da revisão do perfil e das preferências de duração/intervalo.

O bloqueio transacional da linha da profissional serializa também a primeira criação da agenda. Nenhuma outra superfície de escrita foi criada no Admin. Futuras importações ou editores devem reutilizar a validação e o mesmo protocolo de bloqueio; escrever JSON diretamente não valida as faixas.

## Consulta pública

`GET /api/v1/professionals/{id}/availability/?start=2030-01-07&end=2030-01-20`

Mesmas regras de publicação do perfil: aprovação, CRP administrativamente conferido, conta ativa e papel profissional. Retorna timezone, início/fim do período e dias com listas de pares `starts_at`/`ends_at` ISO 8601 com offset. Nunca retorna dados de outras pessoas.

- Padrão: hoje e mais 13 dias, limitado ao horizonte.
- Limites técnicos desta primeira versão: até 31 dias por requisição, de hoje até os próximos 90 dias. Datas inválidas retornam HTTP 400.
- Datas sem faixas, sem preferências de duração/intervalo ou com faixas curtas têm listas vazias.
- O perfil público renderiza a agenda no servidor, sem encaminhar cookies da conta para o Django. É possível consultar outro período por formulário GET.
- Respostas da agenda usam `no-store`. A atualização ocorre ao consultar/recargar a página, **não por push em tempo real**.
- Falha da API é apresentada separadamente de agenda sem horários; não há fallback fictício.

## Limites e próxima etapa

Esta entrega **não registra consultas nem efetua reservas**. Os horários são disponibilidade calculada, não promessa de vaga garantida. O bloqueio de um dia é uma exceção de disponibilidade, não um atendimento marcado.

A próxima etapa deverá introduzir reservas com exclusão de sobreposição no PostgreSQL, incluindo o intervalo, e verificar disponibilidade novamente no momento da operação. Também deverá tratar expiração, autorização paciente-profissional e idempotência. Pagamento e confirmação dependem de integração posterior. Alterações de disponibilidade não podem cancelar nem deslocar atendimentos já confirmados; a proteção desses atendimentos deverá fazer parte da implementação de reservas. Nenhum calendário financeiro foi presumido.

## Verificação

Testes de API cobrem regras semanais, exceções, restauração da rotina, limites, fusão de faixas adjacentes, horários passados, horário de Brasília, recálculo após mudança de preferências, permissões, CSRF, edição obsoleta e duas primeiras configurações simultâneas (PostgreSQL). Testes HTTP/SSR com API fictícia local cobrem renderização da agenda, mudança de data, ausência de cookies encaminhados e estados vazio, inválido e indisponível.

O navegador permanece bloqueado pela ausência de `libnspr4.so` no Chromium. Teclado, hidratação e revisão visual em desktop/celular ainda exigem validação.
