const formatter = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'America/Sao_Paulo', year: 'numeric', month: '2-digit', day: '2-digit',
  hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23',
})

export function completionDate(value: string): string {
  return new Intl.DateTimeFormat('pt-BR', {
    timeZone: 'America/Sao_Paulo', dateStyle: 'short', timeStyle: 'medium',
  }).format(new Date(value))
}

export function brasiliaDateTimeInput(value: string): string {
  const parts = formatter.formatToParts(new Date(value))
  const part = (type: string) => parts.find(item => item.type === type)?.value ?? ''
  return `${part('year')}-${part('month')}-${part('day')}T${part('hour')}:${part('minute')}:${part('second')}`
}

export function completionTimeToIso(value: string): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?$/.exec(value)
  if (!match) throw new Error('Informe a data e o horário de término em Brasília.')
  const [, year, month, day, hour, minute, second = '00'] = match
  const wall = Date.UTC(+year, +month - 1, +day, +hour, +minute, +second)
  const normalized = `${year}-${month}-${day}T${hour}:${minute}:${second}`
  if (!Number.isFinite(wall) || new Date(wall).toISOString().slice(0, 19) !== normalized) {
    throw new Error('Informe uma data e um horário válidos.')
  }
  // Resolve a data civil pelo fuso nomeado, não pelo fuso do dispositivo ou offset fixo.
  let instant = wall
  for (let attempt = 0; attempt < 3; attempt++) {
    const formatted = brasiliaDateTimeInput(new Date(instant).toISOString())
    const offset = Date.parse(`${formatted}Z`) - instant
    instant = wall - offset
  }
  const result = new Date(instant).toISOString()
  if (brasiliaDateTimeInput(result) !== normalized) {
    throw new Error('O horário informado não existe no fuso de Brasília.')
  }
  return result
}
