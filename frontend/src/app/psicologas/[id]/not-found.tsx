import Link from 'next/link'

export default function ProfessionalNotFound() {
  return <main className="mx-auto max-w-3xl px-6 py-16">
    <h1 className="text-3xl font-semibold">Perfil não disponível</h1>
    <p className="mt-4 !text-foreground">Este perfil não foi publicado ou não está mais disponível no catálogo.</p>
    <Link href="/#psicologas" className="inline-flex min-h-11 items-center underline">Voltar às psicólogas</Link>
  </main>
}
