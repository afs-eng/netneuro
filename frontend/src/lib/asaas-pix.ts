export type AsaasPix = {
  environment: 'sandbox'; payment_id: string; payload: string; expires_at: string
}

export function parseAsaasPix(value: unknown, expectedExpiry: string): AsaasPix {
  if (!value || typeof value !== 'object' || !('environment' in value)
    || value.environment !== 'sandbox' || !('payment_id' in value)
    || typeof value.payment_id !== 'string' || !/^[A-Za-z0-9_-]{1,128}$/.test(value.payment_id)
    || !('payload' in value) || typeof value.payload !== 'string'
    || value.payload.length < 1 || value.payload.length > 8192
    || !Array.from(value.payload).every(char => char.charCodeAt(0) >= 32 && char.charCodeAt(0) <= 126)
    || !('expires_at' in value) || typeof value.expires_at !== 'string'
    || !Number.isFinite(Date.parse(value.expires_at))
    || Date.parse(value.expires_at) !== Date.parse(expectedExpiry)) {
    throw new Error('Código Pix de teste inválido. Recarregue e verifique antes de repetir.')
  }
  return { environment: 'sandbox', payment_id: value.payment_id, payload: value.payload,
    expires_at: value.expires_at }
}
