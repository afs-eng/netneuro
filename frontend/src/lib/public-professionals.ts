import { resolveDjangoOrigin } from './django-origin'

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

export type PublicAvailability = {
  timezone: 'America/Sao_Paulo'
  start: string
  end: string
  days: { date: string; slots: { starts_at: string; ends_at: string }[] }[]
}

function isISODate(value: unknown): value is string {
  return typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value)
    && Number.isFinite(Date.parse(value)) && new Date(value).toISOString().slice(0, 10) === value
}

export function isPublicAvailability(value: unknown): value is PublicAvailability {
  if (!value || typeof value !== 'object') return false
  const data = value as Record<string, unknown>
  return data.timezone === 'America/Sao_Paulo' && isISODate(data.start) && isISODate(data.end)
    && Array.isArray(data.days) && data.days.length <= 31 && data.days.every(day => {
      if (!day || typeof day !== 'object' || !isISODate(day.date) || !Array.isArray(day.slots)) return false
      return day.slots.every((slot: unknown) => {
        if (!slot || typeof slot !== 'object') return false
        const item = slot as Record<string, unknown>
        return [item.starts_at, item.ends_at].every(time => typeof time === 'string'
          && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$/.test(time)
          && Number.isFinite(Date.parse(time)))
      })
    })
}

function isProfessional(value: unknown): value is PublicProfessional {
  if (!value || typeof value !== 'object') return false
  const data = value as Record<string, unknown>
  return Number.isSafeInteger(data.id) && ['display_name', 'crp', 'specialty', 'approach', 'bio']
    .every(key => typeof data[key] === 'string')
}

// Somente o catálogo público. Nunca encaminhar cookies ou credenciais de uma conta.
async function publicRequest(path: string) {
  const base = resolveDjangoOrigin(process.env.DJANGO_API_URL, process.env.VERCEL === '1')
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

export async function getPublicAvailability(id: number, start?: string, end?: string): Promise<PublicAvailability | 'invalid-range' | null> {
  if (start !== undefined && !isISODate(start)) return 'invalid-range'
  const query = new URLSearchParams(start ? { start } : {})
  if (end) query.set('end', end)
  try {
    const response = await publicRequest(`${id}/availability/?${query}`)
    if (response.status === 400) return 'invalid-range'
    if (!response.ok) return null
    const data: unknown = await response.json()
    return isPublicAvailability(data) ? data : null
  } catch { return null }
}
