'use client'

import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { requestSession, responseError } from '@/lib/session-api'
import { draftLabels, savedDate, type ClinicalDraft, type DraftKind } from '@/lib/clinical-drafts'

type FormData = { occurred_on: string; demand: string; objectives: string; content: string }
const contentOf = (record?: ClinicalDraft): FormData => ({
  occurred_on: record?.occurred_on || '', demand: record?.demand || '',
  objectives: record?.objectives || '', content: record?.content || '',
})

export function ClinicalDraftEditor({ relationshipId, initial, kind, canWrite, onDirtyChange, onSaved, onDenied, onRefresh }: {
  relationshipId: number; initial?: ClinicalDraft; kind: DraftKind; canWrite: boolean
  onDirtyChange: (dirty: boolean) => void; onSaved: (record: ClinicalDraft) => void
  onDenied: () => void; onRefresh: () => void
}) {
  const [saved, setSaved] = useState(initial)
  const [form, setForm] = useState(() => contentOf(initial))
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [conflict, setConflict] = useState(false)
  const [remote, setRemote] = useState<ClinicalDraft | null>(null)
  const [uncertain, setUncertain] = useState(false)
  const controller = useRef<AbortController | null>(null)
  const feedback = useRef<HTMLDivElement>(null)
  const dirty = JSON.stringify(form) !== JSON.stringify(contentOf(saved))
  const listUrl = `/api/v1/me/professional/care-relationships/${relationshipId}/records/` as const

  useEffect(() => () => controller.current?.abort(), [])
  useEffect(() => {
    onDirtyChange(dirty || busy)
    return () => onDirtyChange(false)
  }, [dirty, busy, onDirtyChange])
  useEffect(() => {
    if (!dirty && !busy) return
    function beforeUnload(event: BeforeUnloadEvent) { event.preventDefault(); event.returnValue = '' }
    // Entrada e saída desta página usam navegação nativa: inclui voltar/avançar,
    // em vez de depender de bloqueadores não suportados do roteador cliente.
    window.addEventListener('beforeunload', beforeUnload)
    return () => {
      window.removeEventListener('beforeunload', beforeUnload)
    }
  }, [dirty, busy])

  function focusFeedback() { requestAnimationFrame(() => feedback.current?.focus()) }
  async function save(event: FormEvent) {
    event.preventDefault()
    if (controller.current || !canWrite || uncertain || conflict) return
    const operation = new AbortController()
    controller.current = operation
    setBusy(true); setError(''); setMessage('')
    let serverError = ''
    let definitiveFailure = false
    try {
      const response = await requestSession(saved ? `${listUrl}${saved.id}/` : listUrl,
        saved ? 'PATCH' : 'POST', saved ? { ...form, revision: saved.revision } : { ...form, kind }, operation.signal)
      if (response.status === 403 || response.status === 404) { onDenied(); return }
      if (response.status === 409) { setConflict(true); onRefresh() }
      if (!response.ok) {
        definitiveFailure = response.status >= 400 && response.status < 500
        serverError = await responseError(response)
        throw new Error('Falha da operação')
      }
      const result: ClinicalDraft = await response.json()
      if (operation.signal.aborted) return
      setSaved(result); setForm(contentOf(result)); setRemote(null)
      setMessage('Rascunho salvo no servidor. Ainda não é um registro finalizado.')
      onSaved(result)
      focusFeedback()
    } catch {
      if (!operation.signal.aborted) {
        // Erro de transporte pode ocorrer após a gravação: não repetir criação automaticamente.
        if (!definitiveFailure) setUncertain(true)
        setError(serverError || 'Conexão interrompida. Seu texto continua nesta tela, mas o salvamento não foi confirmado. Confira a lista no servidor antes de repetir.')
        focusFeedback()
      }
    } finally {
      if (controller.current === operation) controller.current = null
      if (!operation.signal.aborted) setBusy(false)
    }
  }

  async function compare() {
    if (!saved || controller.current) return
    const operation = new AbortController()
    controller.current = operation
    setBusy(true); setError('')
    try {
      const response = await fetch(`${listUrl}${saved.id}/`, { cache: 'no-store', credentials: 'same-origin', signal: operation.signal })
      if (response.status === 403 || response.status === 404) { onDenied(); return }
      if (!response.ok) throw new Error(await responseError(response))
      const data: ClinicalDraft = await response.json()
      if (!operation.signal.aborted) setRemote(data)
    } catch {
      if (!operation.signal.aborted) setError('Não foi possível consultar a versão salva. Seu texto local foi mantido.')
    } finally {
      if (controller.current === operation) controller.current = null
      if (!operation.signal.aborted) setBusy(false)
    }
  }

  async function finalize() {
    if (!saved || dirty || busy || uncertain || conflict || controller.current || !canWrite) return
    if (!window.confirm('Finalizar a versão salva deste registro? Revise paciente, data e conteúdo. O original não poderá ser editado ou excluído; correções serão feitas por adendos. Isto não é assinatura digital nem conclusão de consulta.')) return
    const operation = new AbortController()
    controller.current = operation
    setBusy(true); setError(''); setMessage('')
    let serverError = ''
    let definitiveFailure = false
    try {
      const response = await requestSession(`${listUrl}${saved.id}/finalize/`, 'POST', { revision: saved.revision, confirm: true }, operation.signal)
      if (response.status === 403 || response.status === 404) { onDenied(); return }
      if (response.status === 409) { setConflict(true); onRefresh() }
      if (!response.ok) {
        definitiveFailure = response.status >= 400 && response.status < 500
        serverError = await responseError(response)
        throw new Error('Falha na finalização')
      }
      const result: ClinicalDraft = await response.json()
      if (!operation.signal.aborted) onSaved(result)
    } catch {
      if (!operation.signal.aborted) {
        if (!definitiveFailure) setUncertain(true)
        setError(serverError || 'Finalização não confirmada. Consulte a versão salva antes de tentar novamente.')
        focusFeedback()
      }
    } finally {
      if (controller.current === operation) controller.current = null
      if (!operation.signal.aborted) setBusy(false)
    }
  }

  const inputClass = 'mt-2 block w-full min-w-0 rounded-md border border-input bg-white'
  return <section className="min-w-0 rounded-xl border border-border bg-white p-4 sm:p-6" aria-labelledby="draft-editor-title" aria-busy={busy}>
    <h3 id="draft-editor-title" className="text-xl font-semibold">{draftLabels[kind]} — rascunho</h3>
    <p className="mt-2 text-sm">Use apenas dados fictícios. A finalização preserva o original e não equivale a assinatura digital ou emissão de documento.</p>
    <p className="mt-2 text-sm">{saved ? `Última confirmação: ${savedDate(saved.updated_at)} (Brasília), versão ${saved.revision}.` : 'Este rascunho ainda não foi salvo.'} {dirty && 'Há alterações locais não salvas.'}</p>
    {!canWrite && <p role="status" className="mt-3">Acompanhamento encerrado: somente consulta, inclusive de rascunhos pendentes.</p>}
    <div ref={feedback} tabIndex={-1} className="my-4" id="draft-feedback">
      {error && <p role="alert" className="text-destructive">{error}</p>}
      {message && <p role="status">{message}</p>}
    </div>
    <form onSubmit={save} autoComplete="off">
      <fieldset disabled={busy || !canWrite} className="space-y-5">
        <legend className="sr-only">Conteúdo do rascunho de {draftLabels[kind]}</legend>
        <label className="block text-sm font-medium" htmlFor="draft-date">Data de referência clínica
          <input id="draft-date" type="date" className={inputClass} value={form.occurred_on} required onChange={event => setForm({ ...form, occurred_on: event.target.value })} aria-describedby="draft-date-help" />
        </label>
        <p id="draft-date-help" className="text-sm">Data da anamnese ou do atendimento referido. Não confirma consulta realizada nem altera pagamentos.</p>
        {([['demand', 'Demanda e contexto'], ['objectives', 'Objetivos do trabalho'], ['content', kind === 'anamnesis' ? 'Anamnese e informações relevantes' : 'Evolução e procedimentos adotados']] as const).map(([field, label]) => <label key={field} htmlFor={`draft-${field}`} className="block text-sm font-medium">{label}
          <textarea id={`draft-${field}`} className={`${inputClass} min-h-32 resize-y`} rows={field === 'content' ? 8 : 4} maxLength={20000} spellCheck={false} value={form[field]} onChange={event => setForm({ ...form, [field]: event.target.value })} aria-describedby="draft-feedback" />
        </label>)}
        {canWrite && <Button type="submit" disabled={!dirty || conflict || uncertain}>{busy ? 'Salvando…' : 'Salvar rascunho'}</Button>}
      </fieldset>
    </form>
    {saved && canWrite && <div className="mt-5 border-t border-border pt-4">
      <p className="mb-3 text-sm">Para finalizar, salve e revise todos os campos. Demanda, objetivos e registro são obrigatórios na finalização. Sem geração automática de diagnóstico.</p>
      <Button variant="outline" disabled={busy || dirty || conflict || uncertain} onClick={() => void finalize()}>Revisar e finalizar registro</Button>
    </div>}
    {(conflict || (uncertain && saved)) && <Button variant="outline" className="mt-4" disabled={busy} onClick={() => void compare()}>Comparar com a versão salva</Button>}
    {uncertain && <p className="mt-3 text-sm">Não repita a criação sem conferir os rascunhos na lista. A aplicação não recupera texto perdido ao fechar o navegador.</p>}
    {remote && <div className="mt-5 space-y-4 rounded-lg border border-border p-4">
      <h4 className="font-semibold">Versão {remote.revision} do servidor — {savedDate(remote.updated_at)} (Brasília)</h4>
      <p className="text-sm">Seu texto acima não foi substituído. Compare antes de escolher qual versão manter.</p>
      <dl className="space-y-3 text-sm">
        <div><dt>Data de referência</dt><dd>{remote.occurred_on}</dd></div>
        {(['demand', 'objectives', 'content'] as const).map(field => <div key={field}><dt>{field === 'demand' ? 'Demanda' : field === 'objectives' ? 'Objetivos' : 'Registro'}</dt><dd className="whitespace-pre-wrap break-words">{remote[field] || 'Não preenchido'}</dd></div>)}
      </dl>
      <div className="flex flex-wrap gap-3">
        {remote.status === 'draft' && <Button variant="outline" onClick={() => {
          if (!window.confirm('Descartar seu texto local e usar a versão do servidor?')) return
          setSaved(remote); setForm(contentOf(remote)); setRemote(null); setConflict(false); setUncertain(false); setError('')
        }}>Usar versão do servidor</Button>}
        {remote.status === 'finalized' && <Button onClick={() => {
          if (dirty && !window.confirm('Descartar o texto local e consultar o original finalizado?')) return
          onSaved(remote)
        }}>Consultar registro finalizado</Button>}
        {canWrite && remote.status === 'draft' && <Button onClick={() => {
          setSaved(remote); setRemote(null); setConflict(false); setUncertain(false); setError('')
          setMessage('Texto local mantido. Revise e clique em Salvar rascunho para gravar uma nova versão.')
        }}>Manter meu texto para nova revisão</Button>}
      </div>
    </div>}
  </section>
}
