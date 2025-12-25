import { create } from 'zustand'

interface InventoryResource {
  id: string
  name: string
  type: string
  provider: string
  state?: string
  region?: string
  cost?: number
  tags?: Record<string, string>
  metadata?: Record<string, any>
}

interface InventorySummary {
  total_resources: number
  by_provider?: Record<string, number>
  by_resource_type?: Record<string, number>
  by_state?: Record<string, number>
}

interface InventoryFilter {
  resourceType?: string
  provider?: string
  state?: string
  region?: string
}

interface InventoryStore {
  selectedAccountId: string | null
  resources: InventoryResource[]
  summary: InventorySummary | null
  filters: InventoryFilter
  loading: boolean
  error: string | null
  
  setSelectedAccountId: (id: string | null) => void
  setResources: (resources: InventoryResource[]) => void
  setSummary: (summary: InventorySummary | null) => void
  setFilters: (filters: InventoryFilter) => void
  setLoading: (loading: boolean) => void
  setError: (error: string | null) => void
  clearInventory: () => void
}

export const useInventoryStore = create<InventoryStore>((set) => ({
  selectedAccountId: null,
  resources: [],
  summary: null,
  filters: {},
  loading: false,
  error: null,

  setSelectedAccountId: (id) => set({ selectedAccountId: id }),
  setResources: (resources) => set({ resources }),
  setSummary: (summary) => set({ summary }),
  setFilters: (filters) => set({ filters }),
  setLoading: (loading) => set({ loading }),
  setError: (error) => set({ error }),
  clearInventory: () =>
    set({
      selectedAccountId: null,
      resources: [],
      summary: null,
      filters: {},
      error: null,
    }),
}))
