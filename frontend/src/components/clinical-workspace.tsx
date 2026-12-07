'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import { Button } from '@/components/ui/button'
import { ClinicalDraftEditor } from '@/components/clinical-draft-editor'
import { ClinicalFinalizedRecord } from '@/components/clinical-finalized-record'
import { responseError } from '@/lib/session-api'
import { clinicalDate, draftLabels, savedDate, type ClinicalDraft, type DraftKind, type DraftPage } from '@/lib/clinical-drafts'

export function ClinicalWorkspace({ relationshipId, onDirtyChange }: {
  relationshipId: number; onDirtyChange: (dirty: boolean) => void
}) {
  const [data, setData] = useState<DraftPage | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [page, setPage] = useState(1)
  const [reload, setReload] = useState(0)
  const [editor, setEditor] = useState<{ kind: DraftKind; record?: ClinicalDraft; key: string } | null>(null)
  const dirty = useRef(false)
  const editorSequence = useRef(0)
  const request = useRef<AbortController | null>(null)
  const denied = useCallback(() => {
    request.current?.abort()
    setData(null); setEditor(null); dirty.current = false; onDirtyChange(false)
    setError('Acesso indisponível ou sessão expirada. O conteúdo foi removido desta tela. Entre novamente ou solicite revisão do vínculo.')
  }, [onDirtyChange])
  const refresh = useCallback(() => setReload(value => value + 1), [])
  const trackDirty = useCallback((value: boolean) => { dirty.current = value; onDirtyChange(value) }, [onDirtyChange])
  const listUrl = `/api/v1/me/professional/care-relationships/${relationshipId}/records/`

  useEffect(() => () => request.current?.abort(), [])
  useEffect(() => {
    function clearOnLeave() {
      request.current?.abort()
      setData(null); setEditor(null); dirty.current = false; onDirtyChange(false)
    }
    function restore(event: PageTransitionEvent) { if (event.persisted) refresh() }
    window.addEventListener('pagehide', clearOnLeave)
    window.addEventListener('pageshow', restore)
    return () => {
      window.removeEventListener('pagehide', clearOnLeave)
      window.removeEventListener('pageshow', restore)
    }
  }, [onDirtyChange, refresh])
  useEffect(() => {
    const controller = new AbortController()
    async function load() {
      setLoading(true); setError('')
      let serverError = ''
      try {
        const response = await fetch(`${listUrl}?page=${page}`, { cache: 'no-store', credentials: 'same-origin', signal: controller.signal })
        if (response.status === 403 || response.status === 404) { if (!controller.signal.aborted) denied(); return }
        if (!response.ok) { serverError = await responseError(response); throw new Error('Falha da API') }
        const result: DraftPage = await response.json()
        if (!controller.signal.aborted) setData(result)
      } catch {
        if (!controller.signal.aborted) setError(serverError || 'Não foi possível carregar o prontuário. Isso não significa ausência de registros.')
      } finally { if (!controller.signal.aborted) setLoading(false) }
    }
    void load()
    return () => controller.abort()
  }, [listUrl, page, reload, denied])

  function mayReplace() {
    return !dirty.current || window.confirm('Há texto não salvo. Deseja descartá-lo e trocar de rascunho?')
  }
  async function open(id: number) {
    if (!mayReplace()) return
    request.current?.abort()
    const controller = new AbortController()
    request.current = controller
    setError('')
    let serverError = ''
    try {
      const response = await fetch(`${listUrl}${id}/`, { cache: 'no-store', credentials: 'same-origin', signal: controller.signal })
      if (response.status === 403 || response.status === 404) { if (!controller.signal.aborted) denied(); return }
      if (!response.ok) { serverError = await responseError(response); throw new Error('Falha da API') }
      const record: ClinicalDraft = await response.json()
      if (!controller.signal.aborted) {
        editorSequence.current += 1
        setEditor({ kind: record.kind, record, key: `record-${record.id}-${editorSequence.current}` })
        requestAnimationFrame(() => document.getElementById('draft-editor-heading')?.focus())
      }
    } catch {
      if (!controller.signal.aborted) setError(serverError || 'Não foi possível abrir o rascunho. O conteúdo atual não foi substituído.')
    }
  }
  function newDraft(kind: DraftKind) {
    if (!mayReplace()) return
    request.current?.abort()
    editorSequence.current += 1
    setEditor({ kind, key: `new-${kind}-${editorSequence.current}` })
    requestAnimationFrame(() => document.getElementById('draft-editor-heading')?.focus())
  }
  function saved(record: ClinicalDraft) {
    if (record.status === 'finalized') {
      editorSequence.current += 1
      setEditor({ kind: record.kind, record, key: `finalized-${record.id}-${editorSequence.current}` })
      requestAnimationFrame(() => document.getElementById('draft-editor-heading')?.focus())
    }
    setData(current => current ? {
      ...current,
      results: current.results.some(item => item.id === record.id)
        ? current.results.map(item => item.id === record.id ? record : item)
        : [record, ...current.results],
      count: current.count + (current.results.some(item => item.id === record.id) ? 0 : 1),
    } : null)
  }

  return <section className="min-w-0 space-y-5" aria-labelledby="clinical-title" aria-busy={loading}>
    <a href="/profissional/pacientes" className="inline-flex min-h-11 items-center font-medium underline">Voltar aos meus pacientes</a>
    <h2 id="clinical-title" className="text-xl font-semibold">Prontuário — registros e histórico</h2>
    <p className="development-note">Ambiente de desenvolvimento, exclusivo para dados fictícios. Finalização interna e adendos não são assinatura ou emissão de documentos. Sem atendimento real; menores ainda não estão habilitados.</p>
    {error && <p role="alert" className="text-destructive">{error}</p>}
    <Button variant="outline" disabled={loading} onClick={refresh}>Recarregar lista do servidor</Button>
    {loading && <p role="status">Carregando prontuário autorizado…</p>}
    {data && <>
      <div className="sticky top-0 z-10 rounded-xl border border-border bg-secondary p-4" aria-label="Identificação do paciente">
        <p className="break-words font-semibold">Paciente: {data.relationship.patient_name}</p>
        <p className="text-sm">Nascimento: {clinicalDate(data.relationship.birth_date)} · Dados autodeclarados.</p>
        <p className="break-words text-sm">Profissional: {data.relationship.professional_name}</p>
        <p className="text-sm">{data.relationship.can_write ? 'Vínculo ativo — rascunhos editáveis' : 'Vínculo encerrado — somente consulta'}</p>
      </div>
      <div className="flex flex-wrap gap-3">
        {data.relationship.can_write && <><Button onClick={() => newDraft('anamnesis')}>Nova anamnese</Button><Button variant="outline" onClick={() => newDraft('evolution')}>Nova evolução</Button></>}
      </div>
      <p className="text-sm">{data.count} registro(s), em ordem de referência clínica. Só aparecem registros de sua autoria neste vínculo.</p>
      {!data.results.length && <p>Nenhum registro salvo neste vínculo.</p>}
      <ul className="space-y-3">
        {data.results.map(item => <li key={item.id} className="flex min-w-0 flex-wrap items-center justify-between gap-3 rounded-xl border border-border p-4">
          <div><h3 className="font-semibold">{draftLabels[item.kind]} · {clinicalDate(item.occurred_on)}</h3><p className="text-sm">{item.status === 'finalized' ? 'Finalizado' : 'Rascunho'} · versão {item.revision} · {item.finalized_at ? `finalizado ${savedDate(item.finalized_at)}` : `salvo ${savedDate(item.updated_at)}`} (Brasília)</p></div>
          <Button variant="outline" onClick={() => void open(item.id)}>{item.status === 'finalized' ? 'Consultar registro finalizado' : data.relationship.can_write ? 'Abrir rascunho' : 'Consultar rascunho'}</Button>
        </li>)}
      </ul>
      <nav aria-label="Páginas de rascunhos" className="flex flex-wrap items-center gap-3">
        <Button variant="outline" disabled={loading || page === 1} onClick={() => setPage(value => value - 1)}>Anterior</Button><span>Página {page}</span><Button variant="outline" disabled={loading || !data.next} onClick={() => setPage(value => value + 1)}>Próxima</Button>
      </nav>
      {editor && <div><h3 id="draft-editor-heading" tabIndex={-1} className="mb-4 text-lg font-semibold">Registro do paciente identificado acima</h3>
        {editor.record?.status === 'finalized'
          ? <ClinicalFinalizedRecord key={editor.key} relationshipId={relationshipId} record={editor.record} canWrite={data.relationship.can_write} onDirtyChange={trackDirty} onDenied={denied} onRefresh={refresh} />
          : <ClinicalDraftEditor key={editor.key} relationshipId={relationshipId} initial={editor.record} kind={editor.kind} canWrite={data.relationship.can_write} onDirtyChange={trackDirty} onSaved={saved} onDenied={denied} onRefresh={refresh} />}
      </div>}
    </>}
  </section>
}
