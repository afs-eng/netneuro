const states = ['missing', 'new', 'creating', 'uncertain', 'rejected', 'ready'] as const
export type AsaasCustomer = {
  environment: 'sandbox'
  enabled: boolean
  status: typeof states[number]
}

export function parseAsaasCustomer(value: unknown): AsaasCustomer {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('Vínculo Pix inválido.')
  const data = value as Record<string, unknown>
  if (data.environment !== 'sandbox' || typeof data.enabled !== 'boolean'
    || !states.some(state => state === data.status)) throw new Error('Vínculo Pix inválido.')
  return { environment: 'sandbox', enabled: data.enabled, status: data.status as AsaasCustomer['status'] }
}
