import assert from 'node:assert/strict'
import { test } from 'node:test'
import { parseAsaasPix } from '../src/lib/asaas-pix.ts'

const expiresAt = '2026-12-20T18:30:00Z'
const valid = () => ({ environment: 'sandbox', payment_id: 'pay_synthetic1',
  payload: 'SYNTHETIC-PIX-NOT-PAYABLE', expires_at: '2026-12-20T18:30:00+00:00' })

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
