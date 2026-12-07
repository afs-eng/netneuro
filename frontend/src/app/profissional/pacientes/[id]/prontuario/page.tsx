import { notFound } from 'next/navigation'
import { ProfessionalPage } from '@/components/professional-page'

export default async function ClinicalRecordPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  if (!/^[1-9]\d{0,9}$/.test(id)) notFound()
  return <ProfessionalPage section="records" title="Prontuário — desenvolvimento" relationshipId={Number(id)} />
}
