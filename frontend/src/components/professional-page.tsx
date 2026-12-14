import { AccountAccess } from '@/components/account-access'
import { ProfessionalPortal } from '@/components/professional-portal'
import type { ProfessionalSection } from '@/components/professional-workspace'

export function ProfessionalPage({ section = 'overview', title = 'Área da psicóloga', relationshipId }: {
  section?: ProfessionalSection
  title?: string
  relationshipId?: number
}) {
  return <ProfessionalPortal nativeNavigation={section === 'records'}><main id="main-content" tabIndex={-1} className="mx-auto max-w-7xl px-4 py-6 sm:px-8 sm:py-8">
    <p className="text-sm font-medium text-muted-foreground">Ambiente de trabalho da psicóloga</p>
    <h1 className="mt-2 text-2xl font-semibold tracking-tight">{title}</h1>
    <p className="mt-4 text-xs text-muted-foreground">Homologação em preparação. Use dados fictícios e contas de teste autorizadas. PayPal Sandbox sem dinheiro real. Contato pelo WhatsApp da profissional, sem sala de vídeo integrada.</p>
    <AccountAccess audience="professional" professionalSection={section} relationshipId={relationshipId} />
  </main></ProfessionalPortal>
}
