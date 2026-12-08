import type { NextConfig } from 'next'
import { resolveDjangoOrigin } from './src/lib/django-origin'

const nextConfig: NextConfig = {
  poweredByHeader: false,
  // Preserve as barras finais exigidas pelas rotas Django, inclusive em POSTs.
  skipTrailingSlashRedirect: true,
  async rewrites() {
    const apiUrl = resolveDjangoOrigin(process.env.DJANGO_API_URL, process.env.VERCEL === '1')
    return [{ source: '/api/:path*/', destination: `${apiUrl}/api/:path*/` }]
  },
}

export default nextConfig
