'use client'

import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { parseAsaasCustomer, type AsaasCustomer as Customer } from '@/lib/asaas-customer'
import { requestSession, responseError } from '@/lib/session-api'

const path = '/api/v1/me/payments/asaas/sandbox/customer/'

async function readCustomer(signal: AbortSignal) {
  const response = await fetch(path, { cache: 'no-store', credentials: 'same-origin', signal })
  if (!response.ok) throw new Error(await responseError(response))
  return parseAsaasCustomer(await response.json())
}

export function AsaasCustomer() {
  const [customer, setCustomer] = useState<Customer | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const feedback = useRef<HTMLDivElement>(null)
  const action = useRef<AbortController | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    readCustomer(controller.signal).then(data => {
      if (!controller.signal.aborted) setCustomer(data)
    }).catch(() => {
      if (!controller.signal.aborted) setError('Não foi possível carregar o vínculo Pix. Recarregue a página.')
    })
    return () => { controller.abort(); action.current?.abort() }
  }, [])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (action.current) return
    const form = event.currentTarget
    const cpf = new FormData(form).get('cpf')
    // O CPF não fica no estado React ou em armazenamento persistente; limpar o campo
    // inclusive em falha. Só contas antigas/recusadas precisam desta regularização.
    form.reset()
    const controller = new AbortController()
    action.current = controller
    setBusy(true); setError('')
    try {
      const result = await requestSession(path, 'POST', typeof cpf === 'string' ? { cpf } : {}, controller.signal)
      if (!result.ok) {
        const message = await responseError(result)
        const latest = await readCustomer(controller.signal).catch(() => null)
        if (latest && !controller.signal.aborted) setCustomer(latest)
        throw new Error(message)
      }
      const updated = parseAsaasCustomer(await result.json())
      if (!controller.signal.aborted) setCustomer(updated)
    } catch (cause) {
      if (!controller.signal.aborted) setError(cause instanceof Error && !(cause instanceof TypeError)
        ? cause.message : 'Falha de conexão. Recarregue para conferir o vínculo antes de tentar novamente.')
    } finally {
      action.current = null
      if (!controller.signal.aborted) {
        setBusy(false)
        requestAnimationFrame(() => feedback.current?.focus())
      }
    }
  }

  const uncertain = customer?.status === 'creating' || customer?.status === 'uncertain'
  return <section aria-labelledby="asaas-customer-title" aria-busy={busy} className="space-y-3 rounded-xl border border-border p-4">
    <h4 id="asaas-customer-title" className="font-semibold">Cadastro para Pix · Sandbox</h4>
    <div ref={feedback} tabIndex={-1} id="asaas-customer-feedback">
      {error && <p role="alert" className="text-sm !text-destructive">{error}</p>}
      {!customer && !error && <p role="status" className="text-sm">Consultando vínculo Pix…</p>}
      {customer && !customer.enabled && <p className="text-sm">Pix de teste desativado neste ambiente.</p>}
      {customer?.enabled && customer.status === 'ready' && <p role="status" className="text-sm">Cadastro individual vinculado. Seus próximos Pix de teste usarão esse vínculo, sem pedir o CPF novamente.</p>}
      {customer?.enabled && uncertain && <p role="status" className="text-sm">A criação ainda não foi confirmada. Verifique o vínculo existente; não crie outra conta nem outro cliente no Asaas. Se persistir, procure o suporte.</p>}
    </div>
    {customer?.enabled && customer.status !== 'ready' && <form onSubmit={submit}>
      <fieldset disabled={busy} className="min-w-0 space-y-3">
        <legend className="sr-only">Regularizar cadastro Pix</legend>
        {!uncertain && <>
          <p id="asaas-cpf-help" className="text-sm">Esta conta ainda precisa vincular seu cadastro ao Asaas. Informe uma única vez o mesmo CPF do cadastro. O número será enviado ao provedor sem ser salvo em claro na NetNeuro. Use somente dados fictícios neste Sandbox.</p>
          <label htmlFor="asaas-customer-cpf" className="block text-sm font-medium">CPF do cadastro</label>
          <input id="asaas-customer-cpf" name="cpf" inputMode="numeric" autoComplete="off" required minLength={11} maxLength={14}
            aria-describedby="asaas-cpf-help asaas-customer-feedback"
            className="block min-h-11 w-full min-w-0 rounded-md border border-input bg-white px-3 py-2 text-base" />
        </>}
        <Button type="submit">{busy ? 'Consultando…' : uncertain ? 'Verificar vínculo Pix' : 'Vincular cadastro Pix de teste'}</Button>
      </fieldset>
    </form>}
  </section>
}
