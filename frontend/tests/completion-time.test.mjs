import assert from 'node:assert/strict'
import { test } from 'node:test'
import { brasiliaDateTimeInput, completionTimeToIso } from '../src/lib/completion-time.ts'

test('término declarado é interpretado em Brasília, sem usar o fuso do navegador', () => {
  assert.equal(completionTimeToIso('2027-01-20T17:00'), '2027-01-20T20:00:00.000Z')
  assert.equal(completionTimeToIso('2027-01-20T17:00:01'), '2027-01-20T20:00:01.000Z')
  assert.equal(completionTimeToIso('2027-01-21T00:00'), '2027-01-21T03:00:00.000Z')
})

test('horário mostrado no campo é de Brasília e mantém segundos', () => {
  assert.equal(brasiliaDateTimeInput('2027-01-20T20:00:01Z'), '2027-01-20T17:00:01')
})

test('datas inválidas não são normalizadas silenciosamente', () => {
  for (const value of ['', '2027-02-30T17:00', '2027-01-20T24:00', '2027-01-20',
    '2027-01-20T17:00Z', '2027-01-20T17:00-03:00']) {
    assert.throws(() => completionTimeToIso(value))
  }
})
