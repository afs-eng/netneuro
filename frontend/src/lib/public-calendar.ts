// Datas civis em Brasília; cálculos em UTC evitam deslocamentos pelo fuso do navegador.
export function brasiliaDate(now = new Date()): string {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'America/Sao_Paulo', year: 'numeric', month: '2-digit', day: '2-digit',
  }).formatToParts(now)
  const part = (type: string) => parts.find(item => item.type === type)?.value ?? ''
  return `${part('year')}-${part('month')}-${part('day')}`
}

export function addDays(date: string, count: number): string {
  const value = new Date(`${date}T12:00:00Z`)
  value.setUTCDate(value.getUTCDate() + count)
  return value.toISOString().slice(0, 10)
}

export function shiftMonth(month: string, count: number): string {
  const value = new Date(`${month}-01T12:00:00Z`)
  value.setUTCMonth(value.getUTCMonth() + count)
  return value.toISOString().slice(0, 7)
}

export function monthRange(month: string, today: string): { start: string; end: string } {
  return {
    start: [`${month}-01`, today].sort().at(-1)!,
    end: [addDays(`${shiftMonth(month, 1)}-01`, -1), addDays(today, 90)].sort()[0],
  }
}

export function monthCells(month: string): (string | null)[] {
  const first = new Date(`${month}-01T12:00:00Z`)
  const last = addDays(`${shiftMonth(month, 1)}-01`, -1)
  const count = Number(last.slice(-2))
  return Array.from({ length: Math.ceil((first.getUTCDay() + count) / 7) * 7 }, (_, index) => {
    const day = index - first.getUTCDay() + 1
    return day < 1 || day > count ? null : `${month}-${String(day).padStart(2, '0')}`
  })
}
