import React, { useEffect, useState } from 'react'
import { complianceApi } from '@/api/client'
import { Shield, AlertTriangle, CheckCircle, XCircle, TrendingUp, RefreshCw } from 'lucide-react'

interface ComplianceDashboardProps {
  accountId: string
}

interface FrameworkData {
  framework: string
  score: number
  risk_rating: string
  assessment_date: string
  total_controls: number
  compliant_controls: number
  non_compliant_controls: number
}

interface DashboardData {
  account_id: string
  overall_compliance_score: number
  frameworks: Record<string, FrameworkData>
  vulnerability_summary: {
    total_open: number
    by_severity: {
      critical: number
      high: number
      medium: number
      low: number
    }
  }
  last_assessment_date: string | null
}

export default function ComplianceDashboard({ accountId }: ComplianceDashboardProps) {
  const [data, setData] = useState<DashboardData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [running, setRunning] = useState(false)

  const fetchDashboard = async () => {
    try {
      setLoading(true)
      setError(null)
      const response = await complianceApi.getDashboard(accountId)
      setData(response.data.data)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load compliance dashboard')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchDashboard()
  }, [accountId])

  const runComplianceCheck = async () => {
    try {
      setRunning(true)
      setError(null)

      await complianceApi.runOnDemandCheck({
        account_id: accountId,
        frameworks: ['hipaa', 'soc2', 'gdpr'],
        force_refresh: false
      })

      // Refresh dashboard after check completes
      setTimeout(() => {
        fetchDashboard()
      }, 2000)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Compliance check failed')
    } finally {
      setRunning(false)
    }
  }

  const getScoreColor = (score: number) => {
    if (score >= 90) return 'text-green-600'
    if (score >= 70) return 'text-yellow-600'
    if (score >= 50) return 'text-orange-600'
    return 'text-red-600'
  }

  const getRiskBadgeColor = (risk: string) => {
    switch (risk.toLowerCase()) {
      case 'critical':
        return 'bg-red-100 text-red-800'
      case 'high':
        return 'bg-orange-100 text-orange-800'
      case 'medium':
        return 'bg-yellow-100 text-yellow-800'
      case 'low':
        return 'bg-green-100 text-green-800'
      default:
        return 'bg-gray-100 text-gray-800'
    }
  }

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'critical':
        return 'text-red-600'
      case 'high':
        return 'text-orange-600'
      case 'medium':
        return 'text-yellow-600'
      case 'low':
        return 'text-blue-600'
      default:
        return 'text-gray-600'
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center p-8">
        <RefreshCw className="w-6 h-6 animate-spin text-blue-600" />
        <span className="ml-2">Loading compliance data...</span>
      </div>
    )
  }

  if (error && !data) {
    return (
      <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-6">
        <div className="flex items-start">
          <AlertTriangle className="w-5 h-5 text-yellow-600 mt-0.5" />
          <div className="ml-3 flex-1">
            <h3 className="text-sm font-medium text-yellow-800">No Compliance Data</h3>
            <p className="text-sm text-yellow-700 mt-1">
              No compliance assessments found for this account. Run your first compliance check to get started.
            </p>
            <button
              onClick={runComplianceCheck}
              disabled={running}
              className="mt-3 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed text-sm font-medium"
            >
              {running ? (
                <>
                  <RefreshCw className="w-4 h-4 inline animate-spin mr-2" />
                  Running Check...
                </>
              ) : (
                <>
                  <Shield className="w-4 h-4 inline mr-2" />
                  Run First Compliance Check
                </>
              )}
            </button>
          </div>
        </div>
      </div>
    )
  }

  if (!data) return null

  return (
    <div className="space-y-6">
      {/* Header with Run Button */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900 flex items-center">
            <Shield className="w-6 h-6 mr-2 text-blue-600" />
            Compliance Dashboard
          </h2>
          {data.last_assessment_date && (
            <p className="text-sm text-gray-500 mt-1">
              Last assessed: {new Date(data.last_assessment_date).toLocaleString()}
            </p>
          )}
        </div>
        <button
          onClick={runComplianceCheck}
          disabled={running}
          className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center"
        >
          {running ? (
            <>
              <RefreshCw className="w-4 h-4 animate-spin mr-2" />
              Running...
            </>
          ) : (
            <>
              <RefreshCw className="w-4 h-4 mr-2" />
              Run Compliance Check
            </>
          )}
        </button>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <p className="text-sm text-red-800">{error}</p>
        </div>
      )}

      {/* Overall Score */}
      <div className="bg-white rounded-lg shadow p-6 border border-gray-200">
        <div className="text-center">
          <p className="text-sm font-medium text-gray-600">Overall Compliance Score</p>
          <p className={`text-5xl font-bold mt-2 ${getScoreColor(data.overall_compliance_score)}`}>
            {data.overall_compliance_score.toFixed(1)}%
          </p>
          <div className="mt-4 flex items-center justify-center">
            {data.overall_compliance_score >= 70 ? (
              <CheckCircle className="w-5 h-5 text-green-600 mr-2" />
            ) : (
              <AlertTriangle className="w-5 h-5 text-yellow-600 mr-2" />
            )}
            <span className="text-sm text-gray-600">
              {data.overall_compliance_score >= 90
                ? 'Excellent compliance posture'
                : data.overall_compliance_score >= 70
                ? 'Good compliance posture'
                : data.overall_compliance_score >= 50
                ? 'Needs improvement'
                : 'Immediate action required'}
            </span>
          </div>
        </div>
      </div>

      {/* Framework Breakdown */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {Object.entries(data.frameworks).map(([key, framework]) => (
          <div key={key} className="bg-white rounded-lg shadow p-6 border border-gray-200">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-gray-900 uppercase">
                {framework.framework}
              </h3>
              <span className={`px-2 py-1 rounded-full text-xs font-medium ${getRiskBadgeColor(framework.risk_rating)}`}>
                {framework.risk_rating}
              </span>
            </div>

            <div className="space-y-3">
              <div>
                <p className="text-sm text-gray-600">Compliance Score</p>
                <p className={`text-3xl font-bold ${getScoreColor(framework.score)}`}>
                  {framework.score.toFixed(1)}%
                </p>
              </div>

              <div className="pt-3 border-t border-gray-200">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-gray-600">Compliant Controls</span>
                  <span className="font-medium text-green-600 flex items-center">
                    <CheckCircle className="w-4 h-4 mr-1" />
                    {framework.compliant_controls}
                  </span>
                </div>
                <div className="flex items-center justify-between text-sm mt-2">
                  <span className="text-gray-600">Non-Compliant</span>
                  <span className="font-medium text-red-600 flex items-center">
                    <XCircle className="w-4 h-4 mr-1" />
                    {framework.non_compliant_controls}
                  </span>
                </div>
                <div className="flex items-center justify-between text-sm mt-2">
                  <span className="text-gray-600">Total Controls</span>
                  <span className="font-medium text-gray-900">
                    {framework.total_controls}
                  </span>
                </div>
              </div>

              <div className="text-xs text-gray-500 pt-2">
                Assessed: {new Date(framework.assessment_date).toLocaleDateString()}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Vulnerability Summary */}
      <div className="bg-white rounded-lg shadow p-6 border border-gray-200">
        <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
          <AlertTriangle className="w-5 h-5 mr-2 text-orange-600" />
          Vulnerability Summary
        </h3>

        <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
          <div className="text-center">
            <p className="text-sm text-gray-600">Total Open</p>
            <p className="text-2xl font-bold text-gray-900 mt-1">
              {data.vulnerability_summary.total_open}
            </p>
          </div>
          <div className="text-center">
            <p className="text-sm text-gray-600">Critical</p>
            <p className={`text-2xl font-bold mt-1 ${getSeverityColor('critical')}`}>
              {data.vulnerability_summary.by_severity.critical}
            </p>
          </div>
          <div className="text-center">
            <p className="text-sm text-gray-600">High</p>
            <p className={`text-2xl font-bold mt-1 ${getSeverityColor('high')}`}>
              {data.vulnerability_summary.by_severity.high}
            </p>
          </div>
          <div className="text-center">
            <p className="text-sm text-gray-600">Medium</p>
            <p className={`text-2xl font-bold mt-1 ${getSeverityColor('medium')}`}>
              {data.vulnerability_summary.by_severity.medium}
            </p>
          </div>
          <div className="text-center">
            <p className="text-sm text-gray-600">Low</p>
            <p className={`text-2xl font-bold mt-1 ${getSeverityColor('low')}`}>
              {data.vulnerability_summary.by_severity.low}
            </p>
          </div>
        </div>

        {data.vulnerability_summary.total_open > 0 && (
          <div className="mt-4 pt-4 border-t border-gray-200">
            <a
              href={`/accounts/${accountId}/vulnerabilities`}
              className="text-sm text-blue-600 hover:text-blue-800 font-medium flex items-center"
            >
              View All Vulnerabilities
              <TrendingUp className="w-4 h-4 ml-1" />
            </a>
          </div>
        )}
      </div>
    </div>
  )
}
