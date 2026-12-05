'use client'

import Link from 'next/link'
import { useRef } from 'react'
import { Menu } from 'lucide-react'

export function MobileNavigation() {
  const menu = useRef<HTMLDetailsElement>(null)
  function close() { if (menu.current) menu.current.open = false }
  return <details ref={menu} className="mobile-menu relative lg:hidden" onKeyDown={event => {
    if (event.key === 'Escape') {
      close()
      menu.current?.querySelector('summary')?.focus()
    }
  }}>
    <summary className="flex min-h-11 items-center gap-2 rounded-md border border-border px-3 text-sm font-medium">
      <Menu aria-hidden="true" className="size-4" /> Menu
    </summary>
    <nav aria-label="Navegação no celular" className="absolute right-0 top-full z-30 mt-3 w-64 rounded-xl border border-border bg-white p-2 shadow-lg">
      <Link onClick={close} className="flex min-h-11 items-center rounded-md px-3 text-sm hover:bg-secondary" href="/psicologas">Encontrar psicóloga</Link>
      <Link onClick={close} className="flex min-h-11 items-center rounded-md px-3 text-sm hover:bg-secondary" href="/#como">Como funciona</Link>
      <Link onClick={close} className="flex min-h-11 items-center rounded-md px-3 text-sm hover:bg-secondary" href="/#duvidas">Dúvidas</Link>
      <Link onClick={close} className="flex min-h-11 items-center rounded-md px-3 text-sm hover:bg-secondary" href="/conta">Área do paciente</Link>
      <Link onClick={close} className="flex min-h-11 items-center rounded-md px-3 text-sm font-semibold text-primary hover:bg-secondary" href="/profissional">Sou psicóloga</Link>
    </nav>
  </details>
}
