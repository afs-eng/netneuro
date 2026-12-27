'use client'

import { useState } from 'react'
import { brasiliaDate } from '@/lib/public-calendar'

const field = 'mt-1 block min-h-11 w-full min-w-0 rounded-md border border-input bg-white px-3 py-2'

function formatCpf(value: string) {
  return value.replace(/\D/g, '').slice(0, 11).replace(/(\d{3})(\d)/, '$1.$2')
    .replace(/(\d{3})(\d)/, '$1.$2').replace(/(\d{3})(\d{1,2})$/, '$1-$2')
}

export function formatPhone(value: string) {
  const digits = value.replace(/^\+55/, '').replace(/\D/g, '').slice(0, 11)
  return digits.replace(/^(\d{2})(\d)/, '($1) $2').replace(/(\d{4,5})(\d{4})$/, '$1-$2')
}

export function PatientFields({ needsBirth = true }: { needsBirth?: boolean }) {
  const [birth, setBirth] = useState('')
  const today = brasiliaDate()
  const age = Number(today.slice(0, 4)) - Number(birth.slice(0, 4)) - Number(today.slice(5) < birth.slice(5))
  return <div className="space-y-3">
    <p className="text-sm text-muted-foreground">Teste com dados fictícios. Usamos o CPF para evitar duplicidades e o telefone para contato. Com o Pix Sandbox ativo, nome e CPF também são enviados ao Asaas para criar seu cadastro individual de pagamento.</p>
    <div className="grid gap-4 text-sm font-medium sm:grid-cols-2">
      <label>CPF<input name="cpf" className={field} inputMode="numeric" autoComplete="off" required
        placeholder="000.000.000-00" minLength={14} onChange={e => { e.target.value = formatCpf(e.target.value) }} /></label>
      <label>Telefone com DDD<input name="phone" type="tel" autoComplete="tel-national" required className={field}
        placeholder="(00) 00000-0000" onChange={e => { e.target.value = formatPhone(e.target.value) }} /></label>
      {needsBirth && <label>Data de nascimento<input name="birth_date" type="date" required autoComplete="bday"
        className={field} max={today} value={birth} onChange={e => setBirth(e.target.value)} /></label>}
      {needsBirth && birth && <p role="status" className="self-center">{age >= 18 ? `Idade: ${age} anos` : 'Este cadastro é para adultos. Para menores, use a conta do responsável.'}</p>}
    </div>
  </div>
}
