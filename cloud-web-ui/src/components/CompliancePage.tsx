import React, { useState } from 'react'
import { useParams } from 'react-router-dom'
import ComplianceDashboard from './ComplianceDashboard'
import VulnerabilityList from './VulnerabilityList'

export default function CompliancePage() {
  const { accountId } = useParams<{ accountId: string }>()
  const [activeTab, setActiveTab] = useState<'dashboard' | 'vulnerabilities'>('dashboard')

  if (!accountId) {
    return (
      <div className="p-8 text-center">
        <p className="text-red-600">Account ID is required</p>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Tabs */}
        <div className="border-b border-gray-200 mb-6">
          <nav className="-mb-px flex space-x-8">
            <button
              onClick={() => setActiveTab('dashboard')}
              className={`
                py-4 px-1 border-b-2 font-medium text-sm
                ${
                  activeTab === 'dashboard'
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }
              `}
            >
              Compliance Dashboard
            </button>
            <button
              onClick={() => setActiveTab('vulnerabilities')}
              className={`
                py-4 px-1 border-b-2 font-medium text-sm
                ${
                  activeTab === 'vulnerabilities'
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }
              `}
            >
              Vulnerabilities
            </button>
          </nav>
        </div>

        {/* Content */}
        <div className="mt-6">
          {activeTab === 'dashboard' && <ComplianceDashboard accountId={accountId} />}
          {activeTab === 'vulnerabilities' && <VulnerabilityList accountId={accountId} />}
        </div>
      </div>
    </div>
  )
}
