// Contrato SSR com API fictícia local. Não acessa contas nem o banco de desenvolvimento.
import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { createServer } from 'node:http'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
import { setTimeout } from 'node:timers/promises'
import { after, before, test } from 'node:test'

const require = createRequire(import.meta.url)
const profiles = Array.from({ length: 21 }, (_, index) => ({
  id: index + 1, display_name: `Psicóloga Fictícia ${String(index + 1).padStart(2, '0')}`,
  crp: `00/${String(index + 1).padStart(6, '0')}`, specialty: 'Ansiedade',
  approach: 'Abordagem de teste', bio: 'Apresentação exclusivamente fictícia para testes.',
}))

let unavailable = false
let emptyCatalog = false
let availabilityMode = 'slots'
let calendarHadCredentials = false
const today = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Sao_Paulo', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date())
const fixture = createServer((request, response) => {
  const url = new URL(request.url, 'http://127.0.0.1')
  response.setHeader('Content-Type', 'application/json')
  if (unavailable) {
    response.writeHead(503).end('{}')
    return
  }
  if (url.pathname === '/api/v1/professionals/') {
    const search = url.searchParams.get('search') || ''
    const specialty = url.searchParams.get('specialty') || ''
    const matches = (emptyCatalog ? [] : profiles).filter(profile => profile.display_name.includes(search)
      && (!specialty || profile.specialty === specialty))
    const page = Number(url.searchParams.get('page') || 1)
    response.end(JSON.stringify({ count: matches.length,
      next: page === 1 && matches.length > 20 ? 'http://127.0.0.1/unused?page=2' : null,
      previous: page > 1 ? 'http://127.0.0.1/unused?page=1' : null,
      results: matches.slice((page - 1) * 20, page * 20),
    }))
    return
  }
  const calendar = /^\/api\/v1\/professionals\/(\d+)\/availability\/$/.exec(url.pathname)
  if (calendar && profiles.some(profile => profile.id === Number(calendar[1]))) {
    calendarHadCredentials ||= Boolean(request.headers.cookie || request.headers.authorization)
    if (availabilityMode === 'error') { response.writeHead(503).end('{}'); return }
    if (availabilityMode === 'invalid') { response.end('{"days":[{"date":"invalid"}]}'); return }
    const date = url.searchParams.get('start') || today
    const end = url.searchParams.get('end') || date
    const length = (Date.parse(end) - Date.parse(date)) / 86400000 + 1
    if (length < 1 || length > 31) { response.writeHead(400).end('{}'); return }
    response.end(JSON.stringify({
      timezone: 'America/Sao_Paulo', start: date, end,
      days: [{ date, slots: availabilityMode === 'empty' ? [] : [
        { starts_at: `${date}T14:00:00-03:00`, ends_at: `${date}T15:00:00-03:00` },
        { starts_at: `${date}T15:15:00-03:00`, ends_at: `${date}T16:15:00-03:00` },
      ] }],
    }))
    return
  }
  const match = /^\/api\/v1\/professionals\/(\d+)\/$/.exec(url.pathname)
  const profile = match && profiles.find(profile => profile.id === Number(match[1]))
  if (profile) response.end(JSON.stringify(profile))
  else response.writeHead(404).end('{}')
})

function listen(server) {
  return new Promise((resolve, reject) => {
    server.once('error', reject)
    server.listen(0, '127.0.0.1', () => resolve(server.address().port))
  })
}

let processHandle
let origin
before(async () => {
  const apiPort = await listen(fixture)
  const portReservation = createServer()
  const webPort = await listen(portReservation)
  await new Promise(resolve => portReservation.close(resolve))
  origin = `http://127.0.0.1:${webPort}`
  processHandle = spawn(process.execPath, [require.resolve('next/dist/bin/next'), 'start',
    '--hostname', '127.0.0.1', '--port', String(webPort)], {
    cwd: fileURLToPath(new URL('..', import.meta.url)),
    env: { ...process.env, NEXT_TELEMETRY_DISABLED: '1', DJANGO_API_URL: `http://127.0.0.1:${apiPort}` },
    stdio: 'ignore',
  })
  processHandle.on('error', () => {})
  for (let attempt = 0; attempt < 100; attempt++) {
    if (processHandle.exitCode !== null) throw new Error('Next.js encerrou. Execute npm run build antes do teste.')
    try {
      const response = await fetch(`${origin}/conta`, { signal: AbortSignal.timeout(1000) })
      if (response.ok) return
    } catch { /* Espera limitada até o servidor isolado estar disponível. */ }
    await setTimeout(100)
  }
  throw new Error('Servidor de teste não iniciou no prazo.')
}, { timeout: 20000 })

after(async () => {
  if (processHandle && processHandle.exitCode === null) {
    const closed = new Promise(resolve => processHandle.once('close', resolve))
    processHandle.kill('SIGTERM')
    await closed
  }
  await new Promise(resolve => fixture.close(resolve))
})

async function html(path) {
  const response = await fetch(`${origin}${path}`)
  return response.text()
}

test('gestão e monitor compartilham navegação sem renderizar mensagens privadas no SSR', async () => {
  for (const path of ['/gestao', '/gestao/emails', '/gestao/consultas']) {
    const page = await html(path)
    assert.match(page, /aria-label="Seções da gestão"/)
    assert.match(page, /href="\/gestao\/emails"/)
    assert.match(page, /href="\/gestao"/)
    assert.match(page, /href="\/gestao\/consultas"/)
    assert.match(page, /Consultando sessão/)
    assert.equal((page.match(/<main[ >]/g) || []).length, 1)
    assert.doesNotMatch(page, /Mensagem #[0-9]/)
    assert.doesNotMatch(page, /Consulta #[0-9]/)
    assert.doesNotMatch(page, /synthetic-fingerprint|test@example\.invalid/)
  }
})

test('site público renderiza catálogo no servidor, sem seletor demonstrativo', async () => {
  const page = await html('/psicologas')
  assert.match(page, /Encontre sua psicóloga/)
  assert.match(page, /Psicóloga Fictícia 01/)
  assert.match(page, /href="\/psicologas\/1"/)
  assert.match(page, /href="\/profissional"/)
  assert.doesNotMatch(page, /Área de demonstração/)
})

test('página inicial abre com catálogo e busca, antes do conteúdo institucional', async () => {
  const page = await html('/')
  assert.match(page, /Pular para o conteúdo/)
  assert.match(page, /id="main-content"/)
  assert.match(page, /aria-label="Navegação no celular"/)
  assert.match(page, /role="search"/)
  assert.match(page, /Psicóloga Fictícia 01/)
  assert.match(page, /href="\/psicologas\/1"/)
  assert.match(page, /Calendário de Psicóloga Fictícia 01/)
  assert.match(page, /action="\/#psicologas"/)
  assert.equal((page.match(/role="search"/g) || []).length, 1)
  assert.equal((page.match(/<h1[ >]/g) || []).length, 1)
  // A ordem visual é verificada no navegador: o streaming pode emitir o HTML
  // do catálogo assíncrono depois de seções que estão abaixo dele no DOM final.
  assert.match(page, /id="psicologas"/)
  assert.match(page, /href="\/psicologas"/)
  assert.match(page, /Perguntas frequentes/)
  assert.match(page, /<summary[^>]*>Preciso criar conta/)
  assert.match(await html('/psicologas'), /Ver perfil e horários/)
  assert.doesNotMatch(page, /<img[^>]+alt="[^"]*Psicóloga Fictícia/)
})

test('busca e paginação na página inicial preservam catálogo, contexto e filtros', async () => {
  const page = await html('/?specialty=Ansiedade&page=2')
  assert.match(page, /Psicóloga Fictícia 21/)
  assert.doesNotMatch(page, /Psicóloga Fictícia 01/)
  assert.match(page, /href="\/\?search=&amp;specialty=Ansiedade&amp;page=1#psicologas"/)
  assert.match(page, /Perguntas frequentes/)
  assert.equal((page.match(/role="search"/g) || []).length, 1)
})

test('filtros e paginação preservam navegação local', async () => {
  const filtered = await html('/psicologas?search=Fict%C3%ADcia+21&specialty=Ansiedade')
  assert.match(filtered, /Psicóloga Fictícia 21/)
  assert.doesNotMatch(filtered, /Psicóloga Fictícia 01/)
  const secondPage = await html('/psicologas?page=2')
  assert.match(secondPage, /Psicóloga Fictícia 21/)
  assert.doesNotMatch(secondPage, /Psicóloga Fictícia 01/)
  assert.match(secondPage, /Página anterior/)
  assert.doesNotMatch(secondPage, /href="http:\/\/127\.0\.0\.1\/unused/)
})

test('estado vazio não usa profissionais fictícias como fallback', async () => {
  const page = await html('/?search=sem-correspondencia')
  assert.match(page, /Nenhuma profissional encontrada/)
  assert.doesNotMatch(page, /Psicóloga Fictícia 01/)
})

test('página inicial sem perfis publicados mantém busca sem inventar profissionais', async () => {
  emptyCatalog = true
  try {
    const page = await html('/')
    assert.match(page, /Ainda não há psicólogas publicadas/)
    assert.match(page, /role="search"/)
    assert.doesNotMatch(page, /Psicóloga Fictícia 01/)
  } finally { emptyCatalog = false }
})

test('catálogo apresenta calendários independentes com escolha que não reserva por GET', async () => {
  const page = await html('/psicologas?search=Fict%C3%ADcia+01')
  assert.match(page, /Calendário de Psicóloga Fictícia 01/)
  assert.match(page, /Próximo mês — Psicóloga Fictícia 01/)
  assert.match(page, /Nenhum horário é reservado nesta etapa/)
  assert.doesNotMatch(page, /Calendário de Psicóloga Fictícia 02/)
  assert.doesNotMatch(page, /<button[^>]*>Reservar/)
  assert.match(page, /href="\/conta\/consultas\?profissional=1&amp;horario=/)
})

test('perfil público apresenta dados e distingue agendamento de teste de atendimento real', async () => {
  const page = await html('/psicologas/1')
  assert.match(page, /Psicóloga Fictícia 01/)
  assert.match(page, /Apresentação exclusivamente fictícia/)
  assert.match(page, /reservar um horário pela agenda/)
  assert.match(page, /PayPal Sandbox/)
  assert.match(page, /sem dinheiro real/)
  assert.match(page, /videochamada interna ainda não está integrada/)
  const missing = await html('/psicologas/99999')
  assert.match(missing, /Perfil não disponível/)
})

test('catálogo, perfil e FAQ explicam sandbox sem negar reservas implementadas', async () => {
  for (const path of ['/', '/psicologas', '/psicologas/1']) {
    const page = await html(path)
    assert.match(page, /PayPal Sandbox/)
    assert.match(page, /ambientes de teste habilitados/)
    assert.match(page, /dados fictícios/)
    assert.match(page, /sem dinheiro real/)
    assert.doesNotMatch(page, /contratação ainda indisponível|pagamento e videochamada ainda não estão disponíveis/)
    assert.doesNotMatch(page, /Nenhuma reserva ou cobrança é realizada|A reserva e o atendimento online ainda estão em implantação/)
  }
  const home = await html('/')
  assert.match(home, /Navegar pelo catálogo não reserva horário nem inicia pagamento/)
  assert.match(home, /A operação com dinheiro real ainda não está liberada/)
})

test('paciente, profissional e protótipo têm entradas distintas', async () => {
  assert.match(await html('/conta'), /Área do paciente/)
  assert.match(await html('/profissional'), /Área da psicóloga/)
  assert.match(await html('/demonstracao'), /Protótipo fictício, separado das contas reais/)
  assert.match(await html('/demonstracao'), /class="prototype-scope"/)
  for (const path of ['/conta', '/psicologas/1']) {
    const page = await html(path)
    assert.match(page, /Pular para o conteúdo/)
    assert.match(page, /id="main-content"/)
    assert.match(page, /aria-label="Para pacientes"/)
  }
})

test('portal profissional não reutiliza navegação e rodapé de pacientes', async () => {
  const professional = await html('/profissional')
  assert.match(professional, /Portal profissional/)
  assert.match(professional, /Ambiente de trabalho da psicóloga/)
  assert.match(professional, /Pular para o conteúdo/)
  assert.match(professional, /id="main-content"/)
  assert.doesNotMatch(professional, /aria-label="Navegação principal"/)
  assert.doesNotMatch(professional, /aria-label="Para pacientes"/)
  assert.doesNotMatch(professional, /aria-label="Para profissionais"/)
  assert.doesNotMatch(professional, /Como funciona/)
  assert.match(await html('/psicologas'), /aria-label="Navegação principal"/)
  assert.match(await html('/conta'), /Área do paciente e responsável/)
})

test('funções profissionais têm páginas próprias sem marketing ou dados privados no SSR', async () => {
  for (const [path, title] of [
    ['/profissional/agenda', 'Minha agenda'],
    ['/profissional/consultas', 'Minhas consultas'],
    ['/profissional/perfil', 'Meu perfil profissional'],
    ['/profissional/cadastro', 'Situação do cadastro'],
    ['/profissional/pacientes', 'Meus pacientes'],
    ['/profissional/pacientes/1/prontuario', 'Prontuário — desenvolvimento'],
  ]) {
    const response = await fetch(`${origin}${path}`)
    assert.equal(response.status, 200)
    const page = await response.text()
    assert.match(page, new RegExp(`<h1[^>]*>${title}</h1>`))
    assert.match(page, /Portal profissional/)
    assert.match(page, /Consultando sessão/)
    assert.doesNotMatch(page, /aria-label="Navegação principal"/)
    assert.doesNotMatch(page, /Editar perfil profissional|Nome público|teste_psicologa/)
    assert.doesNotMatch(page, /Paciente sintético|draft-content|Texto exclusivamente fictício/)
  }
})

test('consultas preserva escolha pública e não expõe dados privados no SSR', async () => {
  const query = new URLSearchParams({ profissional: '1', horario: `${today}T14:00:00-03:00` })
  const page = await html(`/conta/consultas?${query}`)
  assert.match(page, /Minhas consultas/)
  assert.match(page, /Consultando sessão/)
  assert.doesNotMatch(page, /Paciente sintético|Reembolso solicitado|checkout_reference/)
  for (const query of ['profissional=invalid&horario=bad', 'profissional=1&horario=invalid', 'profissional=1&profissional=2']) {
    assert.match(await html(`/conta/consultas?${query}`), /Não foi possível recuperar a escolha/)
  }
})

test('prontuário não renderiza conteúdo clínico no SSR e rejeita identificador inválido', async () => {
  const page = await html('/profissional/pacientes/1/prontuario')
  assert.match(page, /Consultando sessão/)
  assert.match(page, /Use dados fictícios/)
  assert.doesNotMatch(page, /textarea|Data de referência clínica|Nascimento:/)
  const response = await fetch(`${origin}/profissional/pacientes/invalid/prontuario`)
  // Após início do streaming, notFound mantém HTTP 200 e renderiza a página 404.
  assert.ok([200, 404].includes(response.status))
  const invalid = await response.text()
  assert.match(invalid, /This page could not be found/)
  assert.doesNotMatch(invalid, /Prontuário — desenvolvimento|draft-content/)
})

test('cadastro de menores possui entrada própria e não declara elegibilidade clínica', async () => {
  const response = await fetch(`${origin}/conta/menores`)
  assert.equal(response.status, 200)
  const page = await response.text()
  assert.match(page, /Menores sob minha responsabilidade/)
  assert.match(page, /Voltar à minha conta/)
  assert.match(page, /O cadastro não libera atendimento nem acesso clínico/)
  assert.match(page, /Consultando sessão/)
  assert.doesNotMatch(page, /Portal profissional/)
})

test('acompanhamentos preserva escolha pública sem expor pacientes no SSR', async () => {
  const page = await html('/conta/acompanhamentos?profissional=1')
  assert.match(page, /Meus acompanhamentos/)
  assert.match(page, /Profissional escolhida/)
  assert.match(page, /Psicóloga Fictícia 01/)
  assert.match(page, /Consultando sessão/)
  assert.doesNotMatch(page, /Paciente fictício|Histórico do vínculo/)
  assert.match(await html('/conta/acompanhamentos?profissional=invalid'), /Não foi possível selecionar/)
  assert.match(await html('/psicologas/1'), /href="\/conta\/acompanhamentos\?profissional=1"/)
})

test('agenda pública renderiza horários no servidor com navegação por data', async () => {
  const page = await html('/psicologas/1')
  assert.match(page, /Agenda da profissional/)
  assert.match(page, /Horário de Brasília/)
  assert.ok(page.toLowerCase().includes(`datetime="${today}t14:00:00-03:00"`))
  assert.match(page, /14:00/)
  assert.match(page, /15:15/)
  assert.match(page, /aria-label="Dias do mês"/)
  assert.match(page, /aria-pressed="true"/)
  assert.match(page, /Próximo mês/)
  assert.match(page, /action="\/psicologas\/1#agenda"/)
  const later = new Date(`${today}T12:00:00Z`)
  later.setUTCDate(later.getUTCDate() + 7)
  const changedDate = later.toISOString().slice(0, 10)
  const changed = await html(`/psicologas/1?start=${changedDate}`)
  assert.ok(changed.toLowerCase().includes(`datetime="${changedDate}t14:00:00-03:00"`))
  await (await fetch(`${origin}/psicologas/1`, {
    headers: { Cookie: 'synthetic-test-cookie=not-a-real-session' },
  })).text()
  assert.equal(calendarHadCredentials, false)
})

test('agenda vazia e indisponível são distintas e não usam cache antigo', async () => {
  try {
    availabilityMode = 'empty'
    assert.match(await html('/psicologas/1'), /Nenhum horário livre neste período/)
    availabilityMode = 'error'
    const failed = await html('/psicologas/1')
    assert.match(failed, /Psicóloga Fictícia 01/)
    assert.match(failed, /Não foi possível carregar a agenda/)
    assert.doesNotMatch(failed, /Nenhum horário livre neste período/)
    availabilityMode = 'invalid'
    assert.match(await html('/psicologas/1'), /Não foi possível carregar a agenda/)
  } finally { availabilityMode = 'slots' }
})

test('data inválida da agenda não derruba o perfil', async () => {
  const page = await html('/psicologas/1?start=2030-02-30')
  assert.match(page, /Psicóloga Fictícia 01/)
  assert.match(page, /Escolha uma data válida/)
  assert.match(await html('/psicologas/1?start=1900-01-01'), /Escolha uma data válida/)
  assert.match(await html('/psicologas/1?start=9999-12-01'), /Escolha uma data válida/)
})

test('falha da API é distinta de catálogo vazio', async () => {
  unavailable = true
  try {
    const page = await html('/psicologas')
    assert.match(page, /Não foi possível carregar o catálogo/)
    assert.doesNotMatch(page, /Ainda não há psicólogas publicadas/)
    const home = await html('/')
    assert.match(home, /Não foi possível carregar o catálogo/)
    assert.match(home, /role="search"/)
    assert.match(home, /Perguntas frequentes/)
    assert.doesNotMatch(home, /Ainda não há psicólogas publicadas|Psicóloga Fictícia 01/)
    const profile = await html('/psicologas/1')
    assert.match(profile, /Não foi possível carregar este perfil/)
  } finally { unavailable = false }
})
