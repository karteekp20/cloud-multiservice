export interface CloudAccount {
  id: string
  account_name: string
  account_identifier: string
  contact_email: string
  provider: 'aws' | 'azure' | 'gcp'
  external_account_id: string
  onboarding_status: 'initiated' | 'pending_verification' | 'verified' | 'active' | 'revoked' | 'failed'
  is_active: boolean
  created_at: string
  updated_at: string
  verified_at?: string
  revoked_at?: string
  organization_id?: string
  organization_name?: string
  provider_config?: Record<string, any>
  tags?: Record<string, string>
}

export interface DiscoveredResource {
  id: string
  cloud_account_id: string
  provider: 'aws' | 'azure' | 'gcp'
  resource_type: string
  provider_resource_id: string
  resource_name: string
  region?: string
  state?: string
  is_running?: boolean
  estimated_monthly_cost?: number
  discovered_at: string
  last_updated: string
  last_synced_at?: string
  tags?: Record<string, string>
  resource_metadata?: Record<string, any>
}

export interface OnboardingResponse {
  status: string
  account_id: string
  message: string
  cloudformation_template?: string
  cloudformation_url?: string
  instructions?: string
  onboarding_token?: string
  external_id?: string
  estimated_time_minutes?: number
}

export interface VerificationResponse {
  status: string
  account_id: string
  message: string
  resources_discovered?: Record<string, any>
}

export interface ApiError {
  error_code: string
  message: string
  details?: Record<string, any>
}
