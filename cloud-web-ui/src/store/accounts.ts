import { create } from 'zustand'
import type { CloudAccount } from '@/types'
import { accountApi } from '@/api/client'

interface AccountsStore {
  accounts: CloudAccount[]
  loading: boolean
  error: string | null
  selectedAccount: CloudAccount | null
  
  fetchAccounts: (skip?: number, limit?: number) => Promise<void>
  getAccount: (id: string) => Promise<CloudAccount | null>
  createAccount: (data: Partial<CloudAccount>) => Promise<CloudAccount | null>
  updateAccount: (id: string, data: Partial<CloudAccount>) => Promise<CloudAccount | null>
  deleteAccount: (id: string) => Promise<boolean>
  selectAccount: (account: CloudAccount | null) => void
  searchAccounts: (query: string) => Promise<CloudAccount[]>
  clearError: () => void
}

export const useAccountsStore = create<AccountsStore>((set) => ({
  accounts: [],
  loading: false,
  error: null,
  selectedAccount: null,

  fetchAccounts: async (skip = 0, limit = 10) => {
    set({ loading: true, error: null })
    try {
      const response = await accountApi.list(skip, limit)
      set({ accounts: response.data.accounts, loading: false })
    } catch (error: any) {
      set({
        error: error.response?.data?.message || 'Failed to fetch accounts',
        loading: false,
      })
    }
  },

  getAccount: async (id: string) => {
    set({ loading: true, error: null })
    try {
      const response = await accountApi.get(id)
      set({ selectedAccount: response.data, loading: false })
      return response.data
    } catch (error: any) {
      set({
        error: error.response?.data?.message || 'Failed to fetch account',
        loading: false,
      })
      return null
    }
  },

  createAccount: async (data: Partial<CloudAccount>) => {
    set({ loading: true, error: null })
    try {
      const response = await accountApi.create(data)
      set((state) => ({
        accounts: [response.data, ...state.accounts],
        loading: false,
      }))
      return response.data
    } catch (error: any) {
      set({
        error: error.response?.data?.message || 'Failed to create account',
        loading: false,
      })
      return null
    }
  },

  updateAccount: async (id: string, data: Partial<CloudAccount>) => {
    set({ loading: true, error: null })
    try {
      const response = await accountApi.update(id, data)
      set((state) => ({
        accounts: state.accounts.map((a) => (a.id === id ? response.data : a)),
        selectedAccount: state.selectedAccount?.id === id ? response.data : state.selectedAccount,
        loading: false,
      }))
      return response.data
    } catch (error: any) {
      set({
        error: error.response?.data?.message || 'Failed to update account',
        loading: false,
      })
      return null
    }
  },

  deleteAccount: async (id: string) => {
    set({ loading: true, error: null })
    try {
      await accountApi.delete(id)
      set((state) => ({
        accounts: state.accounts.filter((a) => a.id !== id),
        selectedAccount: state.selectedAccount?.id === id ? null : state.selectedAccount,
        loading: false,
      }))
      return true
    } catch (error: any) {
      set({
        error: error.response?.data?.message || 'Failed to delete account',
        loading: false,
      })
      return false
    }
  },

  selectAccount: (account) => set({ selectedAccount: account }),

  searchAccounts: async (query: string) => {
    try {
      const response = await accountApi.search(query)
      return response.data.accounts
    } catch (error) {
      set({ error: 'Failed to search accounts' })
      return []
    }
  },

  clearError: () => set({ error: null }),
}))
