'use client'

import { useEffect, useRef } from 'react'
import { effectiveDay, type CalendarSchedule, type CalendarScope } from '@/lib/professional-calendar'
import styles from './professional-calendar.module.css'

const dateFormat = new Intl.DateTimeFormat('pt-BR', { timeZone: 'UTC', weekday: 'long', day: 'numeric', month: 'long' })
const weekdayFormat = new Intl.DateTimeFormat('pt-BR', { timeZone: 'UTC', weekday: 'short' })
const minutes = (time: string) => Number(time.slice(0, 2)) * 60 + Number(time.slice(3, 5))

export type CalendarEdit = { date: string; scope: CalendarScope; index: number | null; start: string; end: string }

export function ProfessionalCalendarBoard({ schedule, dates, selectedDate, today, disabled, onSelect, onEdit }: {
  schedule: CalendarSchedule; dates: string[]; selectedDate: string; today: string; disabled: boolean
  onSelect: (date: string) => void; onEdit: (edit: CalendarEdit) => void
}) {
  const scroll = useRef<HTMLDivElement>(null)
  const days = dates.map(date => ({ date, ...effectiveDay(schedule, date) }))
  const allWindows = days.flatMap(day => day.windows)
  const firstHour = Math.min(6, ...allWindows.map(window => Math.floor(minutes(window.start) / 60)))
  const lastHour = Math.max(22, ...allWindows.map(window => Math.ceil(minutes(window.end) / 60)))
  const hours = Array.from({ length: lastHour - firstHour }, (_, index) => firstHour + index)
  useEffect(() => {
    if (scroll.current) scroll.current.scrollTop = (8 - firstHour) * 56
  }, [firstHour])

  return <div ref={scroll} className={styles.scroll} role="region" aria-label="Grade de disponibilidade por horário" tabIndex={0}>
    <div className={styles.board} style={{ gridTemplateColumns: `52px repeat(${dates.length}, minmax(${dates.length === 1 ? '0px' : '90px'}, 1fr))` }}>
      <div className={styles.zone}>GMT−3</div>
      {days.map(day => <div key={day.date} className={styles.dayHeading} data-selected={day.date === selectedDate}>
        <button type="button" className={styles.daySelect} onClick={() => onSelect(day.date)} aria-label={`Selecionar ${dateFormat.format(new Date(`${day.date}T12:00:00Z`))}`} aria-pressed={selectedDate === day.date}>
          <span className={styles.weekday}>{weekdayFormat.format(new Date(`${day.date}T12:00:00Z`)).replace('.', '')}</span>
          <span className={styles.dayNumber} data-today={day.date === today}>{Number(day.date.slice(-2))}</span>
        </button>
        <span className={styles.dayKind}>{day.exceptional ? day.windows.length ? 'Dia especial' : 'Bloqueado' : 'Rotina semanal'}</span>
      </div>)}
      <div className={styles.timeRail} style={{ height: hours.length * 56 }} aria-hidden="true">
        {hours.map(hour => <span key={hour} style={{ top: (hour - firstHour) * 56 }}>{String(hour).padStart(2, '0')}:00</span>)}
      </div>
      {days.map(day => <div key={day.date} className={styles.dayColumn} style={{ height: hours.length * 56 }} data-blocked={day.exceptional && !day.windows.length}>
        {hours.map(hour => <button key={hour} type="button" className={styles.hourCell} disabled={disabled}
          style={{ top: (hour - firstHour) * 56 }}
          aria-label={`Adicionar disponibilidade em ${dateFormat.format(new Date(`${day.date}T12:00:00Z`))} às ${String(hour).padStart(2, '0')}:00`}
          onClick={() => onEdit({ date: day.date, scope: 'date', index: null, start: `${String(hour).padStart(2, '0')}:00`, end: `${String(Math.min(hour + 2, 23)).padStart(2, '0')}:${hour === 23 ? '59' : '00'}` })}>
          <span aria-hidden="true">+</span>
        </button>)}
        {day.windows.map((window, index) => <button key={`${index}:${window.start}`} type="button" className={styles.event} data-exceptional={day.exceptional} disabled={disabled}
          style={{ top: (minutes(window.start) - firstHour * 60) / 60 * 56, height: Math.max(24, (minutes(window.end) - minutes(window.start)) / 60 * 56 - 2) }}
          aria-label={`Editar ${day.exceptional ? 'dia especial' : 'rotina semanal'} de ${dateFormat.format(new Date(`${day.date}T12:00:00Z`))}, ${window.start} a ${window.end}`}
          onClick={() => onEdit({ date: day.date, scope: day.exceptional ? 'date' : 'weekly', index, ...window })}>
          <strong>Faixa configurada</strong><span>{window.start} – {window.end}</span><small>{day.exceptional ? 'Só nesta data' : 'Repete toda semana'}</small>
        </button>)}
      </div>)}
    </div>
  </div>
}
