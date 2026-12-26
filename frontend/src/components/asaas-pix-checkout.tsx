'use client'

import { useEffect, useRef, useState } from 'react'
import { Button } from '@/components/ui/button'
import { parseAsaasPix, type AsaasPix } from '@/lib/asaas-pix'
import type { Consultation } from '@/lib/consultations'
import { pixResult, type PixResult } from '@/lib/pix-result'
import { requestSession, responseError } from '@/lib/session-api'

export function AsaasPixCheckout({ row, expired, disabled, onStarted, onVerified }: {
  row: Consultation; expired: boolean; disabled: boolean
  onStarted: () => void; onVerified: (result: PixResult) => void
}) {
  const [pix, setPix] = useState<AsaasPix | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [now, setNow] = useState(0)
  const operation = useRef<AbortController | null>(null)
  const feedback = useRef<HTMLDivElement>(null)
  const isExpired = expired || now >= Date.parse(row.expires_at)
  const canShowCode = pix && !isExpired && now > 0

  useEffect(() => {
    const tick = () => setNow(Date.now())
    tick()
    const timer = window.setInterval(tick, 1000)
    return () => { window.clearInterval(timer); operation.current?.abort() }
  }, [])

  async function act(action: 'asaas-checkout' | 'asaas-verify-payment') {
    if (operation.current || disabled || (action === 'asaas-checkout' && isExpired)) return
    const controller = new AbortController()
    operation.current = controller
    setBusy(true); setError(''); setMessage('')
    onStarted()
    try {
      const response = await requestSession(`/api/v1/me/consultations/${row.id}/${action}/`, 'POST', {}, controller.signal)
      if (response.status === 503) throw new Error('Asaas Sandbox indisponível ou configuração incompleta. Verifique o cliente fictício e a configuração do backend. Nenhum pagamento foi presumido.')
      if (!response.ok) throw new Error(await responseError(response))
      if (controller.signal.aborted) return
      const data: unknown = await response.json()
      if (controller.signal.aborted) return
      if (action === 'asaas-checkout') {
        const result = parseAsaasPix(data, row.expires_at)
        if (Date.now() >= Date.parse(result.expires_at)) throw new Error('A reserva expirou. Não use este código.')
        setPix(result)
        setMessage('Código de teste preparado. Simule o pagamento no painel Sandbox do Asaas e depois clique em Verificar Pix.')
      } else {
        // A resposta atualiza a listagem; o navegador não decide aprovação financeira.
        const result = pixResult(data, row.id)
        setPix(null)
        setMessage(result.message)
        onVerified(result)
      }
    } catch (cause) {
      if (!controller.signal.aborted) setError(cause instanceof Error && !(cause instanceof TypeError)
        ? cause.message : 'Conexão interrompida. Verifique o Pix antes de repetir; não pague novamente.')
    } finally {
      operation.current = null
      if (!controller.signal.aborted) {
        setBusy(false)
        requestAnimationFrame(() => feedback.current?.focus())
      }
    }
  }

  async function copyCode() {
    if (!pix || Date.now() >= Date.parse(pix.expires_at)) return
    try {
      await navigator.clipboard.writeText(pix.payload)
      setMessage('Código de teste copiado. Use somente no sandbox, nunca no aplicativo do banco.')
    } catch {
      setMessage('Não foi possível copiar automaticamente. Selecione o código no campo e copie manualmente.')
    }
    requestAnimationFrame(() => feedback.current?.focus())
  }

  return <section className="min-w-0 space-y-3 rounded-lg border border-border p-4" aria-label="Pagamento Pix Asaas Sandbox" aria-busy={busy}>
    <h4 className="font-semibold">Pix · Asaas Sandbox</h4>
    <p className="text-sm">Somente teste, sem dinheiro real. Não use aplicativo de banco: a simulação é feita no painel Sandbox do Asaas. Criar um código não confirma a consulta.</p>
    {isExpired && <p role="status" className="text-sm">Reserva expirada. Não pague. Se já simulou o pagamento, verifique para encaminhar à conciliação.</p>}
    <div className="flex flex-wrap gap-2">
      {!isExpired && <Button type="button" disabled={busy || disabled} onClick={() => void act('asaas-checkout')}>{pix ? 'Recuperar mesmo Pix' : 'Preparar Pix de teste'}</Button>}
      <Button type="button" variant="outline" disabled={busy || disabled} onClick={() => void act('asaas-verify-payment')}>Verificar Pix</Button>
    </div>
    {canShowCode && <div className="min-w-0 space-y-2">
      <p className="break-all text-xs">Cobrança de teste para localizar no painel: {pix.payment_id}</p>
      <label htmlFor={`asaas-pix-${row.id}`} className="block text-sm font-medium">Código Pix de teste</label>
      <textarea id={`asaas-pix-${row.id}`} readOnly value={pix.payload} rows={4}
        className="block w-full min-w-0 resize-y break-all rounded-md border border-input bg-white p-3 font-mono text-xs" />
      <Button type="button" variant="outline" disabled={busy || disabled} onClick={() => void copyCode()}>Copiar código de teste</Button>
      <p className="text-xs">O código do provedor pode durar mais que a reserva. Aqui vale o prazo original de até 15 minutos, sem prorrogação ao recuperar.</p>
    </div>}
    <div ref={feedback} tabIndex={-1}>
      {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
      {message && <p role="status" className="text-sm">{message}</p>}
    </div>
  </section>
}
