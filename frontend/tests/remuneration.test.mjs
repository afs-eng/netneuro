import assert from 'node:assert/strict'
import { test } from 'node:test'
import { financeDate, money, paymentDate, reasonLabel, periodListQuery } from '../src/lib/remuneration.ts'

test('extrato formata centavos sem somar floats e preserva a data prevista', () => {
  assert.match(money(84000), /840,00/)
  assert.match(money(3700), /37,00/)
  assert.equal(paymentDate('2027-02-05'), '05/02/2027')
})

test('datas com fuso diferente exibem o mesmo corte de Brasília', () => {
  assert.equal(financeDate('2027-01-20T20:00:00Z'), financeDate('2027-01-20T17:00:00-03:00'))
  assert.match(financeDate('2027-01-21T02:59:00Z'), /20\/01\/2027.*23:59/)
})

test('motivos desconhecidos nunca aparentam liberação e atrasados não mudam de ciclo', () => {
  assert.match(reasonLabel('future_reason'), /Pendência/)
  assert.match(reasonLabel('late_recording'), /regularização pendente/)
  assert.match(reasonLabel('before_calendar'), /sem ciclo/)
  assert.doesNotMatch(reasonLabel(''), /liberado|pago/)
})

test('filtros codificam busca e preservam ciclo/situação na paginação', () => {
  const query = new URLSearchParams(periodListQuery({ search: 'Ana & B', cycle: '2027-02', status: 'review' }, 2, true))
  assert.equal(query.get('search'), 'Ana & B')
  assert.equal(query.get('cycle'), '2027-02')
  assert.equal(query.get('status'), 'review')
  assert.equal(query.get('page'), '2')
})

test('extrato profissional não envia busca global e filtros vazios são omitidos', () => {
  const own = new URLSearchParams(periodListQuery({ search: 'Outra conta', cycle: '', status: 'closed' }, 1, false))
  assert.equal(own.has('search'), false)
  assert.equal(own.has('cycle'), false)
  assert.equal(own.get('status'), 'closed')
  assert.equal(periodListQuery({ search: '', cycle: '', status: '' }, 1, true), 'page=1')
})
