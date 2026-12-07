import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  weekDates, effectiveDay, updateCalendarWindow, removeCalendarWindow,
  blockCalendarDay, restoreCalendarDay,
} from '../src/lib/professional-calendar.ts'

const routine = () => ({
  revision: 7,
  weekly: [{ weekday: 0, start: '08:00', end: '12:00' }, { weekday: 0, start: '14:00', end: '18:00' },
    { weekday: 2, start: '09:00', end: '17:00' }],
  exceptions: [{ date: '2026-12-08', windows: [] }],
})

test('semana começa na segunda e atravessa ano e mês sem depender do fuso local', () => {
  assert.deepEqual(weekDates('2027-01-03'), ['2026-12-28', '2026-12-29', '2026-12-30',
    '2026-12-31', '2027-01-01', '2027-01-02', '2027-01-03'])
  assert.ok(weekDates('2028-03-01').includes('2028-02-29'))
})

test('exceção substitui todas as faixas da rotina; exceção vazia bloqueia o dia', () => {
  const schedule = routine()
  schedule.exceptions.push({ date: '2026-12-07', windows: [{ start: '10:00', end: '11:30' }] })
  assert.deepEqual(effectiveDay(schedule, '2026-12-07'), { exceptional: true, windows: [{ start: '10:00', end: '11:30' }] })
  assert.deepEqual(effectiveDay(schedule, '2026-12-08'), { exceptional: true, windows: [] })
})

test('adicionar faixa em uma data preserva as demais faixas daquele dia e a rotina original', () => {
  const original = routine()
  const result = updateCalendarWindow(original, '2026-12-07', 'date', null, { start: '19:00', end: '21:00' })
  assert.equal(result.revision, 7)
  assert.equal(effectiveDay(result, '2026-12-07').windows.length, 3)
  assert.deepEqual(result.weekly, original.weekly)
  assert.equal(original.exceptions.length, 1)
  assert.ok(result.exceptions.some(item => item.date === '2026-12-08'))
})

test('editar um bloco de data altera só aquele bloco, sem tocar na rotina ou em outras exceções', () => {
  const result = updateCalendarWindow(routine(), '2026-12-07', 'date', 1, { start: '15:00', end: '17:00' })
  assert.deepEqual(effectiveDay(result, '2026-12-07').windows, [{ start: '08:00', end: '12:00' }, { start: '15:00', end: '17:00' }])
  assert.equal(result.weekly[1].start, '14:00')
})

test('editar recorrência preserva outros dias e exceções', () => {
  const result = updateCalendarWindow(routine(), '2026-12-07', 'weekly', 0, { start: '07:00', end: '11:00' })
  assert.equal(effectiveDay(result, '2026-12-14').windows[0].start, '07:00')
  assert.deepEqual(effectiveDay(result, '2026-12-09').windows, [{ start: '09:00', end: '17:00' }])
  assert.equal(result.exceptions.length, 1)
})

test('remover última faixa de uma data mantém exceção vazia; não restaura rotina sem pedido', () => {
  let result = removeCalendarWindow(routine(), '2026-12-07', 'date', 1)
  result = removeCalendarWindow(result, '2026-12-07', 'date', 0)
  assert.deepEqual(effectiveDay(result, '2026-12-07'), { exceptional: true, windows: [] })
  assert.equal(result.weekly.length, 3)
})

test('bloquear e restaurar um dia não modifica a rotina nem outras exceções', () => {
  const original = routine()
  const blocked = blockCalendarDay(original, '2026-12-07')
  assert.deepEqual(effectiveDay(blocked, '2026-12-07'), { exceptional: true, windows: [] })
  const restored = restoreCalendarDay(blocked, '2026-12-07')
  assert.deepEqual(restored, original)
})

test('remoção de recorrência não altera outros dias nem o documento original', () => {
  const original = routine()
  const result = removeCalendarWindow(original, '2026-12-07', 'weekly', 0)
  assert.equal(result.weekly.length, 2)
  assert.equal(original.weekly.length, 3)
  assert.equal(result.weekly.find(item => item.weekday === 2).start, '09:00')
})
