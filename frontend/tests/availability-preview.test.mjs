import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'

const component = name => readFileSync(new URL(`../src/components/${name}.tsx`, import.meta.url), 'utf8')

test('grade não anuncia toda faixa configurada como horário disponível ao paciente', () => {
  assert.doesNotMatch(component('professional-calendar-board'), /<strong>Disponível<\/strong>/)
  assert.match(component('professional-calendar-board'), /Faixa configurada/)
})

test('prévia usa a API pública real, sem calcular slots no navegador', () => {
  const source = component('professional-availability-preview')
  assert.match(source, /\/api\/v1\/professionals\/\$\{professionalId\}\/availability\//)
  assert.match(source, /isPublicAvailability/)
  assert.match(source, /cache: 'no-store'/)
  assert.match(source, /controller\.abort\(\)/)
  assert.match(source, /Nenhum horário disponível para pacientes/)
})

test('prévia é invalidada ao salvar faixas e preferências de duração', () => {
  assert.match(component('professional-availability-editor'), /ProfessionalAvailabilityPreview/)
  assert.match(component('professional-availability-editor'), /scheduleRevision=\{schedule\.revision\}/)
  assert.match(component('professional-scheduling-preferences'), /onSaved\?\.\(\)/)
  assert.match(component('professional-workspace'), /onSaved=\{/)
})
