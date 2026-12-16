'use client'

import { useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { requestSession, responseError } from '@/lib/session-api'

const field = 'mt-1 block min-h-11 w-full rounded-md border border-input bg-white px-3 py-2 text-base font-normal'

type Props = { email: string } | { onReturn: (success: boolean) => void }

export function EmailCode(props: Props) {
  const reset = 'onReturn' in props
  const [address, setAddress] = useState(reset ? '' : props.email)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  async function send(email: string, code?: string, password?: string) {
    if (busy) return
    setBusy(true); setError(''); setNotice('')
    try {
      const result = await requestSession(reset ? '/api/v1/auth/reset/' : '/api/v1/auth/verify-email/', 'POST', {
        email, ...(code ? { code } : {}), ...(password ? { password } : {}),
      })
      if (!result.ok) throw new Error(await responseError(result))
      if (!code) {
        setAddress(email)
        if (reset) {
          setNotice('Se a conta estiver elegível e dentro dos limites de envio, um código será enviado. Confira também o spam. Aguarde pelo menos um minuto antes de pedir outro.')
        } else {
          const data: unknown = await result.json().catch(() => null)
          setNotice(data && typeof data === 'object' && 'detail' in data && typeof data.detail === 'string'
            ? data.detail : 'Solicitação recebida. Isso não confirma o envio ou a entrega. Aguarde pelo menos um minuto antes de pedir outro código.')
        }
      } else if (reset) props.onReturn(true)
      else window.location.reload()
    } catch (cause) {
      setError(cause instanceof Error && !(cause instanceof TypeError) ? cause.message : 'Falha de conexão. Tente novamente.')
    } finally { setBusy(false) }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    if (!address) return void send(String(data.get('email')).trim())
    if (reset && data.get('password') !== data.get('confirmation')) {
      setError('As senhas não coincidem.'); return
    }
    void send(address, String(data.get('code')), reset ? String(data.get('password')) : undefined)
  }

  return <form onSubmit={submit} aria-busy={busy} className="space-y-3 rounded-xl bg-secondary p-4 text-sm">
    <h3 className="text-lg font-semibold">{reset ? 'Recuperar senha' : 'Confirme seu e-mail'}</h3>
    {!reset && <p>Confirme o endereço para recuperar sua senha e receber avisos de agendamento.</p>}
    {!reset && <p>Limite de 1 código por minuto e 5 por hora, incluindo envios que falharam. Solicitar um novo código invalida o anterior somente quando o novo é gerado.</p>}
    {address && <p className="break-words">{reset ? 'Endereço informado' : 'Solicite ou digite o código para'}: <strong>{address}</strong>. O código vale por 15 minutos.</p>}
    {notice && <p role="status">{notice}</p>}
    {error && <p role="alert" className="!text-destructive">{error}</p>}
    <fieldset disabled={busy} className="min-w-0 space-y-3 font-medium">
      {!address ? <label className="block">E-mail de acesso<input autoFocus name="email" type="email" required maxLength={254} autoComplete="email" className={field} /></label> : <>
        <label className="block">Código de 8 dígitos<input key="code" autoFocus={reset} name="code" inputMode="numeric" pattern="[0-9]{8}" maxLength={8} autoComplete="one-time-code" required className={field} /></label>
        {reset && <>
          <label className="block">Nova senha (mínimo de 8 caracteres)<input name="password" type="password" autoComplete="new-password" minLength={8} maxLength={128} required className={field} /></label>
          <label className="block">Repita a nova senha<input name="confirmation" type="password" autoComplete="new-password" required maxLength={128} className={field} /></label>
        </>}
      </>}
      <div className="flex flex-wrap gap-2">
        <Button className="min-h-11" type="submit">{busy ? 'Aguarde…' : !address ? 'Enviar código' : reset ? 'Salvar nova senha' : 'Confirmar e-mail'}</Button>
        {address && <Button className="min-h-11" type="button" variant="outline" onClick={() => send(address)}>Solicitar código</Button>}
        {reset && <Button className="min-h-11" type="button" variant="link" onClick={() => props.onReturn(false)}>Voltar ao login</Button>}
      </div>
    </fieldset>
  </form>
}
