'use client'

import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { requestSession, responseError } from '@/lib/session-api'
import { clinicalDate, draftLabels, savedDate, type AddendaPage, type ClinicalAddendum, type ClinicalDraft } from '@/lib/clinical-drafts'

export function ClinicalFinalizedRecord({ relationshipId, record, canWrite, onDirtyChange, onDenied, onRefresh }: {
  relationshipId: number; record: ClinicalDraft; canWrite: boolean
  onDirtyChange: (dirty: boolean) => void; onDenied: () => void; onRefresh: () => void
}) {
  const [data, setData] = useState<AddendaPage | null>(null)
  const [page, setPage] = useState(1)
  const [reload, setReload] = useState(0)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [blocked, setBlocked] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [reason, setReason] = useState('')
  const [content, setContent] = useState('')
  const controller = useRef<AbortController | null>(null)
  const feedback = useRef<HTMLDivElement>(null)
  const dirty = !!reason || !!content
  const url = `/api/v1/me/professional/care-relationships/${relationshipId}/records/${record.id}/addenda/` as const

  useEffect(() => () => controller.current?.abort(), [])
  useEffect(() => {
    onDirtyChange(dirty || busy)
    return () => onDirtyChange(false)
  }, [dirty, busy, onDirtyChange])
  useEffect(() => {
    if (!dirty && !busy) return
    function beforeUnload(event: BeforeUnloadEvent) { event.preventDefault(); event.returnValue = '' }
    window.addEventListener('beforeunload', beforeUnload)
    return () => window.removeEventListener('beforeunload', beforeUnload)
  }, [dirty, busy])
  useEffect(() => {
    const operation = new AbortController()
    async function load() {
      setLoading(true)
      try {
        const response = await fetch(`${url}?page=${page}`, { cache: 'no-store', credentials: 'same-origin', signal: operation.signal })
        if (response.status === 403 || response.status === 404) { onDenied(); return }
        if (!response.ok) throw new Error('Falha da API')
        const result: AddendaPage = await response.json()
        if (!operation.signal.aborted) setData(result)
      } catch {
        if (!operation.signal.aborted) { setData(null); setError('Não foi possível consultar os adendos. Isso não significa ausência de correções.') }
      } finally { if (!operation.signal.aborted) setLoading(false) }
    }
    void load()
    return () => operation.abort()
  }, [url, page, reload, onDenied])

  async function append(event: FormEvent) {
    event.preventDefault()
    if (!canWrite || !data || loading || blocked || controller.current) return
    if (!window.confirm('Registrar este adendo de forma permanente? Confira o original e os adendos já existentes. A justificativa e o texto não poderão ser editados ou excluídos.')) return
    const operation = new AbortController()
    controller.current = operation
    setBusy(true); setError(''); setMessage('')
    let serverError = ''
    let definitiveFailure = false
    try {
      const response = await requestSession(url, 'POST', { revision: data.revision, reason, content, confirm: true }, operation.signal)
      if (response.status === 403 || response.status === 404) { onDenied(); return }
      if (!response.ok) {
        definitiveFailure = response.status >= 400 && response.status < 500 && response.status !== 409
        serverError = await responseError(response)
        throw new Error('Falha ao registrar adendo')
      }
      const result: ClinicalAddendum = await response.json()
      if (!operation.signal.aborted) {
        setReason(''); setContent('')
        setMessage(`Adendo registrado no servidor em ${savedDate(result.created_at)} (Brasília), revisão ${result.revision}. Original preservado.`)
        setPage(1); setReload(value => value + 1); onRefresh()
      }
    } catch {
      if (!operation.signal.aborted) {
        if (!definitiveFailure) setBlocked(true)
        setError(serverError || 'Gravação não confirmada. Seu texto foi mantido. Consulte os adendos no servidor antes de repetir o envio.')
      }
    } finally {
      if (controller.current === operation) controller.current = null
      if (!operation.signal.aborted) {
        setBusy(false)
        requestAnimationFrame(() => feedback.current?.focus())
      }
    }
  }

  return <section className="min-w-0 space-y-5 rounded-xl border border-border bg-white p-4 sm:p-6" aria-labelledby="finalized-title">
    <h3 id="finalized-title" className="text-xl font-semibold">{draftLabels[record.kind]} — registro finalizado</h3>
    <p role="status">Original preservado. Correções somente por adendos; não há edição, exclusão ou reabertura.</p>
    <p className="text-sm">Finalização interna confirmada. Não equivale a assinatura digital ou emissão de documento. Somente dados fictícios.</p>
    <dl className="space-y-3 text-sm">
      <div><dt className="font-semibold">Identificação preservada na finalização</dt><dd className="break-words">{record.patient_name_at_finalization} · nascimento {record.birth_date_at_finalization && clinicalDate(record.birth_date_at_finalization)}</dd></div>
      <div><dt className="font-semibold">Autoria</dt><dd className="break-words">{record.professional_name_at_finalization} · CRP {record.crp_at_finalization} · conta #{record.author}</dd></div>
      <div><dt className="font-semibold">Datas do original</dt><dd>Referência clínica: {clinicalDate(record.occurred_on)}. Lançamento: {savedDate(record.created_at)}. Finalização: {record.finalized_at && savedDate(record.finalized_at)} (Brasília).</dd></div>
      {([['demand', 'Demanda e contexto'], ['objectives', 'Objetivos do trabalho'], ['content', 'Registro original']] as const).map(([field, label]) => <div key={field}><dt className="font-semibold">{label}</dt><dd className="whitespace-pre-wrap break-words">{record[field]}</dd></div>)}
    </dl>
    <div ref={feedback} tabIndex={-1} id="addendum-feedback">
      {error && <p role="alert" className="text-destructive">{error}</p>}
      {message && <p role="status">{message}</p>}
    </div>
    <section aria-labelledby="addenda-title" aria-busy={loading} className="space-y-4 border-t border-border pt-5">
      <h4 id="addenda-title" className="font-semibold">Adendos ao original</h4>
      <Button variant="outline" disabled={loading || busy} onClick={() => { setError(''); setReload(value => value + 1) }}>Recarregar adendos do servidor</Button>
      {loading && <p role="status">Consultando correções registradas…</p>}
      {data && <>
        <p className="text-sm">{data.count} adendo(s), na ordem do lançamento. Revisão atual: {data.revision}.</p>
        {data.results.map(item => <article key={item.id} className="space-y-2 rounded-lg border border-border p-4 text-sm">
          <h5 className="font-semibold">Adendo · revisão {item.revision}</h5>
          <p>Autoria: conta #{item.author} · lançado em {savedDate(item.created_at)} (Brasília)</p>
          <p className="whitespace-pre-wrap break-words"><strong>Justificativa:</strong> {item.reason}</p>
          <p className="whitespace-pre-wrap break-words">{item.content}</p>
        </article>)}
        <nav aria-label="Páginas de adendos" className="flex flex-wrap items-center gap-3">
          <Button variant="outline" disabled={loading || busy || page === 1} onClick={() => setPage(value => value - 1)}>Adendos anteriores</Button><span>Página {page}</span><Button variant="outline" disabled={loading || busy || !data.next} onClick={() => setPage(value => value + 1)}>Próximos adendos</Button>
        </nav>
      </>}
    </section>
    {canWrite ? <form onSubmit={append} autoComplete="off" className="space-y-4 border-t border-border pt-5">
      <h4 className="font-semibold">Novo adendo justificado</h4>
      <p className="text-sm">Explique o motivo e identifique claramente a correção ou o complemento. Um adendo anterior também só pode ser corrigido por outro adendo.</p>
      <fieldset disabled={busy} className="space-y-4">
        <legend className="sr-only">Justificativa e conteúdo do novo adendo</legend>
        <label htmlFor="addendum-reason" className="block text-sm font-medium">Justificativa obrigatória<textarea id="addendum-reason" className="mt-2 block min-h-24 w-full rounded-md border border-input bg-white" required maxLength={2000} value={reason} onChange={event => setReason(event.target.value)} spellCheck={false} aria-describedby="addendum-feedback" /></label>
        <label htmlFor="addendum-content" className="block text-sm font-medium">Correção ou complemento<textarea id="addendum-content" className="mt-2 block min-h-40 w-full rounded-md border border-input bg-white" required maxLength={20000} value={content} onChange={event => setContent(event.target.value)} spellCheck={false} aria-describedby="addendum-feedback" /></label>
        <Button type="submit" disabled={!data || loading || blocked || !reason.trim() || !content.trim()}>{busy ? 'Registrando…' : 'Revisar e registrar adendo'}</Button>
      </fieldset>
      {blocked && <p className="text-sm">Envio bloqueado por conflito ou resultado incerto. Recarregue e confira todos os adendos antes de repetir. Para uma nova tentativa, reabra este registro após a conferência; a aplicação pedirá confirmação antes de descartar seu texto local.</p>}
    </form> : <p role="status">Acompanhamento encerrado: original e adendos somente para consulta. Novas correções dependem de procedimento autorizado ainda não disponível.</p>}
  </section>
}
