type AuthAction = 'register' | 'login' | 'logout'
type MutationPath = `/api/v1/auth/${AuthAction}/` | '/api/v1/me/professional/'
  | '/api/v1/me/professional/scheduling/'

const labels: Record<string, string> = {
  username: 'Nome de usuário', password: 'Senha', first_name: 'Nome', last_name: 'Sobrenome',
  email: 'E-mail', role: 'Perfil', crp: 'CRP', specialty: 'Especialidade', approach: 'Abordagem',
  display_name: 'Nome público', bio: 'Apresentação', revision: 'Versão do perfil',
  session_duration_minutes: 'Duração do atendimento', break_minutes: 'Intervalo',
}

export async function responseError(response: Response): Promise<string> {
  if (response.status === 429) return 'Muitas tentativas. Aguarde antes de tentar novamente.'
  if (response.status === 403) return 'Sua sessão expirou, a origem não foi autorizada ou esta ação não é permitida para sua conta. Recarregue os dados e tente entrar novamente.'
  if (response.status >= 500) return 'A API está indisponível. Tente novamente mais tarde.'
  try {
    const data: unknown = await response.json()
    if (data && typeof data === 'object' && !Array.isArray(data)) {
      const messages = Object.entries(data).flatMap(([field, value]) => {
        const text = Array.isArray(value) ? value.filter(v => typeof v === 'string').join(' ') : value
        return typeof text === 'string' ? [`${labels[field] ? `${labels[field]}: ` : ''}${text}`] : []
      })
      if (messages.length) return messages.join(' ')
    }
  } catch { /* A falha de CSRF/proxy pode retornar HTML em vez de JSON. */ }
  return 'Não foi possível concluir. Confira os dados e tente novamente.'
}

export async function requestSession(path: MutationPath, method: 'POST' | 'PATCH',
  data: Record<string, string | number>, signal?: AbortSignal) {
  // Novo token por operação: o Django rotaciona o CSRF depois do login.
  const csrfResponse = await fetch('/api/v1/auth/csrf/', {
    cache: 'no-store', credentials: 'same-origin', signal,
  })
  if (!csrfResponse.ok) throw new Error(await responseError(csrfResponse))
  const csrf: { csrfToken: string } = await csrfResponse.json()
  return fetch(path, {
    method, cache: 'no-store', credentials: 'same-origin', signal,
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf.csrfToken },
    body: JSON.stringify(data),
  })
}
