import Link from 'next/link'
import { Prototype } from '@/components/prototype'

export default function DemonstrationPage() {
  return <div className="prototype-scope">
    <div className="bg-secondary px-6 py-3 text-center text-sm">
      <Link href="/" className="inline-flex min-h-11 items-center font-semibold underline">Voltar ao site público</Link>
      <span> · Protótipo fictício, separado das contas reais.</span>
    </div>
    <Prototype />
  </div>
}
