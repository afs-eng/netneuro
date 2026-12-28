type AuthAction = 'register' | 'login' | 'logout' | 'reset' | 'verify-email'
type MutationPath = `/api/v1/auth/${AuthAction}/` | '/api/v1/me/professional/'
  | `/api/v1/management/reviews/${number}/`
  | `/api/v1/management/remuneration/${number}/`
  | '/api/v1/me/profile/'
  | '/api/v1/me/payments/asaas/sandbox/customer/'
  | '/api/v1/me/professional/scheduling/'
  | '/api/v1/me/professional/availability/'
  | '/api/v1/me/guardian/' | '/api/v1/me/minors/'
  | '/api/v1/me/patient/' | '/api/v1/me/care-relationships/'
  | `/api/v1/me/care-relationships/${number}/${'request-closure' | 'withdraw'}/`
  | `/api/v1/me/professional/care-relationships/${number}/${'accept' | 'close'}/`
  | `/api/v1/me/professional/care-relationships/${number}/records/`
  | `/api/v1/me/professional/care-relationships/${number}/records/${number}/`
  | `/api/v1/me/professional/care-relationships/${number}/records/${number}/${'finalize' | 'addenda'}/`
  | '/api/v1/me/consultations/'
   | `/api/v1/me/consultations/${number}/${'cancel' | 'reschedule' | 'outcome' | 'checkout' | 'verify-payment' | 'asaas-checkout' | 'asaas-verify-payment' | 'room' | 'contact' | 'contact-consent'}/`

type JsonValue = string | number | boolean | null | JsonValue[] | { [key: string]: JsonValue }

const labels: Record<string, string> = {
  current_password: 'Senha atual',
  cpf: 'CPF', phone: 'Telefone',
  username: 'Nome de usuário', password: 'Senha', first_name: 'Nome', last_name: 'Sobrenome',
  email: 'E-mail', role: 'Perfil', crp: 'CRP', specialty: 'Especialidade', approach: 'Abordagem',
  display_name: 'Nome público', bio: 'Apresentação', revision: 'Versão',
  whatsapp_phone: 'WhatsApp para atendimentos',
  session_duration_minutes: 'Duração do atendimento', break_minutes: 'Intervalo',
  weekly: 'Rotina semanal', exceptions: 'Exceções', windows: 'Faixas',
  start: 'Início', end: 'Fim', weekday: 'Dia da semana', date: 'Data',
  birth_date: 'Data de nascimento', full_name: 'Nome completo', relationship: 'Vínculo declarado',
  occurred_on: 'Data de referência', demand: 'Demanda', objectives: 'Objetivos', content: 'Registro',
  reason: 'Justificativa / motivo', confirm: 'Confirmação',
}

function validationMessages(value: unknown, path: string[] = []): string[] {
  if (typeof value === 'string') return [`${path.length ? `${path.join(' / ')}: ` : ''}${value}`]
  if (Array.isArray(value)) {
    if (value.every(item => typeof item === 'string')) return validationMessages(value.join(' '), path)
    return value.flatMap((item, index) => validationMessages(item, [...path, `${index + 1}`]))
  }
  if (value && typeof value === 'object') return Object.entries(value).flatMap(([field, item]) =>
    validationMessages(item, labels[field] ? [...path, labels[field]] : path))
  return []
}

export async function responseError(response: Response): Promise<string> {
  if (response.status === 429) return 'Muitas tentativas. Aguarde antes de tentar novamente.'
  if (response.status === 403) {
    const data: unknown = await response.json().catch(() => null)
    if (data && typeof data === 'object' && 'detail' in data
      && data.detail === 'Homologação restrita a contas de teste autorizadas.') {
      return 'Agendamentos e pagamentos estão disponíveis apenas para contas de teste autorizadas. O cadastro não libera o acesso automaticamente.'
    }
    return 'Sua sessão expirou, a origem não foi autorizada ou esta ação não é permitida para sua conta. Recarregue os dados e tente entrar novamente.'
  }
  if (response.status >= 500) return 'A API está indisponível. Tente novamente mais tarde.'
  try {
    const data: unknown = await response.json()
    if (response.status === 400 && Array.isArray(data) && data.length > 0
      && data.every(item => typeof item === 'string' && item.trim())) {
      return data.join(' ')
    }
    if (data && typeof data === 'object' && !Array.isArray(data)) {
      const messages = validationMessages(data)
      if (messages.length) return messages.join(' ')
    }
  } catch { /* A falha de CSRF/proxy pode retornar HTML em vez de JSON. */ }
  return 'Não foi possível concluir. Confira os dados e tente novamente.'
}

export async function requestSession(path: MutationPath, method: 'POST' | 'PATCH',
  data: Record<string, JsonValue>, signal?: AbortSignal) {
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
