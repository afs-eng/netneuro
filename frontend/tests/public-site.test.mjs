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
    const matches = profiles.filter(profile => profile.display_name.includes(search)
      && (!specialty || profile.specialty === specialty))
    const page = Number(url.searchParams.get('page') || 1)
    response.end(JSON.stringify({ count: matches.length,
      next: page === 1 && matches.length > 20 ? 'http://127.0.0.1/unused?page=2' : null,
      previous: page > 1 ? 'http://127.0.0.1/unused?page=1' : null,
      results: matches.slice((page - 1) * 20, page * 20),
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

test('site público renderiza catálogo no servidor, sem seletor demonstrativo', async () => {
  const page = await html('/')
  assert.match(page, /Encontre sua psicóloga/)
  assert.match(page, /Psicóloga Fictícia 01/)
  assert.match(page, /href="\/psicologas\/1"/)
  assert.match(page, /href="\/profissional"/)
  assert.doesNotMatch(page, /Área de demonstração/)
})

test('filtros e paginação preservam navegação local', async () => {
  const filtered = await html('/?search=Fict%C3%ADcia+21&specialty=Ansiedade')
  assert.match(filtered, /Psicóloga Fictícia 21/)
  assert.doesNotMatch(filtered, /Psicóloga Fictícia 01/)
  const secondPage = await html('/?page=2')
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

test('perfil público apresenta dados e informa agendamento ainda indisponível', async () => {
  const page = await html('/psicologas/1')
  assert.match(page, /Psicóloga Fictícia 01/)
  assert.match(page, /Apresentação exclusivamente fictícia/)
  assert.match(page, /agendamento|Agendamento/)
  assert.match(page, /ainda não estão disponíveis/)
  const missing = await html('/psicologas/99999')
  assert.match(missing, /Perfil não disponível/)
})

test('paciente, profissional e protótipo têm entradas distintas', async () => {
  assert.match(await html('/conta'), /Área do paciente/)
  assert.match(await html('/profissional'), /Área da psicóloga/)
  assert.match(await html('/demonstracao'), /Protótipo fictício, separado das contas reais/)
})

test('falha da API é distinta de catálogo vazio', async () => {
  unavailable = true
  try {
    const page = await html('/')
    assert.match(page, /Não foi possível carregar o catálogo/)
    assert.doesNotMatch(page, /Ainda não há psicólogas publicadas/)
    const profile = await html('/psicologas/1')
    assert.match(profile, /Não foi possível carregar este perfil/)
  } finally { unavailable = false }
})
