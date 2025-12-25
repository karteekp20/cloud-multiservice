import { useEffect, useState, useRef } from 'react'
import { inventoryApi } from '@/api/client'
import { useInventoryStore } from '@/store/inventory'
import { ResourceBadge, StateBadge } from './Badge'
import { ProviderBadge } from './ProviderLogo'

interface Props {
  accountId: string
  resourceType?: string
}

// Utility function to format timestamps
function formatTimestamp(timestamp: string | Date | null | undefined): string {
  if (!timestamp) return 'N/A'
  try {
    const date = new Date(timestamp)
    return date.toLocaleString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  } catch {
    return 'Invalid date'
  }
}

export function ResourcesTable({ accountId, resourceType }: Props) {
  const { resources, filters, loading, error, setResources, setLoading, setError } = useInventoryStore()
  const [selectedResource, setSelectedResource] = useState<any>(null)
  const [currentPage, setCurrentPage] = useState(1)
  const [totalCount, setTotalCount] = useState(0)
  const itemsPerPage = 50

  useEffect(() => {
    const fetchResources = async () => {
      setLoading(true)
      try {
        // Map filter keys to API parameter names
        const params: any = {
          limit: itemsPerPage,
          offset: (currentPage - 1) * itemsPerPage,
        }

        if (resourceType) params.resource_type = resourceType
        if (filters.resourceType) params.resource_type = filters.resourceType
        if (filters.provider) params.cloud_provider = filters.provider
        if (filters.state) params.state = filters.state
        if (filters.region) params.region = filters.region

        const response = await inventoryApi.getResources(accountId, params)
        const resourceList = response.data.resources || response.data || []
        setResources(resourceList)
        setTotalCount(response.data.count || resourceList.length)
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to fetch resources')
      } finally {
        setLoading(false)
      }
    }

    fetchResources()
  }, [accountId, resourceType, filters, currentPage, setResources, setLoading, setError])

  const totalPages = Math.ceil(totalCount / itemsPerPage)

  if (loading) return <div className="text-center py-4">Loading resources...</div>
  if (error) return <div className="text-red-600 py-4">Error: {error}</div>

  return (
    <div className="bg-white rounded-lg shadow overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-gray-100 border-b">
            <tr>
              <th className="px-4 py-3 text-left font-semibold text-gray-700">Name</th>
              <th className="px-4 py-3 text-left font-semibold text-gray-700">Resource ID</th>
              <th className="px-4 py-3 text-left font-semibold text-gray-700">Type</th>
              <th className="px-4 py-3 text-left font-semibold text-gray-700">Provider</th>
              <th className="px-4 py-3 text-left font-semibold text-gray-700">Region</th>
              <th className="px-4 py-3 text-left font-semibold text-gray-700 hidden md:table-cell">AZ</th>
              <th className="px-4 py-3 text-left font-semibold text-gray-700">State</th>
              <th className="px-4 py-3 text-left font-semibold text-gray-700 hidden lg:table-cell">Discovered</th>
              <th className="px-4 py-3 text-left font-semibold text-gray-700">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200">
            {resources.length === 0 ? (
              <tr>
                <td colSpan={9} className="px-4 py-8 text-center text-gray-500">
                  No resources found
                </td>
              </tr>
            ) : (
              resources.map((resource) => (
                <tr key={resource.id} className="hover:bg-gray-50 transition-colors">
                  <td className="px-4 py-3 font-medium text-gray-900">
                    {resource.resource_name || 'N/A'}
                  </td>
                  <td className="px-4 py-3 text-gray-600 font-mono text-xs max-w-xs truncate" title={resource.resource_id}>
                    {resource.resource_id || 'N/A'}
                  </td>
                  <td className="px-4 py-3">
                    <ResourceBadge
                      resourceType={resource.resource_type || 'unknown'}
                      size="sm"
                    />
                  </td>
                  <td className="px-4 py-3">
                    <ProviderBadge
                      provider={resource.cloud_provider || 'aws'}
                      size="sm"
                    />
                  </td>
                  <td className="px-4 py-3 text-gray-600">{resource.region || 'N/A'}</td>
                  <td className="px-4 py-3 text-gray-600 text-xs hidden md:table-cell">
                    {resource.availability_zone ||
                     resource.resource_config?.availability_zone ||
                     'N/A'}
                  </td>
                  <td className="px-4 py-3">
                    {resource.state ? (
                      <StateBadge state={resource.state} size="sm" />
                    ) : (
                      <span className="text-gray-400 text-xs">Unknown</span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-gray-600 text-xs hidden lg:table-cell">
                    {formatTimestamp(resource.discovered_at)}
                  </td>
                  <td className="px-4 py-3">
                    <button
                      onClick={() => setSelectedResource(resource)}
                      className="px-3 py-1.5 text-sm bg-gradient-to-r from-blue-50 to-blue-100 text-blue-700 border border-blue-200 rounded-lg hover:from-blue-100 hover:to-blue-200 hover:border-blue-300 font-medium transition-all"
                    >
                      Details
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination Controls */}
      {totalPages > 1 && (
        <div className="px-6 py-4 bg-gray-50 border-t flex items-center justify-between">
          <div className="text-sm text-gray-600">
            Showing {(currentPage - 1) * itemsPerPage + 1} - {Math.min(currentPage * itemsPerPage, totalCount)} of {totalCount} resources
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setCurrentPage(Math.max(1, currentPage - 1))}
              disabled={currentPage === 1}
              className={`px-4 py-2 rounded-lg font-medium transition-all ${
                currentPage === 1
                  ? 'bg-gray-200 text-gray-400 cursor-not-allowed'
                  : 'bg-white border border-gray-300 text-gray-700 hover:bg-gray-50 hover:border-gray-400'
              }`}
            >
              Previous
            </button>
            <div className="flex items-center gap-1">
              {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
                let pageNum
                if (totalPages <= 5) {
                  pageNum = i + 1
                } else if (currentPage <= 3) {
                  pageNum = i + 1
                } else if (currentPage >= totalPages - 2) {
                  pageNum = totalPages - 4 + i
                } else {
                  pageNum = currentPage - 2 + i
                }
                return (
                  <button
                    key={pageNum}
                    onClick={() => setCurrentPage(pageNum)}
                    className={`w-10 h-10 rounded-lg font-medium transition-all ${
                      currentPage === pageNum
                        ? 'bg-gradient-to-r from-blue-600 to-blue-700 text-white shadow-md'
                        : 'bg-white border border-gray-300 text-gray-700 hover:bg-gray-50 hover:border-gray-400'
                    }`}
                  >
                    {pageNum}
                  </button>
                )
              })}
            </div>
            <button
              onClick={() => setCurrentPage(Math.min(totalPages, currentPage + 1))}
              disabled={currentPage === totalPages}
              className={`px-4 py-2 rounded-lg font-medium transition-all ${
                currentPage === totalPages
                  ? 'bg-gray-200 text-gray-400 cursor-not-allowed'
                  : 'bg-white border border-gray-300 text-gray-700 hover:bg-gray-50 hover:border-gray-400'
              }`}
            >
              Next
            </button>
          </div>
        </div>
      )}

      {selectedResource && (
        <ResourceDetailModal
          resource={selectedResource}
          onClose={() => setSelectedResource(null)}
          accountId={accountId}
        />
      )}
    </div>
  )
}

interface ResourceDetailModalProps {
  resource: any
  accountId: string
  onClose: () => void
}

function ResourceDetailModal({ resource, accountId, onClose }: ResourceDetailModalProps) {
  const [details, setDetails] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [showRawJSON, setShowRawJSON] = useState(false)
  const hasFetchedRef = useRef(false)

  useEffect(() => {
    // Prevent duplicate calls in React Strict Mode
    if (hasFetchedRef.current) return

    const fetchDetails = async () => {
      hasFetchedRef.current = true
      setLoading(true)
      setError(null)
      try {
        const response = await inventoryApi.getResourceDetails(accountId, resource.id)

        // Check if response has data
        if (response.data && Object.keys(response.data).length > 0) {
          setDetails(response.data)
        } else {
          setDetails(resource)
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load details')
        // Use the resource data we already have as fallback
        setDetails(resource)
      } finally {
        setLoading(false)
      }
    }

    fetchDetails()

    return () => {
      // Cleanup function
      hasFetchedRef.current = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [resource.id, accountId])

  const config = details?.resource_config || {}
  const resourceType = details?.resource_type || resource.resource_type

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4 overflow-y-auto">
      <div className="bg-white rounded-lg max-w-4xl w-full max-h-[90vh] overflow-auto my-8">
        {/* Header */}
        <div className="sticky top-0 bg-gradient-to-r from-blue-600 to-blue-700 px-6 py-4 flex justify-between items-center border-b z-10">
          <div className="flex items-center gap-3">
            <h3 className="text-lg font-semibold text-white">
              {details?.resource_name || resource.resource_name || 'Resource Details'}
            </h3>
            <ResourceBadge
              resourceType={resourceType}
              size="sm"
              showIcon={true}
              showText={false}
            />
          </div>
          <button
            onClick={onClose}
            className="w-8 h-8 flex items-center justify-center rounded-lg text-white hover:bg-white hover:bg-opacity-20 transition-colors"
          >
            ✕
          </button>
        </div>

        <div className="px-6 py-6">
          {loading ? (
            <div className="text-center py-8">
              <div className="animate-spin text-4xl mb-4">⚙️</div>
              <p className="text-gray-600">Loading details...</p>
            </div>
          ) : error && !details ? (
            <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-center">
              <p className="text-red-800 font-medium">Error loading details</p>
              <p className="text-red-600 text-sm mt-1">{error}</p>
            </div>
          ) : details ? (
            <div className="space-y-6">
              {/* Basic Information */}
              <div>
                <h4 className="text-sm font-bold text-gray-900 mb-3 pb-2 border-b">Basic Information</h4>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-xs font-semibold text-gray-500 uppercase">Resource ID</label>
                    <p className="text-sm mt-1 font-mono break-all">{details.resource_id || 'N/A'}</p>
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-gray-500 uppercase">Name</label>
                    <p className="text-sm mt-1">{details.resource_name || 'N/A'}</p>
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-gray-500 uppercase">Type</label>
                    <p className="text-sm mt-1">{details.resource_type || 'N/A'}</p>
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-gray-500 uppercase">Provider</label>
                    <p className="text-sm mt-1 capitalize">{details.cloud_provider || 'N/A'}</p>
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-gray-500 uppercase">Region</label>
                    <p className="text-sm mt-1">{details.region || 'N/A'}</p>
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-gray-500 uppercase">State</label>
                    <div className="mt-1">
                      {details.state ? (
                        <StateBadge state={details.state} size="sm" />
                      ) : (
                        <span className="text-gray-400 text-xs">N/A</span>
                      )}
                    </div>
                  </div>
                </div>
              </div>

              {/* Timestamps */}
              <div>
                <h4 className="text-sm font-bold text-gray-900 mb-3 pb-2 border-b">Timestamps</h4>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-xs font-semibold text-gray-500 uppercase">Discovered At</label>
                    <p className="text-sm mt-1">{formatTimestamp(details.discovered_at)}</p>
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-gray-500 uppercase">Last Synced</label>
                    <p className="text-sm mt-1">{formatTimestamp(details.last_synced_at)}</p>
                  </div>
                </div>
              </div>

              {/* Tags */}
              {details.tags && Object.keys(details.tags).length > 0 && (
                <div>
                  <h4 className="text-sm font-bold text-gray-900 mb-3 pb-2 border-b">Tags</h4>
                  <div className="grid grid-cols-2 gap-3">
                    {Object.entries(details.tags).map(([key, value]) => (
                      <div key={key} className="bg-gray-50 px-3 py-2 rounded">
                        <span className="text-xs font-semibold text-gray-600">{key}:</span>{' '}
                        <span className="text-sm text-gray-900">{String(value)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Resource-Specific Configuration */}
              {Object.keys(config).length > 0 && (
                <div>
                  <h4 className="text-sm font-bold text-gray-900 mb-3 pb-2 border-b">Configuration</h4>

                  {/* EC2 Instance specific */}
                  {resourceType === 'compute_instance' && (
                    <div className="grid grid-cols-2 gap-4">
                      {config.instance_type && (
                        <div>
                          <label className="text-xs font-semibold text-gray-500 uppercase">Instance Type</label>
                          <p className="text-sm mt-1">{config.instance_type}</p>
                        </div>
                      )}
                      {config.private_ip && (
                        <div>
                          <label className="text-xs font-semibold text-gray-500 uppercase">Private IP</label>
                          <p className="text-sm mt-1 font-mono">{config.private_ip}</p>
                        </div>
                      )}
                      {config.public_ip && (
                        <div>
                          <label className="text-xs font-semibold text-gray-500 uppercase">Public IP</label>
                          <p className="text-sm mt-1 font-mono">{config.public_ip}</p>
                        </div>
                      )}
                      {config.vpc_id && (
                        <div>
                          <label className="text-xs font-semibold text-gray-500 uppercase">VPC ID</label>
                          <p className="text-sm mt-1 font-mono">{config.vpc_id}</p>
                        </div>
                      )}
                      {(details.availability_zone || config.availability_zone) && (
                        <div>
                          <label className="text-xs font-semibold text-gray-500 uppercase">Availability Zone</label>
                          <p className="text-sm mt-1">{details.availability_zone || config.availability_zone}</p>
                        </div>
                      )}
                      {config.platform && (
                        <div>
                          <label className="text-xs font-semibold text-gray-500 uppercase">Platform</label>
                          <p className="text-sm mt-1">{config.platform}</p>
                        </div>
                      )}
                    </div>
                  )}

                  {/* S3 Bucket specific */}
                  {resourceType === 's3_bucket' && (
                    <div className="grid grid-cols-2 gap-4">
                      {config.encryption_enabled !== undefined && (
                        <div>
                          <label className="text-xs font-semibold text-gray-500 uppercase">Encryption</label>
                          <p className="text-sm mt-1">{config.encryption_enabled ? '✅ Enabled' : '❌ Disabled'}</p>
                        </div>
                      )}
                      {config.versioning_enabled !== undefined && (
                        <div>
                          <label className="text-xs font-semibold text-gray-500 uppercase">Versioning</label>
                          <p className="text-sm mt-1">{config.versioning_enabled ? '✅ Enabled' : '❌ Disabled'}</p>
                        </div>
                      )}
                      {config.public_access_blocked !== undefined && (
                        <div>
                          <label className="text-xs font-semibold text-gray-500 uppercase">Public Access</label>
                          <p className="text-sm mt-1">{config.public_access_blocked ? '🔒 Blocked' : '⚠️ Allowed'}</p>
                        </div>
                      )}
                    </div>
                  )}

                  {/* RDS Database specific */}
                  {resourceType === 'rds_database' && (
                    <div className="grid grid-cols-2 gap-4">
                      {config.engine && (
                        <div>
                          <label className="text-xs font-semibold text-gray-500 uppercase">Engine</label>
                          <p className="text-sm mt-1">{config.engine} {config.engine_version}</p>
                        </div>
                      )}
                      {config.db_instance_class && (
                        <div>
                          <label className="text-xs font-semibold text-gray-500 uppercase">Instance Class</label>
                          <p className="text-sm mt-1">{config.db_instance_class}</p>
                        </div>
                      )}
                      {config.endpoint && (
                        <div>
                          <label className="text-xs font-semibold text-gray-500 uppercase">Endpoint</label>
                          <p className="text-sm mt-1 font-mono text-xs break-all">{config.endpoint}</p>
                        </div>
                      )}
                      {config.multi_az !== undefined && (
                        <div>
                          <label className="text-xs font-semibold text-gray-500 uppercase">Multi-AZ</label>
                          <p className="text-sm mt-1">{config.multi_az ? '✅ Enabled' : '❌ Disabled'}</p>
                        </div>
                      )}
                      {config.storage_encrypted !== undefined && (
                        <div>
                          <label className="text-xs font-semibold text-gray-500 uppercase">Encryption</label>
                          <p className="text-sm mt-1">{config.storage_encrypted ? '✅ Enabled' : '❌ Disabled'}</p>
                        </div>
                      )}
                      {config.publicly_accessible !== undefined && (
                        <div>
                          <label className="text-xs font-semibold text-gray-500 uppercase">Public Access</label>
                          <p className="text-sm mt-1">{config.publicly_accessible ? '⚠️ Yes' : '🔒 No'}</p>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Lambda Function specific */}
                  {resourceType === 'lambda_function' && (
                    <div className="grid grid-cols-2 gap-4">
                      {config.runtime && (
                        <div>
                          <label className="text-xs font-semibold text-gray-500 uppercase">Runtime</label>
                          <p className="text-sm mt-1">{config.runtime}</p>
                        </div>
                      )}
                      {config.memory_size && (
                        <div>
                          <label className="text-xs font-semibold text-gray-500 uppercase">Memory</label>
                          <p className="text-sm mt-1">{config.memory_size} MB</p>
                        </div>
                      )}
                      {config.timeout && (
                        <div>
                          <label className="text-xs font-semibold text-gray-500 uppercase">Timeout</label>
                          <p className="text-sm mt-1">{config.timeout} seconds</p>
                        </div>
                      )}
                      {config.handler && (
                        <div>
                          <label className="text-xs font-semibold text-gray-500 uppercase">Handler</label>
                          <p className="text-sm mt-1 font-mono text-xs">{config.handler}</p>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}

              {/* Raw JSON Toggle */}
              <div>
                <h4 className="text-sm font-bold text-gray-900 mb-3 pb-2 border-b">Raw Configuration</h4>
                <button
                  onClick={() => setShowRawJSON(!showRawJSON)}
                  className="px-4 py-2 bg-gradient-to-r from-slate-100 to-slate-200 text-slate-700 border border-slate-300 rounded-lg hover:from-slate-200 hover:to-slate-300 hover:border-slate-400 font-medium transition-all shadow-sm hover:shadow flex items-center gap-2"
                >
                  <span className="text-lg">{showRawJSON ? '▼' : '▶'}</span>
                  <span>{showRawJSON ? 'Hide' : 'Show'} Full Configuration (JSON)</span>
                </button>
                {showRawJSON && (
                  <div className="mt-4 border border-gray-200 rounded-lg overflow-hidden">
                    <div className="bg-gray-800 px-4 py-2 flex items-center justify-between">
                      <span className="text-xs font-mono text-gray-300">JSON Configuration</span>
                      <button
                        onClick={() => {
                          navigator.clipboard.writeText(JSON.stringify(details, null, 2))
                        }}
                        className="text-xs px-2 py-1 bg-gray-700 hover:bg-gray-600 text-gray-200 rounded transition-colors"
                      >
                        Copy
                      </button>
                    </div>
                    <pre className="bg-gray-900 text-gray-100 p-4 text-xs overflow-auto max-h-96">
                      {JSON.stringify(details, null, 2)}
                    </pre>
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="text-gray-500 text-center py-8">No details available</div>
          )}
        </div>

        {/* Footer */}
        <div className="sticky bottom-0 bg-gray-50 px-6 py-4 border-t flex justify-end">
          <button
            onClick={onClose}
            className="px-6 py-2 bg-gradient-to-r from-gray-600 to-gray-700 text-white rounded-lg hover:from-gray-700 hover:to-gray-800 font-medium transition-all shadow-sm hover:shadow"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  )
}
