import React, { useState } from 'react'
import { complianceApi } from '@/api/client'
import { Shield, RefreshCw, CheckCircle, XCircle } from 'lucide-react'

interface ComplianceButtonProps {
  accountId: string
  variant?: 'default' | 'icon-only'
  onComplete?: () => void
}

export default function ComplianceButton({
  accountId,
  variant = 'default',
  onComplete
}: ComplianceButtonProps) {
  const [running, setRunning] = useState(false)
  const [status, setStatus] = useState<'idle' | 'success' | 'error'>('idle')
  const [message, setMessage] = useState('')

  const runCompliance = async () => {
    try {
      setRunning(true)
      setStatus('idle')
      setMessage('')

      const response = await complianceApi.runOnDemandCheck({
        account_id: accountId,
        frameworks: ['hipaa', 'soc2', 'gdpr'],
        force_refresh: false
      })

      setStatus('success')
      setMessage('Compliance check completed successfully')

      if (onComplete) {
        onComplete()
      }

      // Reset status after 3 seconds
      setTimeout(() => {
        setStatus('idle')
        setMessage('')
      }, 3000)
    } catch (error: any) {
      setStatus('error')
      setMessage(error.response?.data?.detail || 'Compliance check failed')

      // Reset status after 3 seconds
      setTimeout(() => {
        setStatus('idle')
        setMessage('')
      }, 3000)
    } finally {
      setRunning(false)
    }
  }

  if (variant === 'icon-only') {
    return (
      <div className="relative">
        <button
          onClick={runCompliance}
          disabled={running}
          title="Run Compliance Check"
          className={`
            p-2 rounded-lg transition-colors
            ${status === 'success' ? 'bg-green-100 text-green-700' : ''}
            ${status === 'error' ? 'bg-red-100 text-red-700' : ''}
            ${status === 'idle' ? 'bg-blue-50 text-blue-600 hover:bg-blue-100' : ''}
            ${running ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}
          `}
        >
          {running ? (
            <RefreshCw className="w-5 h-5 animate-spin" />
          ) : status === 'success' ? (
            <CheckCircle className="w-5 h-5" />
          ) : status === 'error' ? (
            <XCircle className="w-5 h-5" />
          ) : (
            <Shield className="w-5 h-5" />
          )}
        </button>
        {message && (
          <div className={`
            absolute top-full mt-2 right-0 w-48 p-2 rounded-lg shadow-lg text-xs z-10
            ${status === 'success' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}
          `}>
            {message}
          </div>
        )}
      </div>
    )
  }

  return (
    <div className="space-y-2">
      <button
        onClick={runCompliance}
        disabled={running}
        className={`
          w-full px-4 py-3 rounded-lg font-medium transition-all flex items-center justify-center
          ${running ? 'bg-blue-400 cursor-not-allowed' : 'bg-blue-600 hover:bg-blue-700'}
          ${status === 'success' ? 'bg-green-600 hover:bg-green-700' : ''}
          ${status === 'error' ? 'bg-red-600 hover:bg-red-700' : ''}
          text-white
        `}
      >
        {running ? (
          <>
            <RefreshCw className="w-5 h-5 animate-spin mr-2" />
            Running Compliance Check...
          </>
        ) : status === 'success' ? (
          <>
            <CheckCircle className="w-5 h-5 mr-2" />
            Check Complete
          </>
        ) : status === 'error' ? (
          <>
            <XCircle className="w-5 h-5 mr-2" />
            Check Failed
          </>
        ) : (
          <>
            <Shield className="w-5 h-5 mr-2" />
            Run Compliance Check
          </>
        )}
      </button>

      {message && (
        <div className={`
          p-3 rounded-lg text-sm
          ${status === 'success' ? 'bg-green-50 text-green-800 border border-green-200' : ''}
          ${status === 'error' ? 'bg-red-50 text-red-800 border border-red-200' : ''}
        `}>
          {message}
        </div>
      )}
    </div>
  )
}
