export type PublicProfessional = {
  id: number
  display_name: string
  crp: string
  specialty: string
  approach: string
  bio: string
}

export type ProfessionalPage = {
  count: number
  next: string | null
  previous: string | null
  results: PublicProfessional[]
}

function isProfessional(value: unknown): value is PublicProfessional {
  if (!value || typeof value !== 'object') return false
  const data = value as Record<string, unknown>
  return Number.isSafeInteger(data.id) && ['display_name', 'crp', 'specialty', 'approach', 'bio']
    .every(key => typeof data[key] === 'string')
}

// Somente o catálogo público. Nunca encaminhar cookies ou credenciais de uma conta.
async function publicRequest(path: string) {
  const base = (process.env.DJANGO_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')
  return fetch(`${base}/api/v1/professionals/${path}`, {
    cache: 'no-store', signal: AbortSignal.timeout(5000),
  })
}

export async function listProfessionals(query: URLSearchParams): Promise<ProfessionalPage | null> {
  try {
    const response = await publicRequest(`?${query}`)
    if (!response.ok) return null
    const data = await response.json() as ProfessionalPage
    if (!data || !Number.isSafeInteger(data.count) || !Array.isArray(data.results)
      || !data.results.every(isProfessional)) return null
    return data
  } catch { return null }
}

export async function getProfessional(id: string): Promise<PublicProfessional | 'not-found' | null> {
  if (!/^[1-9]\d*$/.test(id)) return 'not-found'
  try {
    const response = await publicRequest(`${id}/`)
    if (response.status === 404) return 'not-found'
    if (!response.ok) return null
    const data: unknown = await response.json()
    return isProfessional(data) ? data : null
  } catch { return null }
}
