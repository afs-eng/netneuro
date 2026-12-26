import assert from 'node:assert/strict'
import { test } from 'node:test'
import { parseAsaasPix } from '../src/lib/asaas-pix.ts'
import { pixResult } from '../src/lib/pix-result.ts'

const expiresAt = '2026-12-20T18:30:00Z'
const valid = () => ({ environment: 'sandbox', payment_id: 'pay_synthetic1',
  payload: 'SYNTHETIC-PIX-NOT-PAYABLE', expires_at: '2026-12-20T18:30:00+00:00' })

test('resultado Pix só apresenta confirmação com situação confirmada pelo backend', () => {
  const row = { id: 1, status: 'confirmed', payment_status: 'paid', needs_review: false }
  assert.equal(pixResult(row, 1).title, 'Consulta confirmada')
  for (const change of [{ needs_review: true }, { status: 'cancelled' }, { payment_status: 'review' }]) {
    const result = pixResult({ ...row, ...change }, 1)
    assert.equal(result.confirmed, false)
    assert.match(result.message, /Não pague novamente/)
  }
  assert.throws(() => pixResult(row, 2), /inválida/)
  assert.throws(() => pixResult({}, 1), /inválida/)
})

test('Pix aceita somente sandbox e o prazo da reserva, sem exigir fuso textual idêntico', () => {
  assert.equal(parseAsaasPix(valid(), expiresAt).payment_id, 'pay_synthetic1')
})

test('Pix rejeita resposta malformada, ambiente Live e código não utilizável', () => {
  for (const data of [null, [], {}, { ...valid(), environment: 'production' },
    { ...valid(), payload: '' }, { ...valid(), payload: 'x'.repeat(8193) },
    { ...valid(), payload: 'invalid\ncode' }, { ...valid(), payment_id: '../other' },
    { ...valid(), expires_at: 'invalid' }, { ...valid(), expires_at: '2026-12-21T18:30:00Z' }]) {
    assert.throws(() => parseAsaasPix(data, expiresAt), /inválido/)
  }
})
