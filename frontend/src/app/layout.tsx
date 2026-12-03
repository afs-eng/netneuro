import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'NetNeuro · Psicologia online',
  description: 'Conheça as psicólogas da NetNeuro, suas especialidades e abordagens. Psicologia online em desenvolvimento.',
  robots: { index: false, follow: false },
}

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="pt-BR"><body>{children}</body></html>
}
