'use client'

import { useEffect, useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import Link from 'next/link'
import { ProfessionalWorkspace } from '@/components/professional-workspace'

type Account = {
  id: number
  first_name: string
  last_name: string
  email: string
  role: 'patient' | 'professional'
}

const labels: Record<string, string> = {
  username: 'Nome de usuário', password: 'Senha', first_name: 'Nome', last_name: 'Sobrenome',
  email: 'E-mail', role: 'Perfil', crp: 'CRP', specialty: 'Especialidade', approach: 'Abordagem',
}

async function responseError(response: Response): Promise<string> {
  if (response.status === 429) return 'Muitas tentativas. Aguarde antes de tentar novamente.'
  if (response.status === 403) return 'A sessão de segurança expirou ou a origem não foi autorizada. Recarregue a página.'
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

async function submitAuth(action: string, data: Record<string, string>) {
  // Novo token por operação: o Django rotaciona o CSRF depois do login.
  const csrfResponse = await fetch('/api/v1/auth/csrf/', { cache: 'no-store', credentials: 'same-origin' })
  if (!csrfResponse.ok) throw new Error(await responseError(csrfResponse))
  const csrf: { csrfToken: string } = await csrfResponse.json()
  return fetch(`/api/v1/auth/${action}/`, {
    method: 'POST', cache: 'no-store', credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf.csrfToken },
    body: JSON.stringify(data),
  })
}

export function AccountAccess({ audience = 'patient' }: { audience?: 'patient' | 'professional' }) {
  const [account, setAccount] = useState<Account | null>(null)
  const [loading, setLoading] = useState(true)
  const [available, setAvailable] = useState(false)
  const [busy, setBusy] = useState(false)
  const [register, setRegister] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    fetch('/api/v1/me/', { cache: 'no-store', credentials: 'same-origin', signal: controller.signal })
      .then(async response => {
        if (response.ok) setAccount(await response.json())
        else if (response.status !== 403) throw new Error('API indisponível.')
        setAvailable(true)
      })
      .catch(() => { if (!controller.signal.aborted) setError('Não foi possível consultar sua sessão. Verifique se a API está iniciada e recarregue a página.') })
      .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy) return
    const form = event.currentTarget
    const data = Object.fromEntries(new FormData(form).entries()) as Record<string, string>
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const response = await submitAuth(register ? 'register' : 'login', data)
      if (!response.ok) throw new Error(await responseError(response))
      if (register) {
        form.reset()
        setRegister(false)
        setMessage(audience === 'professional'
          ? 'Cadastro profissional criado e aguardando revisão. Entre com seu nome de usuário e senha.'
          : 'Conta de paciente criada. Entre com seu nome de usuário e senha.')
      } else setAccount(await response.json())
    } catch (error) {
      setError(error instanceof Error && !(error instanceof TypeError)
        ? error.message : 'Falha de conexão. Tente novamente.')
    } finally { setBusy(false) }
  }

  async function signOut() {
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const response = await submitAuth('logout', {})
      if (!response.ok) throw new Error(await responseError(response))
      setAccount(null)
      setMessage('Você saiu da conta.')
    } catch { setError('Não foi possível sair. Sua sessão pode continuar ativa; tente novamente.') }
    finally { setBusy(false) }
  }

  const inputClass = 'mt-1 block min-h-11 w-full rounded-md border border-input bg-white px-3 py-2'
  function field(name: string, type = 'text', autoComplete?: string, maxLength = 150) {
    return <label key={name} className="block text-sm font-medium" htmlFor={name}>
      {labels[name]}
      <input className={inputClass} id={name} name={name} type={type} autoComplete={autoComplete}
        maxLength={maxLength} minLength={name === 'password' && register ? 8 : undefined}
        required aria-describedby="account-feedback" />
    </label>
  }

  return (
    <section className="mt-6 rounded-xl border border-border bg-white p-6" aria-label="Acesso à conta" aria-busy={busy || loading}>
      <div id="account-feedback">
        {error && <p role="alert" className="!text-destructive">{error}</p>}
        {message && <p role="status" className="!text-foreground">{message}</p>}
      </div>
      {loading ? <p role="status">Consultando sessão…</p> : !available ? (
        <Button onClick={() => window.location.reload()}>Tentar novamente</Button>
      ) : account ? (
        <>
          <h2 className="!text-xl">Olá, {account.first_name}.</h2>
          <p className="break-words !text-foreground">{account.email}</p>
          {account.role !== audience ? <div className="mb-4">
            <p className="!text-foreground">Você entrou com uma conta de {account.role === 'professional' ? 'profissional' : 'paciente'}. Os espaços são separados.</p>
            <Link href={account.role === 'professional' ? '/profissional' : '/conta'} className="inline-flex min-h-11 items-center font-semibold underline">
              {account.role === 'professional' ? 'Abrir minha área profissional' : 'Abrir minha área de paciente'}
            </Link>
          </div> : audience === 'patient' ? <div className="mb-4">
            <p className="!text-foreground">Sua conta de paciente está ativa. Explore o catálogo para conhecer as profissionais.</p>
            <Link href="/#psicologas" className="inline-flex min-h-11 items-center font-semibold underline">Encontrar minha psicóloga</Link>
            <p className="text-sm !text-foreground">Agendamento e histórico de consultas ainda estão em implantação. Não há consultas reais nesta área.</p>
          </div> : null}
          <Button className="min-h-11" onClick={signOut} disabled={busy}>{busy ? 'Saindo…' : 'Sair da conta'}</Button>
          {account.role === 'professional' && audience === 'professional' && <ProfessionalWorkspace />}
        </>
      ) : (
        <>
          <h2 className="!text-xl">{register ? 'Criar conta' : 'Entrar'}</h2>
          <form onSubmit={submit} className="space-y-4" key={register ? 'register' : 'login'}>
            <fieldset disabled={busy} className="space-y-4">
              <legend className="sr-only">{register ? 'Dados para cadastro' : 'Dados de acesso'}</legend>
              {field('username', 'text', 'username')}
              {register && <>
                {field('first_name', 'text', 'given-name')}
                {field('last_name', 'text', 'family-name')}
                {field('email', 'email', 'email', 254)}
                <input type="hidden" name="role" value={audience} />
                <p className="text-sm !text-foreground">Cadastro de {audience === 'professional' ? 'profissional de psicologia' : 'paciente'}.</p>
                {audience === 'professional' && <>
                  {field('crp', 'text', 'off', 20)}
                  <p className="text-sm !text-foreground">Formato do CRP: 06/123456. Este cadastro não verifica o registro no conselho.</p>
                  {field('specialty', 'text', 'off', 120)}
                  {field('approach', 'text', 'off')}
                </>}
              </>}
              {field('password', 'password', register ? 'new-password' : 'current-password', 128)}
              {register && <p className="text-sm !text-foreground">Use pelo menos 8 caracteres. Evite senhas comuns, somente números ou parecidas com seus dados.</p>}
              <Button type="submit" className="min-h-11 w-full" disabled={busy}>
                {busy ? 'Aguarde…' : register ? 'Criar conta' : 'Entrar'}
              </Button>
            </fieldset>
          </form>
          <Button type="button" variant="link" className="mt-3 min-h-11 h-auto w-full whitespace-normal" disabled={busy}
            onClick={() => { setRegister(!register); setError(''); setMessage('') }}>
            {register ? 'Já tenho conta. Entrar' : 'Ainda não tenho conta. Cadastrar'}
          </Button>
          <p className="mt-4 text-center text-sm !text-foreground">
            <Link href={audience === 'patient' ? '/profissional' : '/conta'} className="inline-flex min-h-11 items-center underline">
              {audience === 'patient' ? 'Sou psicóloga: acessar área profissional' : 'Sou paciente: acessar minha conta'}
            </Link>
          </p>
        </>
      )}
    </section>
  )
}
