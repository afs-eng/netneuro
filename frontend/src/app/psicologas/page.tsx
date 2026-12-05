import { SiteHeader } from '@/components/site-header'
import { SiteFooter } from '@/components/site-footer'
import { PublicDirectory } from '@/components/public-directory'

export default async function DirectoryPage({ searchParams }: {
  searchParams: Promise<Record<string, string | string[] | undefined>>
}) {
  return <><SiteHeader /><main id="main-content" tabIndex={-1}><PublicDirectory params={await searchParams} /></main><SiteFooter /></>
}
