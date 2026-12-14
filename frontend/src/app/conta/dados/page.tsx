import { AccountAccess } from '@/components/account-access'
import { SiteHeader } from '@/components/site-header'
import { SiteFooter } from '@/components/site-footer'

export default function PersonalDataPage() {
  return <><SiteHeader />
    <main id="main-content" tabIndex={-1} className="mx-auto min-h-[70vh] max-w-3xl px-5 py-8 sm:px-8 sm:py-12">
      <h1 className="text-3xl font-semibold tracking-tight">Meus dados</h1>
      <p className="mt-3 text-sm text-muted-foreground">Ambiente de testes. Use apenas dados fictícios.</p>
      <AccountAccess patientSection="data" />
    </main>
    <SiteFooter /></>
}
