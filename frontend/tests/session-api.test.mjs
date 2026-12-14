import assert from 'node:assert/strict'
import { test } from 'node:test'
import { responseError } from '../src/lib/session-api.ts'

test('distingue restrição de homologação sem divulgar outros detalhes de acesso', async () => {
  const forbidden = detail => responseError(Response.json({ detail }, { status: 403 }))
  assert.match(await forbidden('Homologação restrita a contas de teste autorizadas.'), /contas de teste autorizadas/)
  assert.doesNotMatch(await forbidden('CSRF: detalhe interno'), /detalhe interno|contas de teste/)
})

test('reserva exibe as orientações de validação enviadas em lista', async () => {
  for (const message of ['Complete seu autocadastro adulto em Meus acompanhamentos.',
    'Escolha uma data nos próximos 90 dias.']) {
    assert.equal(await responseError(Response.json([message], { status: 400 })), message)
  }
})

test('listas inesperadas não expõem dados como mensagens de validação', async () => {
  for (const body of [[], [{ id: 42, name: 'Exemplo' }]]) {
    assert.equal(await responseError(Response.json(body, { status: 400 })),
      'Não foi possível concluir. Confira os dados e tente novamente.')
  }
})
