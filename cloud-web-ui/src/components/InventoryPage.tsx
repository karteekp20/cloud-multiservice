import { useState, useEffect } from 'react'
import { accountApi, inventoryApi } from '@/api/client'
import { InventorySummary } from './InventorySummary'
import { ResourcesTable } from './ResourcesTable'
import { InventoryFilters } from './InventoryFilters'
import { useInventoryStore } from '@/store/inventory'
import type { CloudAccount } from '@/types'
import { RefreshCw } from 'lucide-react'

export function InventoryPage() {
  const [accounts, setAccounts] = useState<CloudAccount[]>([])
  const [selectedAccountId, setSelectedAccountId] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [syncing, setSyncing] = useState(false)
  const [activeView, setActiveView] = useState<'summary' | 'resources'>('summary')
  const [resourceFilter, setResourceFilter] = useState<string | undefined>(undefined)
  const [refreshKey, setRefreshKey] = useState(0)
  const { clearInventory } = useInventoryStore()

  useEffect(() => {
    const fetchAccounts = async () => {
      setLoading(true)
      try {
        const response = await accountApi.list(0, 100)
        setAccounts(response.data.accounts || [])
        if (response.data.accounts && response.data.accounts.length > 0) {
          setSelectedAccountId(response.data.accounts[0].id)
        }
      } catch (err) {
        console.error('Failed to fetch accounts:', err)
      } finally {
        setLoading(false)
      }
    }

    fetchAccounts()
  }, [])

  const handleAccountChange = (accountId: string) => {
    setSelectedAccountId(accountId)
    clearInventory()
    setActiveView('summary')
    setResourceFilter(undefined)
  }

  const handleSync = async () => {
    if (!selectedAccountId) return
    setSyncing(true)
    try {
      await inventoryApi.triggerSync(selectedAccountId)
      alert('Inventory sync completed successfully! Refreshing data...')

      // Clear cached inventory data
      clearInventory()

      // Force re-render by incrementing refresh key
      setRefreshKey((prev) => prev + 1)
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to trigger sync')
    } finally {
      setSyncing(false)
    }
  }

  const handleViewAllResources = () => {
    setActiveView('resources')
    setResourceFilter(undefined)
  }

  const handleFilterByResourceType = (resourceType: string) => {
    setActiveView('resources')
    setResourceFilter(resourceType)
  }

  const selectedAccount = accounts.find((a) => a.id === selectedAccountId)

  return (
    <div className="p-6 bg-gray-50 min-h-screen space-y-6">
      {/* Header */}
      <div className="bg-white rounded-lg shadow p-6">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Cloud Inventory</h1>
            <p className="text-gray-600 mt-1">Explore and manage your cloud resources</p>
          </div>
          {selectedAccountId && (
            <button
              onClick={handleSync}
              disabled={syncing}
              className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-blue-600 to-blue-700 text-white rounded-lg hover:from-blue-700 hover:to-blue-800 disabled:from-gray-400 disabled:to-gray-400 transition-all shadow-sm hover:shadow"
            >
              <RefreshCw size={18} className={syncing ? 'animate-spin' : ''} />
              {syncing ? 'Syncing...' : 'Sync Inventory'}
            </button>
          )}
        </div>

        <div className="flex gap-4">
          <div className="flex-1">
            <label className="block text-sm font-medium text-gray-700 mb-2">Select Account</label>
            <select
              value={selectedAccountId || ''}
              onChange={(e) => handleAccountChange(e.target.value)}
              className="w-full px-4 py-2.5 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              <option value="">Choose an account...</option>
              {accounts.map((account) => (
                <option key={account.id} value={account.id}>
                  {account.account_name} ({account.provider.toUpperCase()})
                </option>
              ))}
            </select>
          </div>
        </div>

        {selectedAccount && (
          <div className="mt-4 flex items-center gap-4 text-sm text-gray-600">
            <span className="flex items-center gap-1.5">
              <span className="font-medium">Provider:</span>
              <span className="px-2 py-1 bg-gray-100 rounded">{selectedAccount.provider.toUpperCase()}</span>
            </span>
            <span className="flex items-center gap-1.5">
              <span className="font-medium">Status:</span>
              <span
                className={`px-2 py-1 rounded ${
                  selectedAccount.onboarding_status === 'verified'
                    ? 'bg-green-100 text-green-800'
                    : 'bg-yellow-100 text-yellow-800'
                }`}
              >
                {selectedAccount.onboarding_status.replace(/_/g, ' ')}
              </span>
            </span>
          </div>
        )}
      </div>

      {/* Content based on active view */}
      {selectedAccountId && (
        <>
          {activeView === 'summary' && (
            <InventorySummary
              key={`summary-${refreshKey}`}
              accountId={selectedAccountId}
              onViewAllResources={handleViewAllResources}
              onFilterByResourceType={handleFilterByResourceType}
            />
          )}

          {activeView === 'resources' && (
            <div className="bg-white rounded-lg shadow">
              <div className="p-6 border-b border-gray-200">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-xl font-semibold text-gray-900">
                    {resourceFilter
                      ? `${resourceFilter.split('_').map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(' ')} Resources`
                      : 'All Resources'}
                  </h2>
                  <button
                    onClick={() => setActiveView('summary')}
                    className="flex items-center gap-1.5 px-4 py-2 text-sm bg-gradient-to-r from-gray-100 to-gray-50 text-gray-700 border border-gray-300 rounded-lg hover:from-gray-200 hover:to-gray-100 hover:border-gray-400 font-medium transition-all"
                  >
                    ← Back to Summary
                  </button>
                </div>
                <InventoryFilters accountId={selectedAccountId} />
              </div>
              <div className="p-6">
                <ResourcesTable key={`resources-${refreshKey}`} accountId={selectedAccountId} resourceType={resourceFilter} />
              </div>
            </div>
          )}
        </>
      )}

      {!selectedAccountId && !loading && accounts.length === 0 && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-6 text-center">
          <p className="text-yellow-800 font-medium">No cloud accounts available</p>
          <p className="text-yellow-700 text-sm mt-1">Please onboard an account first to view inventory.</p>
        </div>
      )}
    </div>
  )
}
