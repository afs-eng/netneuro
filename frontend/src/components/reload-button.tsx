'use client'

import { Button } from '@/components/ui/button'

export function ReloadButton() {
  return <Button type="button" variant="outline" className="min-h-11" onClick={() => window.location.reload()}>Tentar novamente</Button>
}
