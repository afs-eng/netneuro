export type DraftKind = 'anamnesis' | 'evolution'
export type DraftSummary = {
  id: number; kind: DraftKind; status: 'draft' | 'finalized'; occurred_on: string
  author: number; revision: number; created_at: string; updated_at: string
  finalized_at: string | null; finalized_by: number | null
}
export type ClinicalDraft = DraftSummary & {
  demand: string; objectives: string; content: string
  patient_name_at_finalization: string; birth_date_at_finalization: string | null
  professional_name_at_finalization: string; crp_at_finalization: string
}
export type ClinicalAddendum = {
  id: number; record: number; author: number; reason: string; content: string
  revision: number; created_at: string
}
export type AddendaPage = { count: number; next: string | null; results: ClinicalAddendum[]; revision: number }
export type DraftPage = {
  count: number; next: string | null; results: DraftSummary[]
  relationship: { id: number; patient_name: string; birth_date: string; professional_name: string; status: 'active' | 'closed'; can_write: boolean }
}
export const draftLabels = { anamnesis: 'Anamnese', evolution: 'Evolução' }
export function clinicalDate(value: string) {
  return value.split('-').reverse().join('/')
}
export function savedDate(value: string) {
  return new Date(value).toLocaleString('pt-BR', { timeZone: 'America/Sao_Paulo' })
}
