import { useEffect } from 'react'
import { inventoryApi } from '@/api/client'
import { useInventoryStore } from '@/store/inventory'
import { Boxes, Database, Network, Activity, ArrowRight } from 'lucide-react'
import { getResourceIcon, getResourceColor, formatResourceType } from '../utils/resourceIcons'
import { ProviderLogo } from './ProviderLogo'
import { StateBadge } from './Badge'

interface Props {
  accountId: string
  onViewAllResources?: () => void
  onFilterByResourceType?: (resourceType: string) => void
}

export function InventorySummary({ accountId, onViewAllResources, onFilterByResourceType }: Props) {
  const { summary, loading, error, setSummary, setLoading, setError } = useInventoryStore()

  useEffect(() => {
    const fetchSummary = async () => {
      setLoading(true)
      try {
        const response = await inventoryApi.getSummary(accountId)
        setSummary(response.data)
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to fetch inventory summary')
      } finally {
        setLoading(false)
      }
    }

    fetchSummary()
  }, [accountId, setSummary, setLoading, setError])

  if (loading) {
    return (
      <div className="bg-white rounded-lg shadow p-8 text-center">
        <div className="animate-spin text-4xl mb-4">⚙️</div>
        <p className="text-gray-600">Loading inventory summary...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-6 text-center">
        <p className="text-red-800 font-medium">Error loading inventory</p>
        <p className="text-red-600 text-sm mt-1">{error}</p>
      </div>
    )
  }

  if (!summary) {
    return (
      <div className="bg-gray-50 border border-gray-200 rounded-lg p-6 text-center">
        <p className="text-gray-600">No inventory data available</p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {/* Total Resources Card - Clickable */}
        <button
          onClick={onViewAllResources}
          className="bg-white rounded-lg shadow-md p-6 border-2 border-transparent hover:border-blue-500 hover:shadow-lg transition-all text-left group"
        >
          <div className="flex items-center justify-between mb-3">
            <div className="text-gray-600 text-sm font-medium">Total Resources</div>
            <div className="bg-gradient-to-br from-blue-500 to-blue-600 p-2.5 rounded-lg">
              <Database className="text-white" size={20} />
            </div>
          </div>
          <div className="text-4xl font-bold text-gray-900 mb-2">{summary.total_resources || 0}</div>
          <div className="flex items-center gap-1 text-sm text-blue-600 font-medium opacity-0 group-hover:opacity-100 transition-opacity">
            View all resources <ArrowRight size={14} />
          </div>
        </button>

        {/* Cloud Providers Card */}
        {(summary.by_provider || summary.by_cloud) && (
          <div className="bg-white rounded-lg shadow-md p-6 border-2 border-transparent">
            <div className="flex items-center justify-between mb-3">
              <div className="text-gray-600 text-sm font-medium">Cloud Providers</div>
              <div className="bg-gradient-to-br from-green-500 to-green-600 p-2.5 rounded-lg">
                <Network className="text-white" size={20} />
              </div>
            </div>
            <div className="space-y-2.5 mt-4">
              {Object.entries(summary.by_provider || summary.by_cloud || {}).map(([provider, count]) => (
                <div key={provider} className="flex items-center justify-between py-1">
                  <ProviderLogo provider={provider as any} size="sm" showName />
                  <span className="font-bold text-lg text-gray-900">{count}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Resource Types Card - Collapsible view */}
        {(summary.by_resource_type || summary.by_type) && (
          <div className="bg-white rounded-lg shadow-md p-6 border-2 border-transparent">
            <div className="flex items-center justify-between mb-3">
              <div className="text-gray-600 text-sm font-medium">Resource Types</div>
              <div className="bg-gradient-to-br from-purple-500 to-purple-600 p-2.5 rounded-lg">
                <Boxes className="text-white" size={20} />
              </div>
            </div>
            <div className="space-y-1.5 mt-4 max-h-40 overflow-y-auto custom-scrollbar">
              {Object.entries(summary.by_resource_type || summary.by_type || {}).map(([type, count]) => {
                const Icon = getResourceIcon(type)
                const colorClass = getResourceColor(type)
                return (
                  <button
                    key={type}
                    onClick={() => onFilterByResourceType?.(type)}
                    className="w-full flex items-center justify-between gap-2 px-3 py-2.5 rounded-lg bg-gradient-to-r from-purple-50 to-white border border-purple-100 hover:from-purple-100 hover:to-purple-50 hover:border-purple-300 transition-all group"
                  >
                    <div className="flex items-center gap-2.5 min-w-0 flex-1">
                      <div className="flex-shrink-0">
                        <Icon size={18} className={colorClass} />
                      </div>
                      <span className="text-sm text-gray-800 truncate group-hover:text-purple-900 font-medium">
                        {formatResourceType(type)}
                      </span>
                    </div>
                    <span className="font-bold text-base text-purple-600 group-hover:text-purple-700">{count}</span>
                  </button>
                )
              })}
            </div>
          </div>
        )}

        {/* Resource States Card */}
        {summary.by_state && (
          <div className="bg-white rounded-lg shadow-md p-6 border-2 border-transparent">
            <div className="flex items-center justify-between mb-3">
              <div className="text-gray-600 text-sm font-medium">Resource States</div>
              <div className="bg-gradient-to-br from-orange-500 to-orange-600 p-2.5 rounded-lg">
                <Activity className="text-white" size={20} />
              </div>
            </div>
            <div className="space-y-2.5 mt-4">
              {Object.entries(summary.by_state).map(([state, count]) => (
                <div key={state} className="flex items-center justify-between gap-2 py-1">
                  <StateBadge state={state} size="sm" />
                  <span className="font-bold text-lg text-gray-900">{count}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
