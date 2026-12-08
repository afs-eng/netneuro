// Apenas configuração de servidor: nunca incluir credenciais nesta origem.
export function resolveDjangoOrigin(value?: string, hosted = false): string {
  const supplied = value?.trim()
  if (hosted && !supplied) throw new Error('Defina DJANGO_API_URL na Vercel antes do build.')
  let origin: URL
  try { origin = new URL(supplied || 'http://127.0.0.1:8000') }
  catch { throw new Error('DJANGO_API_URL deve ser uma origem HTTP(S) válida.') }
  if (!['http:', 'https:'].includes(origin.protocol) || origin.username || origin.password
    || origin.pathname !== '/' || origin.search || origin.hash) {
    throw new Error('DJANGO_API_URL deve conter somente a origem, sem credenciais, caminho ou parâmetros.')
  }
  if (hosted && (origin.protocol !== 'https:' || ['localhost', '127.0.0.1', '[::1]'].includes(origin.hostname))) {
    throw new Error('DJANGO_API_URL na Vercel exige uma origem pública HTTPS.')
  }
  return origin.origin
}
