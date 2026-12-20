'use client'

import { useEffect, useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import Link from 'next/link'
import { ProfessionalWorkspace, type ProfessionalSection } from '@/components/professional-workspace'
import { FamilyWorkspace } from '@/components/family-workspace'
import { PatientFields } from '@/components/patient-fields'
import { PersonalData } from '@/components/personal-data'
import { EmailCode } from '@/components/email-code'
import { CareWorkspace, type CareProfessional } from '@/components/care-workspace'
import { requestSession, responseError } from '@/lib/session-api'
import { ConsultationsWorkspace } from '@/components/consultations-workspace'
import type { BookingSelection } from '@/lib/consultations'

export type Account = {
  id: number
  first_name: string
  last_name: string
  email: string
  role: 'patient' | 'guardian' | 'professional'
}

const labels: Record<string, string> = {
  full_name: 'Nome completo', confirmation: 'Confirmar senha',
  username: 'Nome de usuário', password: 'Senha', first_name: 'Nome', last_name: 'Sobrenome',
  email: 'E-mail', role: 'Perfil', crp: 'CRP', specialty: 'Especialidade', approach: 'Abordagem',
}

export function AccountAccess({ audience = 'patient', professionalSection = 'overview', patientSection = 'overview', careProfessional, relationshipId, bookingSelection }: {
  audience?: 'patient' | 'professional'
  professionalSection?: ProfessionalSection
  patientSection?: 'overview' | 'family' | 'care' | 'consultations' | 'data'
  careProfessional?: CareProfessional
  relationshipId?: number
  bookingSelection?: BookingSelection
}) {
  const [account, setAccount] = useState<Account | null>(null)
  const [loading, setLoading] = useState(true)
  const [available, setAvailable] = useState(false)
  const [busy, setBusy] = useState(false)
  const [register, setRegister] = useState(false)
  const [recover, setRecover] = useState(false)
  const [role, setRole] = useState('patient')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [clinicalDirty, setClinicalDirty] = useState(false)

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
      if (register && data.confirmation !== data.password) throw new Error('As senhas não coincidem.')
      delete data.confirmation
      const adult = register && data.role === 'patient'
      const { cpf, phone, birth_date, full_name, ...payload } = data
      if (adult) {
        const [first, ...rest] = full_name.trim().split(/\s+/)
        if (!rest.length) throw new Error('Informe seu nome e sobrenome.')
        payload.first_name = first
        payload.last_name = rest.join(' ')
      }
      const response = await requestSession(register ? '/api/v1/auth/register/' : '/api/v1/auth/login/', 'POST',
        adult ? { ...payload, patient: { cpf, phone, birth_date } } : payload)
      if (!response.ok) throw new Error(await responseError(response))
      if (register) {
        form.reset()
        setShowPassword(false)
        setRegister(false)
        if (adult) {
          setMessage('Cadastro concluído. Entrando na sua conta…')
          const session = await requestSession('/api/v1/auth/login/', 'POST', { email: data.email, password: data.password }).catch(() => null)
          if (!session?.ok) { setMessage('Conta criada. Entre para continuar.'); return }
          setAccount(await session.json()); setMessage('')
          return
        }
        setMessage(audience === 'professional'
          ? 'Cadastro profissional criado e aguardando revisão. Entre com seu e-mail e senha.'
          : 'Conta criada. Entre com seu e-mail e senha.')
      } else {
        setShowPassword(false)
        setAccount(await response.json())
      }
    } catch (error) {
      setError(error instanceof Error && !(error instanceof TypeError)
        ? error.message : 'Falha de conexão. Tente novamente.')
    } finally { setBusy(false) }
  }

  async function signOut() {
    if (clinicalDirty && !window.confirm('Há texto clínico não salvo. Sair e descartar as alterações locais?')) return
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const response = await requestSession('/api/v1/auth/logout/', 'POST', {})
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

  const professionalWorkspace = account?.role === 'professional' && audience === 'professional'
  const matchingAudience = audience === 'professional'
    ? account?.role === 'professional' : account?.role === 'patient' || account?.role === 'guardian'

  return (
    <section className={professionalWorkspace ? 'mt-7 min-w-0' : `mt-7 rounded-2xl border border-border bg-white p-5 shadow-sm sm:p-8${audience === 'professional' ? ' mx-auto max-w-3xl' : ''}`} aria-label="Acesso à conta" aria-busy={busy || loading}>
      <div id="account-feedback">
        {error && <p role="alert" className="!text-destructive">{error}</p>}
        {message && <p role="status" className="!text-foreground">{message}</p>}
      </div>
      {loading ? <p role="status">Consultando sessão…</p> : !available ? (
        <Button onClick={() => window.location.reload()}>Tentar novamente</Button>
      ) : account ? (
        <>
          {professionalWorkspace ? <div className="flex flex-wrap items-center justify-between gap-3"><div className="min-w-0"><h2 className="!text-lg">Olá, {account.first_name}.</h2><p className="break-words text-sm text-muted-foreground">{account.email}</p></div><Button variant="outline" className="min-h-11" onClick={signOut} disabled={busy}>{busy ? 'Saindo…' : 'Sair da conta'}</Button></div>
            : <><h2 className="!text-xl">Olá, {account.first_name}.</h2><p className="break-words !text-foreground">{account.email}</p></>}
          {!matchingAudience ? <div className="mb-4">
            <p className="!text-foreground">Você entrou com uma conta de {account.role === 'professional' ? 'profissional' : account.role === 'guardian' ? 'responsável' : 'paciente'}. Os espaços são separados.</p>
            <Link href={account.role === 'professional' ? '/profissional' : '/conta'} className="inline-flex min-h-11 items-center font-semibold underline">
              {account.role === 'professional' ? 'Abrir minha área profissional' : 'Abrir minha área de paciente e responsável'}
            </Link>
          </div> : audience === 'patient' ? <div className="mb-4">
            <nav aria-label="Seções da área do paciente" className="my-5 flex flex-wrap gap-2 text-sm">
              <Link href="/conta" aria-current={patientSection === 'overview' ? 'page' : undefined} className="inline-flex min-h-11 items-center rounded-md bg-secondary px-4 font-medium">Início</Link>
              <Link href="/conta/dados" aria-current={patientSection === 'data' ? 'page' : undefined} className="inline-flex min-h-11 items-center rounded-md bg-secondary px-4 font-medium aria-[current=page]:bg-primary aria-[current=page]:text-white">Meus dados</Link>
              <Link href="/conta/acompanhamentos" aria-current={patientSection === 'care' ? 'page' : undefined} className="inline-flex min-h-11 items-center rounded-md bg-secondary px-4 font-medium">Meus acompanhamentos</Link>
              <Link href="/conta/consultas" aria-current={patientSection === 'consultations' ? 'page' : undefined} className="inline-flex min-h-11 items-center rounded-md bg-secondary px-4 font-medium">Minhas consultas</Link>
              <Link href="/conta/menores" aria-current={patientSection === 'family' ? 'page' : undefined} className="inline-flex min-h-11 items-center rounded-md bg-secondary px-4 font-medium">Menores sob minha responsabilidade</Link>
            </nav>
            {patientSection === 'overview' && <>
            <p className="!text-foreground">Sua conta está ativa. Explore o catálogo para conhecer as profissionais.</p>
            <Link href="/psicologas" className="inline-flex min-h-11 items-center font-semibold underline">Encontrar minha psicóloga</Link>
            <p className="text-sm !text-foreground">Acompanhe sua reserva em Minhas consultas. O pagamento de teste pelo PayPal Sandbox confirma o horário, sem dinheiro real. A chamada é pelo WhatsApp da profissional.</p>
            </>}
          </div> : null}
          {matchingAudience && patientSection === 'data' && <PersonalData key={account.id} account={account} onSaved={setAccount} />}
          {matchingAudience && audience === 'patient' && patientSection === 'family' && <FamilyWorkspace key={account.id} account={account} />}
          {matchingAudience && audience === 'patient' && patientSection === 'consultations' && (account.role === 'patient'
            // A saída do checkout precisa reler a reserva, inclusive após falha do provedor.
            ? <ConsultationsWorkspace key={`${account.id}-${bookingSelection?.professionalId ?? ''}-${bookingSelection?.startsAt ?? ''}`} audience="patient" selection={bookingSelection} />
            : <p className="my-5">Agendamento de menores ainda depende de verificação de representação, autorização e avaliação profissional. Não há cobrança disponível para menores.</p>)}
          {matchingAudience && audience === 'patient' && patientSection === 'care' && (account.role === 'patient'
            ? <CareWorkspace key={account.id} audience="patient" professional={careProfessional} />
            : <p className="my-5 !text-foreground">O fluxo atual de acompanhamento é exclusivo para o próprio paciente adulto. Atendimento de menores permanece bloqueado até a verificação de responsabilidade e autorização escrita.</p>)}
          {!professionalWorkspace && <Button className="min-h-11" onClick={signOut} disabled={busy}>{busy ? 'Saindo…' : 'Sair da conta'}</Button>}
          {account.role === 'professional' && audience === 'professional' && <ProfessionalWorkspace key={account.id} section={professionalSection} relationshipId={relationshipId} onClinicalDirtyChange={setClinicalDirty}>
            {professionalSection === 'profile' && <PersonalData account={account} onSaved={setAccount} />}
          </ProfessionalWorkspace>}
        </>
      ) : recover ? <EmailCode onReturn={success => {
        setRecover(false); setMessage(success ? 'Senha alterada. Entre com a nova senha.' : '')
      }} /> : (
        <>
          <h2 className="mb-6 text-xl font-semibold tracking-tight">{audience === 'professional'
            ? register ? 'Cadastrar perfil profissional' : 'Entrar no portal profissional'
            : register ? 'Criar conta de paciente ou responsável' : 'Entrar na área do paciente'}</h2>
          <p className="mb-5 text-sm !text-foreground">{register
            ? 'Nomes podem se repetir. Use seu próprio e-mail: ele identifica uma única conta. Cadastre também uma senha.'
            : 'Entre com o e-mail informado no cadastro e sua senha. Não é necessário um nome de usuário.'}</p>
          <form onSubmit={submit} className="space-y-4" key={register ? 'register' : 'login'}>
            <fieldset disabled={busy} className="space-y-4">
              <legend className="sr-only">{register ? 'Dados para cadastro' : 'Dados de acesso'}</legend>
              {!register && field('email', 'email', 'username', 254)}
              {register && <>
                {audience === 'professional' ? <input type="hidden" name="role" value="professional" /> : (
                  <label className="block text-sm font-medium" htmlFor="role">Como deseja começar?
                    <select className={inputClass} id="role" name="role" value={role} onChange={e => setRole(e.target.value)}>
                      <option value="patient">Quero atendimento para mim</option>
                      <option value="guardian">Sou responsável por um menor</option>
                    </select>
                    <span className="mt-2 block text-sm font-normal">Ser responsável não cria um cadastro de paciente para você. Contas de pacientes também podem cadastrar menores.</span>
                  </label>
                )}
                {audience === 'patient' && role === 'patient' ? <>
                  {field('full_name', 'text', 'name')}
                  <PatientFields />
                </> : <>{field('first_name', 'text', 'given-name')}{field('last_name', 'text', 'family-name')}</>}
                {field('email', 'email', 'email', 254)}
                {audience === 'professional' && <p className="text-sm !text-foreground">Cadastro de profissional de psicologia.</p>}
                {audience === 'professional' && <>
                  {field('crp', 'text', 'off', 20)}
                  <p className="text-sm !text-foreground">Formato do CRP: 06/123456. Este cadastro não verifica o registro no conselho.</p>
                  {field('specialty', 'text', 'off', 120)}
                  {field('approach', 'text', 'off')}
                </>}
              </>}
              {field('password', showPassword ? 'text' : 'password', register ? 'new-password' : 'current-password', 128)}
              {register && field('confirmation', showPassword ? 'text' : 'password', 'new-password', 128)}
              <label className="flex min-h-11 items-center gap-2 text-sm"><input type="checkbox" checked={showPassword} onChange={e => setShowPassword(e.target.checked)} />Mostrar senha</label>
              {register && <p className="text-sm !text-foreground">Use pelo menos 8 caracteres. Evite senhas comuns, somente números ou parecidas com seus dados.</p>}
              <Button type="submit" className="min-h-11 w-full" disabled={busy}>
                {busy ? 'Aguarde…' : register ? 'Criar conta' : 'Entrar'}
              </Button>
            </fieldset>
          </form>
          {!register && <Button type="button" variant="link" className="min-h-11 w-full" disabled={busy}
            onClick={() => { setRecover(true); setShowPassword(false); setError(''); setMessage('') }}>Esqueci minha senha</Button>}
          <Button type="button" variant="link" className="mt-3 min-h-11 h-auto w-full whitespace-normal" disabled={busy}
            onClick={() => { setRegister(!register); setShowPassword(false); setError(''); setMessage('') }}>
            {register ? 'Já tenho conta. Entrar' : 'Ainda não tenho conta. Cadastrar'}
          </Button>
        </>
      )}
    </section>
  )
}
