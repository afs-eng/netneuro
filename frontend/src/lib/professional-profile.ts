export type OwnProfile = {
  id: number
  display_name: string
  crp: string
  specialty: string
  approach: string
  bio: string
  review_status: 'pending' | 'approved' | 'suspended'
  crp_verified_at: string | null
  revision: number
}
