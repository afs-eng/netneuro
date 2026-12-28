'use client'

import { useEffect, useRef, useState, type FormEvent } from 'react'
import { CalendarDays, ChevronLeft, ChevronRight, Clock3, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { ReloadButton } from '@/components/reload-button'
import { requestSession, responseError } from '@/lib/session-api'
import { addDays, brasiliaDate, monthCells, shiftMonth } from '@/lib/public-calendar'
import {
  weekDates, effectiveDay, weekdayOf, updateCalendarWindow, removeCalendarWindow,
  blockCalendarDay, restoreCalendarDay, type CalendarSchedule, type CalendarScope,
} from '@/lib/professional-calendar'
import { ProfessionalCalendarBoard, type CalendarEdit } from '@/components/professional-calendar-board'
import { ProfessionalAvailabilityPreview } from '@/components/professional-availability-preview'
import styles from './professional-calendar.module.css'

const weekdays = ['segunda-feira', 'terça-feira', 'quarta-feira', 'quinta-feira', 'sexta-feira', 'sábado', 'domingo']
const monthFormat = new Intl.DateTimeFormat('pt-BR', { timeZone: 'UTC', month: 'long', year: 'numeric' })
const dayFormat = new Intl.DateTimeFormat('pt-BR', { timeZone: 'UTC', weekday: 'long', day: 'numeric', month: 'long' })
const shortFormat = new Intl.DateTimeFormat('pt-BR', { timeZone: 'UTC', day: 'numeric', month: 'short' })
const asDate = (date: string) => new Date(`${date}T12:00:00Z`)

export function ProfessionalAvailabilityEditor({ suspended, professionalId, preferencesRevision }: {
  suspended: boolean; professionalId: number; preferencesRevision: number
}) {
  const [schedule, setSchedule] = useState<CalendarSchedule | null>(null)
  const [loadError, setLoadError] = useState('')
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const [conflict, setConflict] = useState(false)
  const [today] = useState(() => brasiliaDate())
  const [selectedDate, setSelectedDate] = useState(today)
  const [view, setView] = useState<'week' | 'day'>('week')
  const [miniMonth, setMiniMonth] = useState(today.slice(0, 7))
  const [editing, setEditing] = useState<CalendarEdit | null>(null)
  const dialog = useRef<HTMLDialogElement>(null)
  const startInput = useRef<HTMLInputElement>(null)
  const createButton = useRef<HTMLButtonElement>(null)
  const returnFocus = useRef<HTMLElement | null>(null)
  const mutation = useRef<AbortController | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    fetch('/api/v1/me/professional/availability/', { cache: 'no-store', credentials: 'same-origin', signal: controller.signal })
      .then(async response => {
        if (!response.ok) throw new Error(await responseError(response))
        const data: CalendarSchedule = await response.json()
        if (!controller.signal.aborted) setSchedule(data)
      })
      .catch(error => {
        if (!controller.signal.aborted) setLoadError(error instanceof Error && !(error instanceof TypeError)
          ? error.message : 'Falha de conexão ao carregar sua disponibilidade.')
      })
    return () => { controller.abort(); mutation.current?.abort() }
  }, [])

  useEffect(() => {
    if (editing && dialog.current && !dialog.current.open) {
      dialog.current.showModal()
      startInput.current?.focus()
    }
    if (!editing && dialog.current?.open) dialog.current.close()
  }, [editing])

  function selectDate(date: string) {
    setSelectedDate(date)
    setMiniMonth(date.slice(0, 7))
  }

  function openEditor(edit: CalendarEdit) {
    if (suspended || busy || conflict) return
    returnFocus.current = document.activeElement instanceof HTMLElement ? document.activeElement : null
    setError('')
    setMessage('')
    setSelectedDate(edit.date)
    setEditing(edit)
  }

  function closeEditor() {
    setEditing(null)
    setError('')
    restoreFocus()
  }

  function restoreFocus() {
    requestAnimationFrame(() => {
      const target = returnFocus.current
      if (target?.isConnected && !target.hasAttribute('disabled')) target.focus()
      else if (!createButton.current?.disabled) createButton.current?.focus()
    })
  }

  async function persist(next: CalendarSchedule, notice: string) {
    if (busy || suspended || conflict) return
    const controller = new AbortController()
    mutation.current = controller
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const response = await requestSession('/api/v1/me/professional/availability/', 'PATCH', next, controller.signal)
      if (!response.ok) {
        if (response.status === 409) setConflict(true)
        throw new Error(await responseError(response))
      }
      const updated: CalendarSchedule = await response.json()
      if (!controller.signal.aborted) {
        setSchedule(updated)
        setMessage(notice)
        if (editing) selectDate(editing.date)
        setEditing(null)
        restoreFocus()
      }
    } catch (error) {
      if (!controller.signal.aborted) setError(error instanceof Error && !(error instanceof TypeError)
        ? error.message : 'Falha de conexão. Seus campos foram mantidos; tente novamente.')
    } finally { if (!controller.signal.aborted) setBusy(false) }
  }

  function saveWindow(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!schedule || !editing) return
    if (editing.start >= editing.end) { setError('O fim deve ser posterior ao início.'); return }
    void persist(updateCalendarWindow(schedule, editing.date, editing.scope, editing.index, { start: editing.start, end: editing.end }),
      editing.scope === 'weekly' ? 'Rotina semanal salva. A alteração vale para todas as semanas, exceto dias com exceção.' : 'Disponibilidade desta data salva. A rotina semanal foi preservada.')
  }

  const week = weekDates(selectedDate)
  const selected = schedule ? effectiveDay(schedule, selectedDate) : null
  const disabled = busy || suspended || conflict

  return <section aria-labelledby="availability-title" className={styles.calendar}>
    <div className={styles.titleBar}>
      <div className={styles.title}><span className={styles.calendarIcon}><CalendarDays aria-hidden="true" /></span><div><h3 id="availability-title">Minha agenda</h3><p>Organize seus períodos de atendimento.</p></div></div>
      <Button ref={createButton} type="button" disabled={!schedule || disabled} onClick={() => openEditor({ date: selectedDate, scope: 'date', index: null, start: '09:00', end: '11:00' })}><span aria-hidden="true" className="text-xl leading-none">+</span> Disponibilidade</Button>
    </div>
    {suspended && <p role="status" className={styles.notice}>Perfil suspenso. Você pode consultar a agenda, mas a edição está bloqueada.</p>}
    {loadError ? <div role="alert" className={styles.feedback}><p>{loadError}</p><ReloadButton /></div>
      : !schedule ? <div role="status" className={styles.loading}>Carregando sua agenda…</div>
        : <>
          {error && !editing && <p role="alert" className={styles.error}>{error}</p>}
          {message && <p role="status" className={styles.success}>{message} Confira abaixo os horários realmente oferecidos ao paciente.</p>}
          {conflict && <div role="alert" className={styles.feedback}><p>A agenda mudou em outra sessão. Anote seus campos e recarregue para editar a versão atual.</p><ReloadButton /></div>}
          <div className={styles.layout}>
            <aside className={styles.sidebar} aria-label="Navegação e resumo da agenda">
              <div className={styles.miniToolbar}><strong>{monthFormat.format(asDate(`${miniMonth}-01`))}</strong><div><Button size="icon" variant="ghost" aria-label="Mês anterior no minicalendário" onClick={() => setMiniMonth(shiftMonth(miniMonth, -1))}><ChevronLeft aria-hidden="true" /></Button><Button size="icon" variant="ghost" aria-label="Próximo mês no minicalendário" onClick={() => setMiniMonth(shiftMonth(miniMonth, 1))}><ChevronRight aria-hidden="true" /></Button></div></div>
              <div className={styles.miniGrid} aria-label="Escolher dia no mês">
                {['D', 'S', 'T', 'Q', 'Q', 'S', 'S'].map((day, index) => <span key={`week-${index}`} aria-hidden="true">{day}</span>)}
                {monthCells(miniMonth).map((date, index) => date ? <button key={date} type="button" aria-label={dayFormat.format(asDate(date))} aria-pressed={date === selectedDate} data-today={date === today} onClick={() => selectDate(date)}>{Number(date.slice(-2))}</button> : <span key={`empty-${index}`} />)}
              </div>
              <div className={styles.legend}><h4>Minha agenda</h4><p><span className={styles.dot} />Rotina semanal</p><p><span className={styles.specialDot} />Dia especial</p><p><span className={styles.blockedDot} />Dia bloqueado</p></div>
              <div className={styles.sideHelp}><Clock3 aria-hidden="true" className="size-4" /><p>Horário de Brasília<br /><span>As faixas incluem o intervalo final.</span></p></div>
            </aside>
            <div className={styles.main}>
              <div className={styles.toolbar}>
                <div className={styles.dateControls}><Button variant="outline" onClick={() => selectDate(today)}>Hoje</Button><Button variant="ghost" size="icon" aria-label={view === 'week' ? 'Semana anterior' : 'Dia anterior'} onClick={() => selectDate(addDays(selectedDate, view === 'week' ? -7 : -1))}><ChevronLeft aria-hidden="true" /></Button><Button variant="ghost" size="icon" aria-label={view === 'week' ? 'Próxima semana' : 'Próximo dia'} onClick={() => selectDate(addDays(selectedDate, view === 'week' ? 7 : 1))}><ChevronRight aria-hidden="true" /></Button></div>
                <p aria-live="polite" className={styles.range}>{view === 'week' ? `${shortFormat.format(asDate(week[0]))} – ${shortFormat.format(asDate(week[6]))}` : shortFormat.format(asDate(selectedDate))}<span>{selectedDate.slice(0, 4)}</span></p>
                <label className={styles.viewLabel}><span className="sr-only">Visualização da agenda</span><select value={view} onChange={event => setView(event.target.value as 'week' | 'day')}><option value="week">Semana</option><option value="day">Dia</option></select></label>
              </div>
              <label className={styles.mobileDate}>Ir para data<input type="date" value={selectedDate} min="1900-01-01" max="2100-12-31" onChange={event => { if (/^\d{4}-\d{2}-\d{2}$/.test(event.target.value)) selectDate(event.target.value) }} /></label>
              <ProfessionalCalendarBoard schedule={schedule} dates={view === 'week' ? week : [selectedDate]} selectedDate={selectedDate} today={today} disabled={disabled} onSelect={selectDate} onEdit={openEditor} />
              {!week.some(date => effectiveDay(schedule, date).windows.length) && <p className={styles.empty}>Sem disponibilidade nesta semana. Use <strong>+ Disponibilidade</strong> para adicionar uma faixa.</p>}
              <p className={styles.gridHint}>Clique em um espaço para criar uma faixa ou em um bloco para editar. No celular, use a visualização Dia ou deslize a grade.</p>
            </div>
          </div>
          <div className={styles.daySummary}>
            <div><h4>{dayFormat.format(asDate(selectedDate))}</h4><p>{selected?.exceptional ? selected.windows.length ? 'Disponibilidade especial desta data' : 'Dia inteiro bloqueado' : 'Segue sua rotina semanal'}</p></div>
            <div className={styles.summaryWindows}>{selected?.windows.length ? selected.windows.map((window, index) => <Button key={index} variant="outline" disabled={disabled} onClick={() => openEditor({ date: selectedDate, scope: selected.exceptional ? 'date' : 'weekly', index, ...window })}>{window.start} – {window.end}</Button>) : <span>Sem faixas neste dia.</span>}</div>
            <div className={styles.summaryActions}>{selected?.exceptional && <Button variant="link" disabled={disabled} onClick={() => void persist(restoreCalendarDay(schedule, selectedDate), 'Exceção removida. Este dia voltou a seguir a rotina semanal.')}>Restaurar rotina</Button>}<Button variant="link" disabled={disabled || (selected?.exceptional && !selected.windows.length)} onClick={() => void persist(blockCalendarDay(schedule, selectedDate), 'Dia bloqueado. A rotina das outras datas foi preservada.')}>Bloquear este dia</Button></div>
          </div>
          <ProfessionalAvailabilityPreview professionalId={professionalId} date={selectedDate} scheduleRevision={schedule.revision} preferencesRevision={preferencesRevision} />
          {schedule.exceptions.length > 0 && <label className={styles.exceptionsSelect}>Dias com exceção ({schedule.exceptions.length})<select value="" onChange={event => { if (event.target.value) selectDate(event.target.value) }}><option value="">Ir para um dia especial ou bloqueado</option>{schedule.exceptions.map(item => <option key={item.date} value={item.date}>{item.date.split('-').reverse().join('/')} — {item.windows.length ? 'dia especial' : 'bloqueado'}</option>)}</select></label>}
        </>}
    <p id="availability-help" className={styles.footnote}>Esta agenda configura faixas, não consultas confirmadas. A publicação dos horários depende do perfil aprovado, de consulta e intervalo caberem na faixa e de não haver ocupação. Confira a prévia do paciente após salvar.</p>
    <dialog ref={dialog} aria-labelledby="calendar-dialog-title" aria-describedby="calendar-dialog-help" className={styles.dialog}
      onKeyDown={event => {
        if (event.key !== 'Tab') return
        const controls = Array.from(event.currentTarget.querySelectorAll<HTMLElement>('button:not(:disabled), input:not(:disabled), select:not(:disabled)'))
        const first = controls[0]
        const last = controls.at(-1)
        if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus() }
        else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus() }
      }}
      onCancel={event => { if (busy) event.preventDefault(); else closeEditor() }}
      onClose={() => { if (!dialog.current?.open) setEditing(null) }}>
      {editing && <form onSubmit={saveWindow} aria-busy={busy}>
        <div className={styles.dialogHeading}><h3 id="calendar-dialog-title">{editing.index === null ? 'Nova disponibilidade' : 'Editar disponibilidade'}</h3><Button type="button" size="icon" variant="ghost" disabled={busy} aria-label="Fechar edição de disponibilidade" onClick={closeEditor}><X aria-hidden="true" /></Button></div>
        <p id="calendar-dialog-help" className={styles.dialogHelp}>{editing.scope === 'weekly' ? `Repete toda ${weekdays[weekdayOf(editing.date)]}. Alterar esta faixa modifica a rotina de todas as semanas; exceções são preservadas.` : 'Vale somente para esta data. As outras faixas deste dia são preservadas; a rotina semanal não muda.'}</p>
        {error && <p role="alert" className={styles.error}>{error}</p>}
        {conflict && <p role="alert" className={styles.error}>Versão desatualizada. Anote os campos, feche e recarregue a agenda.</p>}
        <fieldset disabled={disabled} className={styles.dialogFields}><legend className="sr-only">Período de disponibilidade</legend>
          <label>Data de referência<input type="date" required value={editing.date} disabled={editing.index !== null} min="1900-01-01" max="2100-12-31" onChange={event => setEditing({ ...editing, date: event.target.value })} /></label>
          <div className={styles.timeFields}><label>Início<input ref={startInput} type="time" step={60} required value={editing.start} onChange={event => setEditing({ ...editing, start: event.target.value })} /></label><label>Fim, incluindo intervalo<input type="time" step={60} required value={editing.end} onChange={event => setEditing({ ...editing, end: event.target.value })} /></label></div>
          <label>Repetição<select value={editing.scope} disabled={editing.index !== null} onChange={event => setEditing({ ...editing, scope: event.target.value as CalendarScope })}><option value="date">Somente nesta data</option><option value="weekly">Toda semana neste dia</option></select></label>
          <p className={styles.dialogHelp}>Informe a faixa completa em que pode atender. A consulta e o intervalo precisam caber dentro dela. Nenhuma alteração é feita antes de salvar.</p>
        </fieldset>
        <div className={styles.dialogFooter}>{editing.index !== null && <Button type="button" variant="link" className="text-destructive" disabled={disabled} onClick={() => schedule && void persist(removeCalendarWindow(schedule, editing.date, editing.scope, editing.index!), editing.scope === 'weekly' ? 'Faixa removida da rotina semanal.' : 'Faixa removida desta data. Se não restaram faixas, o dia ficou bloqueado.')}>Remover faixa</Button>}<Button type="button" variant="outline" disabled={busy} onClick={closeEditor}>Cancelar</Button><Button type="submit" disabled={disabled}>{busy ? 'Salvando…' : 'Salvar na agenda'}</Button></div>
      </form>}
    </dialog>
  </section>
}
