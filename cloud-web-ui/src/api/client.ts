import axios from 'axios'
import type { CloudAccount, DiscoveredResource, OnboardingResponse, VerificationResponse } from '@/types'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8001'

const client = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Cloud Account APIs
export const accountApi = {
  list: (skip = 0, limit = 10) =>
    client.get<{ accounts: CloudAccount[]; total: number }>('/api/v1/accounts/', {
      params: { skip, limit },
    }),

  get: (accountId: string) =>
    client.get<CloudAccount>(`/api/v1/accounts/${accountId}/`),

  create: (data: Partial<CloudAccount>) =>
    client.post<CloudAccount>('/api/v1/accounts/', data),

  update: (accountId: string, data: Partial<CloudAccount>) =>
    client.put<CloudAccount>(`/api/v1/accounts/${accountId}/`, data),

  delete: (accountId: string) =>
    client.delete(`/api/v1/accounts/${accountId}/`),

  verify: (accountId: string, data: any) =>
    client.post<VerificationResponse>(`/api/v1/accounts/${accountId}/verify/`, data),

  search: (query: string) =>
    client.get<{ accounts: CloudAccount[] }>('/api/v1/accounts/search/', {
      params: { q: query },
    }),
}

// Onboarding APIs
export const onboardingApi = {
  initiate: (provider: string, data: any) =>
    client.post<OnboardingResponse>(`/api/v1/onboarding/${provider}/initiate/`, data),

  getStatus: (accountId: string) =>
    client.get<OnboardingResponse>(`/api/v1/onboarding/status/${accountId}/`),

  checkStackStatus: (provider: string, onboardingToken: string) =>
    client.get(`/api/v1/onboarding/${provider}/stack-status/${onboardingToken}/`),

  verify: (provider: string, onboardingToken: string, data: any) =>
    client.post(`/api/v1/onboarding/${provider}/verify/${onboardingToken}/`, data),
}

// Resource APIs
export const resourceApi = {
  list: (accountId: string, skip = 0, limit = 100) =>
    client.get<{ resources: DiscoveredResource[]; total: number }>(`/api/v1/accounts/${accountId}/resources/`, {
      params: { skip, limit },
    }),

  get: (resourceId: string) =>
    client.get<DiscoveredResource>(`/api/v1/resources/${resourceId}/`),

  getStatistics: (accountId: string) =>
    client.get<Record<string, any>>(`/api/v1/accounts/${accountId}/statistics/`),
}

// Inventory APIs
export const inventoryApi = {
  getResources: (accountId: string, params?: any) =>
    client.get<any>(`/api/v1/inventory/accounts/${accountId}/resources/`, { params }),

  getSummary: (accountId: string) =>
    client.get<any>(`/api/v1/inventory/accounts/${accountId}/summary/`),

  getCompute: (accountId: string, params?: any) =>
    client.get<any>(`/api/v1/inventory/accounts/${accountId}/compute/`, { params }),

  getStorage: (accountId: string, params?: any) =>
    client.get<any>(`/api/v1/inventory/accounts/${accountId}/storage/`, { params }),

  getDatabases: (accountId: string, params?: any) =>
    client.get<any>(`/api/v1/inventory/accounts/${accountId}/databases/`, { params }),

  getNetwork: (accountId: string, params?: any) =>
    client.get<any>(`/api/v1/inventory/accounts/${accountId}/network/`, { params }),

  getResourceDetails: (accountId: string, resourceId: string) =>
    client.get<any>(`/api/v1/inventory/accounts/${accountId}/resources/${resourceId}/`),

  getEC2: (accountId: string, params?: any) =>
    client.get<any>(`/api/v1/inventory/accounts/${accountId}/ec2/`, { params }),

  getS3: (accountId: string, params?: any) =>
    client.get<any>(`/api/v1/inventory/accounts/${accountId}/s3/`, { params }),

  triggerSync: (accountId: string) =>
    client.post<any>(`/api/v1/inventory/accounts/${accountId}/sync/`, {}),
}

// Compliance APIs
export const complianceApi = {
  // Run compliance checks
  runOnDemandCheck: (data: {
    account_id: string
    frameworks?: string[]
    resource_types?: string[]
    force_refresh?: boolean
  }) =>
    client.post<any>('/api/v1/compliance/check/on-demand', data),

  runQuickScan: (data: { account_id: string; scan_type?: string }) =>
    client.post<any>('/api/v1/compliance/check/quick-scan', data),

  runHIPAACheck: (accountId: string, force_refresh = false) =>
    client.post<any>(`/api/v1/compliance/check/hipaa/${accountId}`, null, {
      params: { force_refresh },
    }),

  runSOC2Check: (accountId: string, force_refresh = false) =>
    client.post<any>(`/api/v1/compliance/check/soc2/${accountId}`, null, {
      params: { force_refresh },
    }),

  runGDPRCheck: (accountId: string, force_refresh = false) =>
    client.post<any>(`/api/v1/compliance/check/gdpr/${accountId}`, null, {
      params: { force_refresh },
    }),

  // Get stored results from database
  getAssessments: (accountId: string, params?: { framework?: string; limit?: number }) =>
    client.get<any>(`/api/v1/compliance/assessments/${accountId}`, { params }),

  getVulnerabilities: (accountId: string, params?: { severity?: string; status?: string }) =>
    client.get<any>(`/api/v1/compliance/vulnerabilities/${accountId}`, { params }),

  getDashboard: (accountId: string) =>
    client.get<any>(`/api/v1/compliance/dashboard/${accountId}`),

  // Get cached status
  getStatus: (accountId: string, framework?: string) =>
    client.get<any>(`/api/v1/compliance/check/status/${accountId}`, {
      params: { framework },
    }),

  // Settings
  getSettings: (accountId: string) =>
    client.get<any>(`/api/v1/compliance/settings/${accountId}`),

  updateSettings: (accountId: string, settings: any) =>
    client.put<any>(`/api/v1/compliance/settings/${accountId}`, settings),
}

// Health check
export const healthApi = {
  check: () => client.get('/health/'),
}

export default client
