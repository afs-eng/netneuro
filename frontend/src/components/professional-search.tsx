import { Search } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { publicTopics } from '@/lib/public-topics'

export function ProfessionalSearch({ search, specialty, action = '/psicologas#psicologas' }: { search: string; specialty: string; action?: string }) {
  return <form id="busca" key={`${search}:${specialty}`} action={action} method="get" role="search" aria-label="Buscar psicólogas" className="grid gap-3 bg-white sm:grid-cols-[1.4fr_1fr_auto] sm:items-end">
    <label htmlFor="search" className="min-w-0 text-sm font-medium">Nome ou abordagem
      <input id="search" name="search" type="search" maxLength={200} defaultValue={search} placeholder="Nome da profissional ou abordagem" className="mt-2 block min-h-12 w-full" />
    </label>
    <label htmlFor="specialty" className="min-w-0 text-sm font-medium">Especialidade
      <select id="specialty" name="specialty" defaultValue={specialty} className="mt-2 block min-h-12 w-full">
        <option value="">Todas as especialidades</option>
        {specialty && !publicTopics.includes(specialty) && <option value={specialty}>{specialty}</option>}
        {publicTopics.map(topic => <option key={topic}>{topic}</option>)}
      </select>
    </label>
    <Button type="submit" className="min-h-12"><Search aria-hidden="true" /> Buscar psicólogas</Button>
  </form>
}
