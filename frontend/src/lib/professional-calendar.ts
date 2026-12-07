export type TimeWindow = { start: string; end: string }
export type CalendarSchedule = {
  revision: number
  weekly: (TimeWindow & { weekday: number })[]
  exceptions: { date: string; windows: TimeWindow[] }[]
}
export type CalendarScope = 'weekly' | 'date'

export function weekdayOf(date: string): number {
  return (new Date(`${date}T12:00:00Z`).getUTCDay() + 6) % 7
}

export function weekDates(date: string): string[] {
  const start = new Date(`${date}T12:00:00Z`)
  start.setUTCDate(start.getUTCDate() - weekdayOf(date))
  return Array.from({ length: 7 }, (_, index) => {
    const day = new Date(start)
    day.setUTCDate(start.getUTCDate() + index)
    return day.toISOString().slice(0, 10)
  })
}

export function effectiveDay(schedule: CalendarSchedule, date: string) {
  const exception = schedule.exceptions.find(item => item.date === date)
  return {
    exceptional: !!exception,
    windows: exception?.windows ?? schedule.weekly.filter(item => item.weekday === weekdayOf(date))
      .map(({ start, end }) => ({ start, end })),
  }
}

function replaceDate(schedule: CalendarSchedule, date: string, windows: TimeWindow[]): CalendarSchedule {
  return { ...schedule, exceptions: [...schedule.exceptions.filter(item => item.date !== date), { date, windows }]
    .sort((a, b) => a.date.localeCompare(b.date)) }
}

function replaceWindows(schedule: CalendarSchedule, date: string, scope: CalendarScope, windows: TimeWindow[]): CalendarSchedule {
  if (scope === 'date') return replaceDate(schedule, date, windows)
  const weekday = weekdayOf(date)
  return { ...schedule, weekly: [...schedule.weekly.filter(item => item.weekday !== weekday),
    ...windows.map(window => ({ ...window, weekday }))].sort((a, b) => a.weekday - b.weekday || a.start.localeCompare(b.start)) }
}

function sourceWindows(schedule: CalendarSchedule, date: string, scope: CalendarScope): TimeWindow[] {
  return scope === 'date' ? effectiveDay(schedule, date).windows
    : schedule.weekly.filter(item => item.weekday === weekdayOf(date)).map(({ start, end }) => ({ start, end }))
}

// Só monta o documento para a API. Limites, sobreposição e autorização continuam no Django.
export function updateCalendarWindow(schedule: CalendarSchedule, date: string, scope: CalendarScope,
  index: number | null, window: TimeWindow): CalendarSchedule {
  const windows = sourceWindows(schedule, date, scope)
  return replaceWindows(schedule, date, scope, index === null ? [...windows, window]
    : windows.map((item, position) => position === index ? window : item))
}

export function removeCalendarWindow(schedule: CalendarSchedule, date: string, scope: CalendarScope,
  index: number): CalendarSchedule {
  return replaceWindows(schedule, date, scope, sourceWindows(schedule, date, scope).filter((_, position) => position !== index))
}

export function blockCalendarDay(schedule: CalendarSchedule, date: string): CalendarSchedule {
  return replaceDate(schedule, date, [])
}

export function restoreCalendarDay(schedule: CalendarSchedule, date: string): CalendarSchedule {
  return { ...schedule, exceptions: schedule.exceptions.filter(item => item.date !== date) }
}
