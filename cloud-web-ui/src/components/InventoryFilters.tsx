import { useInventoryStore } from '@/store/inventory'

interface Props {
  accountId: string
}

const resourceTypes = ['compute_instance', 'storage', 'database', 'network', 'ec2', 's3']
const providers = ['aws', 'azure', 'gcp']
const states = ['running', 'stopped', 'pending', 'error']
const regions = ['us-east-1', 'us-west-2', 'eu-west-1', 'ap-southeast-1']

export function InventoryFilters({ accountId }: Props) {
  const { filters, setFilters } = useInventoryStore()

  const handleFilterChange = (key: string, value: string) => {
    setFilters({
      ...filters,
      [key]: value === '' ? undefined : value,
    })
  }

  const clearFilters = () => {
    setFilters({})
  }

  return (
    <div className="bg-white rounded-lg shadow p-4 mb-6">
      <h3 className="font-semibold mb-4">Filters</h3>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Resource Type</label>
          <select
            value={filters.resourceType || ''}
            onChange={(e) => handleFilterChange('resourceType', e.target.value)}
            className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">All Types</option>
            {resourceTypes.map((type) => (
              <option key={type} value={type}>
                {type.replace(/_/g, ' ')}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Provider</label>
          <select
            value={filters.provider || ''}
            onChange={(e) => handleFilterChange('provider', e.target.value)}
            className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">All Providers</option>
            {providers.map((provider) => (
              <option key={provider} value={provider}>
                {provider.toUpperCase()}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">State</label>
          <select
            value={filters.state || ''}
            onChange={(e) => handleFilterChange('state', e.target.value)}
            className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">All States</option>
            {states.map((state) => (
              <option key={state} value={state}>
                {state.charAt(0).toUpperCase() + state.slice(1)}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Region</label>
          <select
            value={filters.region || ''}
            onChange={(e) => handleFilterChange('region', e.target.value)}
            className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">All Regions</option>
            {regions.map((region) => (
              <option key={region} value={region}>
                {region}
              </option>
            ))}
          </select>
        </div>
      </div>

      {Object.keys(filters).some((key) => filters[key as keyof typeof filters]) && (
        <button
          onClick={clearFilters}
          className="mt-4 px-3 py-1 text-sm bg-gray-200 hover:bg-gray-300 rounded"
        >
          Clear Filters
        </button>
      )}
    </div>
  )
}
