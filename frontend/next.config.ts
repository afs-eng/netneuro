import type { NextConfig } from 'next'

const nextConfig: NextConfig = {
  poweredByHeader: false,
  // Preserve as barras finais exigidas pelas rotas Django, inclusive em POSTs.
  skipTrailingSlashRedirect: true,
  async rewrites() {
    const apiUrl = process.env.DJANGO_API_URL || 'http://127.0.0.1:8000'
    return [{ source: '/api/:path*/', destination: `${apiUrl}/api/:path*/` }]
  },
}

export default nextConfig
