import { useEffect, useState } from 'react'
import { useAccountsStore } from '@/store/accounts'
import { Cloud, Trash2, Eye, RefreshCw, Plus } from 'lucide-react'
import { inventoryApi } from '@/api/client'
import type { CloudAccount } from '@/types'

const PROVIDER_COLORS = {
  aws: 'bg-orange-100 text-orange-800',
  azure: 'bg-blue-100 text-blue-800',
  gcp: 'bg-red-100 text-red-800',
}

const STATUS_COLORS = {
  initiated: 'bg-gray-100 text-gray-800',
  pending_verification: 'bg-yellow-100 text-yellow-800',
  verified: 'bg-green-100 text-green-800',
  active: 'bg-blue-100 text-blue-800',
  revoked: 'bg-red-100 text-red-800',
  failed: 'bg-red-200 text-red-900',
}

interface AccountsListProps {
  onNavigate?: (page: 'dashboard' | 'accounts' | 'inventory') => void;
  onOpenOnboarding?: () => void;
}

export function AccountsList({ onNavigate, onOpenOnboarding }: AccountsListProps = {}) {
  const { accounts, loading, error, fetchAccounts, deleteAccount, selectAccount } = useAccountsStore()
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [syncingAccounts, setSyncingAccounts] = useState<Set<string>>(new Set())
  const [syncAllInProgress, setSyncAllInProgress] = useState(false)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)

  useEffect(() => {
    fetchAccounts(0, 10)
  }, [])

  const handleDelete = async (id: string) => {
    if (confirm('Are you sure you want to delete this account?')) {
      await deleteAccount(id)
    }
  }

  const handleSelect = (account: CloudAccount) => {
    selectAccount(account)
    setSelectedId(account.id)
  }

  const handleView = (account: CloudAccount) => {
    selectAccount(account)
    if (onNavigate) {
      onNavigate('inventory')
    }
  }

  const handleSync = async (accountId: string, accountName: string) => {
    setSyncingAccounts(prev => new Set(prev).add(accountId))
    setSuccessMessage(null)

    try {
      await inventoryApi.triggerSync(accountId)
      setSuccessMessage(`Successfully triggered sync for ${accountName}`)

      // Auto-hide success message after 3 seconds
      setTimeout(() => setSuccessMessage(null), 3000)
    } catch (err: any) {
      alert(`Failed to sync account: ${err.response?.data?.message || err.message}`)
    } finally {
      setSyncingAccounts(prev => {
        const newSet = new Set(prev)
        newSet.delete(accountId)
        return newSet
      })
    }
  }

  const handleSyncAll = async () => {
    setSyncAllInProgress(true)
    setSuccessMessage(null)

    let successCount = 0
    let failCount = 0

    for (const account of accounts) {
      try {
        await inventoryApi.triggerSync(account.id)
        successCount++
      } catch (err) {
        failCount++
      }
    }

    setSyncAllInProgress(false)

    if (successCount > 0) {
      setSuccessMessage(`Successfully synced ${successCount} account(s)${failCount > 0 ? `, ${failCount} failed` : ''}`)
      setTimeout(() => setSuccessMessage(null), 5000)
    } else {
      alert('Failed to sync all accounts')
    }
  }

  return (
    <div className="p-6">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h2 className="text-3xl font-bold text-gray-900">Cloud Accounts</h2>
          <p className="text-gray-600 mt-1">Manage your multi-cloud accounts</p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={handleSyncAll}
            disabled={syncAllInProgress || accounts.length === 0}
            className={`px-4 py-2 rounded-lg flex items-center gap-2 font-medium transition-all ${
              syncAllInProgress || accounts.length === 0
                ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
                : 'bg-green-600 hover:bg-green-700 text-white'
            }`}
          >
            <RefreshCw className={`w-5 h-5 ${syncAllInProgress ? 'animate-spin' : ''}`} />
            {syncAllInProgress ? 'Syncing...' : 'Sync All'}
          </button>
          <button
            onClick={onOpenOnboarding}
            className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg flex items-center gap-2 font-medium"
          >
            <Plus className="w-5 h-5" />
            Add Account
          </button>
        </div>
      </div>

      {successMessage && (
        <div className="mb-4 p-4 bg-green-50 border border-green-200 rounded-lg text-green-800 flex items-center justify-between">
          <span>{successMessage}</span>
          <button
            onClick={() => setSuccessMessage(null)}
            className="text-green-600 hover:text-green-800 font-bold"
          >
            ✕
          </button>
        </div>
      )}

      {error && (
        <div className="mb-4 p-4 bg-red-50 border border-red-200 rounded-lg text-red-800">
          {error}
        </div>
      )}

      {loading && accounts.length === 0 ? (
        <div className="flex items-center justify-center h-96">
          <div className="text-center">
            <div className="animate-spin">🔄</div>
            <p className="text-gray-600 mt-2">Loading accounts...</p>
          </div>
        </div>
      ) : accounts.length === 0 ? (
        <div className="bg-white rounded-lg border border-gray-200 p-12 text-center">
          <Cloud className="w-12 h-12 text-gray-400 mx-auto mb-4" />
          <p className="text-gray-600 text-lg">No accounts yet</p>
          <p className="text-gray-500">Start by adding your first cloud account</p>
        </div>
      ) : (
        <div className="grid gap-4">
          {accounts.map((account) => (
            <div
              key={account.id}
              onClick={() => handleSelect(account)}
              className={`bg-white rounded-lg border border-gray-200 p-6 cursor-pointer transition hover:shadow-md ${
                selectedId === account.id ? 'ring-2 ring-blue-500' : ''
              }`}
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-3 mb-2">
                    <h3 className="text-lg font-semibold text-gray-900">{account.account_name}</h3>
                    <span
                      className={`px-2 py-1 rounded-full text-xs font-medium ${
                        PROVIDER_COLORS[account.provider as keyof typeof PROVIDER_COLORS]
                      }`}
                    >
                      {account.provider.toUpperCase()}
                    </span>
                    <span
                      className={`px-2 py-1 rounded-full text-xs font-medium ${
                        STATUS_COLORS[account.onboarding_status as keyof typeof STATUS_COLORS]
                      }`}
                    >
                      {account.onboarding_status.replace(/_/g, ' ')}
                    </span>
                  </div>
                  <p className="text-sm text-gray-600">ID: {account.external_account_id}</p>
                  <p className="text-sm text-gray-600">Email: {account.contact_email}</p>
                  {account.organization_name && (
                    <p className="text-sm text-gray-600 mt-1">Organization: {account.organization_name}</p>
                  )}
                </div>

                <div className="flex gap-2">
                  <button
                    onClick={(e) => {
                      e.stopPropagation()
                      handleView(account)
                    }}
                    className="p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg"
                    title="View inventory"
                  >
                    <Eye className="w-5 h-5" />
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation()
                      handleSync(account.id, account.account_name)
                    }}
                    disabled={syncingAccounts.has(account.id)}
                    className={`p-2 rounded-lg ${
                      syncingAccounts.has(account.id)
                        ? 'text-blue-400 cursor-not-allowed'
                        : 'text-gray-400 hover:text-blue-600 hover:bg-blue-50'
                    }`}
                    title="Sync resources"
                  >
                    <RefreshCw className={`w-5 h-5 ${syncingAccounts.has(account.id) ? 'animate-spin' : ''}`} />
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation()
                      handleDelete(account.id)
                    }}
                    className="p-2 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg"
                    title="Delete account"
                  >
                    <Trash2 className="w-5 h-5" />
                  </button>
                </div>
              </div>

              <div className="mt-4 pt-4 border-t border-gray-100 flex items-center justify-between text-xs text-gray-500">
                <span>Created: {new Date(account.created_at).toLocaleDateString()}</span>
                <span>Status: {account.is_active ? '✅ Active' : '❌ Inactive'}</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
