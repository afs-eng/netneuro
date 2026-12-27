import assert from 'node:assert/strict'
import { test } from 'node:test'
import { parseAsaasCustomer } from '../src/lib/asaas-customer.ts'

test('vínculo individual aceita apenas estados conhecidos do Sandbox', () => {
  for (const status of ['missing', 'new', 'creating', 'uncertain', 'rejected', 'ready']) {
    assert.deepEqual(parseAsaasCustomer({ environment: 'sandbox', enabled: true, status }),
      { environment: 'sandbox', enabled: true, status })
  }
})

test('vínculo individual recusa Live, estados desconhecidos e dados malformados', () => {
  for (const value of [null, [], {}, { environment: 'production', enabled: true, status: 'ready' },
    { environment: 'sandbox', enabled: true, status: 'paid' },
    { environment: 'sandbox', enabled: 'true', status: 'ready' }]) {
    assert.throws(() => parseAsaasCustomer(value), /inválido/)
  }
})
