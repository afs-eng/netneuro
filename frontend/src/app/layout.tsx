import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'NetNeuro · Psicologia online',
  description: 'Encontre uma psicóloga e agende seu atendimento online. Protótipo demonstrativo da plataforma NetNeuro.',
  robots: { index: false, follow: false },
}

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="pt-BR"><body>{children}</body></html>
}
