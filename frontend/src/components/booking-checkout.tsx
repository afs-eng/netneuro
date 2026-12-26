'use client'

import Link from 'next/link'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { PatientFields } from '@/components/patient-fields'
import { AsaasPixCheckout } from '@/components/asaas-pix-checkout'
import { consultationDate, type BookingSelection, type Consultation } from '@/lib/consultations'
import { requestSession, responseError } from '@/lib/session-api'
import type { PixResult } from '@/lib/pix-result'

export async function openCheckout(id: number, signal: AbortSignal) {
  const response = await requestSession(`/api/v1/me/consultations/${id}/checkout/`, 'POST', {}, signal)
  if (response.status === 503) throw new Error('PayPal indisponível. Retome o pagamento em Minhas consultas.')
  if (!response.ok) throw new Error(await responseError(response))
  const { approval_url } = await response.json()
  const url = new URL(approval_url)
  if (url.origin !== 'https://www.sandbox.paypal.com' || url.pathname !== '/checkoutnow'
    || url.username || url.password || url.hash || !url.searchParams.get('token')) {
    throw new Error('Destino de pagamento inválido.')
  }
  if (!signal.aborted) window.location.assign(url.href)
}

type Profile = { registration_complete: boolean }

export function BookingCheckout({ selection, asaasAvailable = false }: {
  selection: BookingSelection; asaasAvailable?: boolean
}) {
  const [profile, setProfile] = useState<Profile | null>()
  const [error, setError] = useState('')
  const [progress, setProgress] = useState('')
  const [reservedPix, setReservedPix] = useState<Consultation | null>(null)
  const [pixVerified, setPixVerified] = useState<PixResult | null>(null)
  const pixResultHeading = useRef<HTMLHeadingElement>(null)
  const action = useRef<AbortController | null>(null)
  useEffect(() => { if (pixVerified) pixResultHeading.current?.focus() }, [pixVerified])
  useEffect(() => {
    const controller = new AbortController()
    fetch('/api/v1/me/patient/', { cache: 'no-store', signal: controller.signal })
      .then(async response => {
        if (!response.ok) throw new Error(await responseError(response))
        const result = await response.json()
        if (!controller.signal.aborted) setProfile(result.profile)
      }).catch(() => { if (!controller.signal.aborted) setError('Não foi possível consultar seu cadastro. Recarregue a página.') })
    return () => { controller.abort(); action.current?.abort() }
  }, [])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (action.current || profile === undefined) return
    const data = new FormData(event.currentTarget)
    const controller = new AbortController()
    const { signal } = controller
    action.current = controller
    setError('')
    try {
      if (!profile?.registration_complete) {
        setProgress('Salvando dados…')
        const saved = await requestSession('/api/v1/me/patient/', 'PATCH', {
          cpf: String(data.get('cpf')), phone: String(data.get('phone')),
          ...(!profile ? { birth_date: String(data.get('birth_date')) } : {}),
        }, signal)
        if (!saved.ok) throw new Error(await responseError(saved))
        setProfile(await saved.json())
      }
      setProgress('Conferindo horário…')
      const response = await requestSession('/api/v1/me/consultations/', 'POST', {
        professional: selection.professionalId, starts_at: selection.startsAt, policy_version: '2026-12-08',
      }, signal)
      if (!response.ok) throw new Error(await responseError(response))
      const row: Consultation = await response.json()
      if (row.currency !== 'BRL' || row.amount_cents !== 10000) throw new Error('Valor alterado. Revise a consulta antes de pagar.')
      if (data.get('payment_method') === 'asaas') {
        setReservedPix(row)
        setProgress('')
        action.current = null
        return
      }
      setProgress('Abrindo PayPal Sandbox…')
      await openCheckout(row.id, signal)
    } catch (cause) {
      if (!signal.aborted) {
        setError(cause instanceof Error && !(cause instanceof TypeError) ? cause.message
          : 'Conexão interrompida. Confira Minhas consultas antes de repetir.')
        setProgress('')
        action.current = null
      }
    }
  }

  if (reservedPix) return <div className="space-y-4">
    <h2 ref={pixResultHeading} tabIndex={-1} className="text-xl font-semibold">{pixVerified?.title ?? 'Reserva criada — falta confirmar o pagamento'}</h2>
    <p>{selection.professionalName} · {consultationDate(selection.startsAt)} · R$ 100,00</p>
    {pixVerified ? <p role="status">{pixVerified.message}</p>
      : <AsaasPixCheckout row={reservedPix} expired={false} disabled={false} onStarted={() => {}}
        onVerified={setPixVerified} />}
    <Link href="/conta/consultas" className="inline-flex min-h-11 items-center underline">Ver minhas consultas</Link>
  </div>

  return <form className="space-y-5" onSubmit={submit} aria-busy={!!progress}>
    <h2 className="text-xl font-semibold">Revise e pague sua consulta</h2>
    <div className="space-y-2 rounded-xl bg-secondary p-5">
      <p className="text-sm font-medium">Consulta online · WhatsApp</p>
      <h3 className="break-words text-xl font-semibold">{selection.professionalName}</h3>
      <p>{consultationDate(selection.startsAt)} · Brasília</p>
      <Link href={`/psicologas/${selection.professionalId}`} className="inline-flex min-h-11 items-center text-sm underline">Alterar horário</Link>
    </div>
    {profile === undefined && !error && <p role="status">Conferindo cadastro…</p>}
    <fieldset disabled={!!progress || profile === undefined} className="min-w-0 space-y-4">
      {profile !== undefined && !profile?.registration_complete && <>
        <h3 className="font-semibold">Complete seu cadastro uma única vez</h3>
        <PatientFields needsBirth={!profile} />
      </>}
      <p className="flex justify-between border-t border-border pt-4 text-lg font-semibold"><span>Total</span><span>R$ 100,00</span></p>
      {asaasAvailable && <label className="block space-y-2 text-sm font-medium">Forma de pagamento de teste
        <select name="payment_method" className="block min-h-11 w-full rounded-md border border-input bg-white p-2" defaultValue="asaas">
          <option value="asaas">Pix · Asaas Sandbox</option><option value="paypal">PayPal Sandbox</option>
        </select>
      </label>}
      {asaasAvailable && <p className="text-sm">Pix de teste: simule somente no painel Sandbox do Asaas, nunca no aplicativo do banco. O prazo da reserva continua o mesmo.</p>}
      <p className="text-sm">PayPal Sandbox · Sem dinheiro real. Use uma conta Personal de teste. O horário fica protegido por até 15 minutos, no máximo até o início da consulta. Só o pagamento confirmado garante o agendamento.</p>
      <details className="text-sm"><summary className="cursor-pointer py-2 font-medium">Cancelamento e remarcação</summary>
        Com pelo menos 24 horas de antecedência, você pode cancelar ou remarcar sem custo. Pedidos tardios e faltas passam por análise. Se a profissional cancelar ou faltar, você poderá remarcar ou solicitar reembolso integral. O reembolso depende de confirmação financeira e não é automático.
      </details>
      <label className="flex min-h-11 items-center gap-3 text-sm"><input type="checkbox" required className="size-5 shrink-0" />Li e aceito a política de cancelamento e remarcação de 08/12/2026.</label>
      <Button type="submit" className="w-full" size="lg">{progress || 'Reservar R$ 100,00 e continuar para pagamento'}</Button>
    </fieldset>
    {error && <p role="alert" className="text-destructive">{error} <Link href="/conta/consultas" className="underline">Ver minhas consultas</Link></p>}
  </form>
}

export function PaymentReturn({ onVerified }: { onVerified: () => void }) {
  const [message, setMessage] = useState('')
  useEffect(() => {
    const query = new URLSearchParams(window.location.search)
    const id = query.get('paypal_consultation')
    if (!id || !/^[1-9]\d{0,14}$/.test(id)) return
    const controller = new AbortController()
    const { signal } = controller
    let timer: number
    async function verify(attempt: number) {
      if (query.has('paypal_cancelled')) {
        setMessage('Você saiu do PayPal. Confira a situação abaixo antes de retomar o pagamento.')
        return
      }
      setMessage('Conferindo o pagamento. Não pague novamente.')
      try {
        const response = await requestSession(`/api/v1/me/consultations/${Number(id)}/verify-payment/`, 'POST', {}, signal)
        if (signal.aborted) return
        if (!response.ok) {
          if (response.status === 409 && attempt < 2) {
            timer = window.setTimeout(() => void verify(attempt + 1), 3500)
            return
          }
          throw new Error('pending')
        }
        const row: Consultation = await response.json()
        if (signal.aborted) return
        onVerified()
        setMessage(row.status === 'confirmed' && row.payment_status === 'paid' && !row.needs_review
          ? `Pagamento recebido! Consulta confirmada com ${row.professional_name} em ${consultationDate(row.starts_at)} (Brasília).`
          : 'Pagamento em análise ou consulta encerrada. Confira o histórico antes de pagar novamente.')
      } catch {
        if (!signal.aborted) setMessage('Ainda não confirmamos o pagamento. Use “Verificar pagamento” antes de pagar novamente.')
      }
    }
    timer = window.setTimeout(() => void verify(0), 0)
    return () => { controller.abort(); window.clearTimeout(timer) }
  }, [onVerified])
  return message ? <p role="status" className="rounded-xl bg-secondary p-4 font-semibold">{message}</p> : null
}
