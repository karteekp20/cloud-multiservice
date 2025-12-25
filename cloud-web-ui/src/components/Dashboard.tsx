import { useEffect, useState } from 'react'
import { useAccountsStore } from '@/store/accounts'
import {
  Users,
  CheckCircle,
  Clock,
  AlertTriangle,
  Server,
} from 'lucide-react'
import { StatsCard } from './StatsCard'
import { QuickActions } from './QuickActions'
import { RecentActivity, type ActivityItem } from './RecentActivity'
import { ResourceHealthOverview, type ResourceHealth } from './ResourceHealthOverview'
import { ProviderBadge } from './ProviderLogo'

interface DashboardProps {
  onNavigate?: (page: 'dashboard' | 'accounts' | 'inventory') => void;
  onOpenOnboarding?: () => void;
}

export function Dashboard({ onNavigate, onOpenOnboarding }: DashboardProps = {}) {
  const { accounts, fetchAccounts } = useAccountsStore()
  const [loading, setLoading] = useState(true)
  const [activities, setActivities] = useState<ActivityItem[]>([])
  const [resourceHealth, setResourceHealth] = useState<ResourceHealth>({
    total: 0,
    healthy: 0,
    warning: 0,
    critical: 0,
    unknown: 0,
  })

  useEffect(() => {
    const loadData = async () => {
      setLoading(true)
      await fetchAccounts(0, 100)
      setLoading(false)
    }
    loadData()
  }, [fetchAccounts])

  // Separate effect to update activities and health when accounts change
  useEffect(() => {
    if (accounts.length > 0) {
      // Generate mock activities from accounts for demonstration
      const mockActivities: ActivityItem[] = accounts.slice(0, 10).map((account) => ({
        id: `activity-${account.id}`,
        type: account.onboarding_status === 'verified' ? 'account_verified' : 'account_added',
        title: account.onboarding_status === 'verified' ? 'Account Verified' : 'New Account Added',
        description: `${account.account_name} (${account.provider.toUpperCase()})`,
        timestamp: account.created_at,
        provider: account.provider as 'aws' | 'azure' | 'gcp',
      }))
      setActivities(mockActivities)

      // Mock resource health (in production, this would come from API)
      const totalResources = accounts.reduce((sum, acc) => sum + (acc.resources_count || 0), 0)
      setResourceHealth({
        total: totalResources || 156, // Mock data
        healthy: Math.floor((totalResources || 156) * 0.85),
        warning: Math.floor((totalResources || 156) * 0.10),
        critical: Math.floor((totalResources || 156) * 0.03),
        unknown: Math.floor((totalResources || 156) * 0.02),
      })
    }
  }, [accounts])

  if (loading) {
    return (
      <div className="p-6 flex items-center justify-center h-screen">
        <div className="text-center">
          <div className="animate-spin text-4xl mb-4">🔄</div>
          <p className="text-gray-600">Loading dashboard...</p>
        </div>
      </div>
    )
  }

  const totalAccounts = accounts.length
  const activeAccounts = accounts.filter((a) => a.is_active).length
  const verifiedAccounts = accounts.filter((a) => a.onboarding_status === 'verified').length
  const pendingAccounts = accounts.filter((a) => a.onboarding_status === 'pending_verification').length

  return (
    <div className="p-6 bg-gray-50 min-h-screen">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-gray-600 mt-1">Welcome to Multi-Cloud Account Management</p>
      </div>

      {/* Stats Grid - 4 columns */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-6">
        <StatsCard
          title="Total Accounts"
          value={totalAccounts}
          icon={Users}
          color="blue"
          loading={loading}
        />
        <StatsCard
          title="Active Accounts"
          value={activeAccounts}
          icon={CheckCircle}
          color="green"
          loading={loading}
        />
        <StatsCard
          title="Verified"
          value={verifiedAccounts}
          icon={CheckCircle}
          color="purple"
          loading={loading}
        />
        <StatsCard
          title="Pending"
          value={pendingAccounts}
          icon={Clock}
          color="orange"
          loading={loading}
        />
      </div>

      {/* Main Content Grid - 2 columns */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
        {/* Left Column - 2/3 width */}
        <div className="lg:col-span-2 space-y-6">
          {/* Quick Actions */}
          <QuickActions onNavigate={onNavigate} onOpenOnboarding={onOpenOnboarding} />

          {/* Provider Distribution */}
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Accounts by Provider</h2>
            <div className="grid grid-cols-3 gap-4">
              {[
                {
                  provider: 'aws' as const,
                  count: accounts.filter((a) => a.provider === 'aws').length,
                },
                {
                  provider: 'azure' as const,
                  count: accounts.filter((a) => a.provider === 'azure').length,
                },
                {
                  provider: 'gcp' as const,
                  count: accounts.filter((a) => a.provider === 'gcp').length,
                },
              ].map((item) => (
                <div
                  key={item.provider}
                  className="bg-gradient-to-br from-gray-50 to-gray-100 rounded-lg p-4 border border-gray-200"
                >
                  <ProviderBadge provider={item.provider} size="md" />
                  <p className="text-2xl font-bold text-gray-900 mt-3">{item.count}</p>
                  <p className="text-xs text-gray-500 mt-1">
                    {totalAccounts > 0
                      ? Math.round((item.count / totalAccounts) * 100)
                      : 0}
                    % of total
                  </p>
                </div>
              ))}
            </div>
          </div>

          {/* Recent Accounts */}
          <div className="bg-white rounded-lg shadow">
            <div className="p-6 border-b border-gray-200">
              <h2 className="text-lg font-semibold text-gray-900">Recent Accounts</h2>
            </div>
            <div className="divide-y">
              {accounts.slice(0, 5).map((account) => (
                <div key={account.id} className="p-6 hover:bg-gray-50 transition-colors">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4 min-w-0 flex-1">
                      <div className="flex-shrink-0">
                        <ProviderBadge provider={account.provider as any} size="sm" />
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="font-medium text-gray-900 truncate">
                          {account.account_name}
                        </p>
                        <p className="text-sm text-gray-500 truncate">
                          {account.external_account_id}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3 ml-4">
                      <span
                        className={`px-3 py-1 text-xs font-medium rounded-full whitespace-nowrap ${
                          account.onboarding_status === 'verified'
                            ? 'bg-green-100 text-green-800'
                            : account.onboarding_status === 'pending_verification'
                            ? 'bg-yellow-100 text-yellow-800'
                            : 'bg-gray-100 text-gray-800'
                        }`}
                      >
                        {account.onboarding_status.replace(/_/g, ' ')}
                      </span>
                      <span className="text-sm text-gray-500 whitespace-nowrap hidden sm:block">
                        {new Date(account.created_at).toLocaleDateString()}
                      </span>
                    </div>
                  </div>
                </div>
              ))}
              {accounts.length === 0 && (
                <div className="p-8 text-center">
                  <Server className="text-gray-400 mx-auto mb-2" size={32} />
                  <p className="text-gray-500 text-sm">No accounts yet</p>
                  <p className="text-gray-400 text-xs mt-1">
                    Add your first cloud account to get started
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Right Column - 1/3 width */}
        <div className="space-y-6">
          {/* Resource Health */}
          <ResourceHealthOverview health={resourceHealth} loading={loading} />

          {/* Recent Activity */}
          <RecentActivity activities={activities} maxItems={5} loading={loading} />
        </div>
      </div>
    </div>
  )
}
