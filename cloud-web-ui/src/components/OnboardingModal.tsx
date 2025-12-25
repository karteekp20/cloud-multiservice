import { useState, useEffect } from 'react'
import { X, CheckCircle, AlertCircle, Loader } from 'lucide-react'
import { onboardingApi } from '@/api/client'

interface OnboardingModalProps {
  isOpen: boolean
  onClose: () => void
  onSuccess?: () => void
}

interface OnboardingResponse {
  status: string
  account_id: string
  onboarding_token: string
  cloudformation_url?: string
  external_id?: string
  instructions?: string
  cloudformation_template?: string
}

export function OnboardingModal({ isOpen, onClose, onSuccess }: OnboardingModalProps) {
  const [provider, setProvider] = useState<'aws' | 'azure' | 'gcp'>('aws')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [step, setStep] = useState<'form' | 'cf' | 'verify'>('form')
  const [onboardingData, setOnboardingData] = useState<OnboardingResponse | null>(null)
  const [verificationData, setVerificationData] = useState({
    aws_role_arn: '',
    external_id: '',
  })
  const [isChecking, setIsChecking] = useState(false)
  const [stackStatus, setStackStatus] = useState<any>(null)
  const [checkingInterval, setCheckingInterval] = useState<NodeJS.Timeout | null>(null)
  const [formData, setFormData] = useState({
    account_name: '',
    account_identifier: '',
    contact_email: '',
    aws_account_number: '',
  })

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target
    setFormData((prev) => ({ ...prev, [name]: value }))
  }

  const handleInitiate = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError(null)

    try {
      const response = await onboardingApi.initiate(provider, formData)
      setOnboardingData(response.data)
      setVerificationData({
        ...verificationData,
        external_id: response.data.external_id || '',
      })
      setStep('cf')
    } catch (err: any) {
      setError(err.response?.data?.message || 'Failed to initiate onboarding')
    } finally {
      setLoading(false)
    }
  }

  // Auto-check CloudFormation stack status
  useEffect(() => {
    if (step === 'cf' && onboardingData && provider === 'aws') {
      const checkStack = async () => {
        setIsChecking(true)
        try {
          const response = await onboardingApi.checkStackStatus(provider, onboardingData.onboarding_token)
          console.log('Stack status:', response.data)
          setStackStatus(response.data)

          // If Role ARN found, auto-populate and auto-verify
          if (response.data.role_arn && response.data.ready) {
            setVerificationData(prev => ({
              ...prev,
              aws_role_arn: response.data.role_arn,
            }))

            // Auto-trigger verification
            setTimeout(() => handleAutoVerify(response.data.role_arn), 1000)
          }
        } catch (err) {
          // Stack not found yet, keep checking
        } finally {
          setIsChecking(false)
        }
      }

      // Check immediately and then every 10 seconds
      checkStack()
      const interval = setInterval(checkStack, 10000)
      setCheckingInterval(interval)

      return () => {
        if (interval) clearInterval(interval)
      }
    }
  }, [step, onboardingData, provider])

  const handleAutoVerify = async (roleArn: string) => {
    if (!onboardingData) return

    setLoading(true)
    setError(null)

    try {
      await onboardingApi.verify(provider, onboardingData.onboarding_token, {
        aws_account_number: formData.aws_account_number,
        aws_role_arn: roleArn,
        external_id: verificationData.external_id,
      })

      setStep('verify')
      setTimeout(() => {
        onSuccess?.()
        onClose()
        // Reset form
        setFormData({ account_name: '', account_identifier: '', contact_email: '', aws_account_number: '' })
        setStep('form')
        setOnboardingData(null)
      }, 2000)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Verification failed')
    } finally {
      setLoading(false)
    }
  }

  const handleVerify = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!onboardingData) return

    // Clear interval before manual verification
    if (checkingInterval) clearInterval(checkingInterval)

    setLoading(true)
    setError(null)

    try {
      await onboardingApi.verify(provider, onboardingData.onboarding_token, {
        aws_account_number: formData.aws_account_number,
        aws_role_arn: verificationData.aws_role_arn,
        external_id: verificationData.external_id,
      })

      setStep('verify')
      setTimeout(() => {
        onSuccess?.()
        onClose()
        // Reset form
        setFormData({ account_name: '', account_identifier: '', contact_email: '', aws_account_number: '' })
        setStep('form')
        setOnboardingData(null)
      }, 2000)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Verification failed')
    } finally {
      setLoading(false)
    }
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full mx-4">
        <div className="flex items-center justify-between p-6 border-b border-gray-200">
          <h2 className="text-2xl font-bold text-gray-900">Onboard Cloud Account</h2>
          <button
            onClick={onClose}
            className="p-1 hover:bg-gray-100 rounded-lg"
          >
            <X className="w-6 h-6" />
          </button>
        </div>

        {step === 'form' && (
        <form onSubmit={handleInitiate} className="p-6 space-y-6">
          {error && (
            <div className="p-4 bg-red-50 border border-red-200 rounded-lg text-red-800">
              {error}
            </div>
          )}

          {/* Provider Selection */}
          <div>
            <label className="block text-sm font-medium text-gray-900 mb-3">
              Cloud Provider
            </label>
            <div className="grid grid-cols-3 gap-4">
              {(['aws', 'azure', 'gcp'] as const).map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => setProvider(p)}
                  className={`p-4 rounded-lg border-2 transition font-medium ${
                    provider === p
                      ? 'border-blue-500 bg-blue-50 text-blue-900'
                      : 'border-gray-200 hover:border-gray-300'
                  }`}
                >
                  {p.toUpperCase()}
                </button>
              ))}
            </div>
          </div>

          {/* Form Fields */}
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-900 mb-2">
                Account Name
              </label>
              <input
                type="text"
                name="account_name"
                value={formData.account_name}
                onChange={handleInputChange}
                placeholder="e.g., Production AWS Account"
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-900 mb-2">
                Account Identifier
              </label>
              <input
                type="text"
                name="account_identifier"
                value={formData.account_identifier}
                onChange={handleInputChange}
                placeholder="e.g., prod-aws-001"
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-900 mb-2">
                Contact Email
              </label>
              <input
                type="email"
                name="contact_email"
                value={formData.contact_email}
                onChange={handleInputChange}
                placeholder="admin@company.com"
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                required
              />
            </div>

            {provider === 'aws' && (
              <div>
                <label className="block text-sm font-medium text-gray-900 mb-2">
                  AWS Account Number
                </label>
                <input
                  type="text"
                  name="aws_account_number"
                  value={formData.aws_account_number}
                  onChange={handleInputChange}
                  placeholder="123456789012"
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  required
                />
              </div>
            )}
          </div>

          {/* Actions */}
          <div className="flex gap-3 justify-end pt-4 border-t border-gray-200">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-gray-700 hover:bg-gray-100 rounded-lg transition"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg disabled:opacity-50 transition"
            >
              {loading ? 'Initiating...' : 'Start Onboarding'}
            </button>
          </div>
        </form>
        )}

        {step === 'cf' && onboardingData && (
        <div className="p-6 space-y-6">
          {error && (
            <div className="p-4 bg-red-50 border border-red-200 rounded-lg text-red-800 flex items-start gap-3">
              <AlertCircle className="w-5 h-5 mt-0.5 flex-shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {isChecking && (
            <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg flex items-start gap-3">
              <Loader className="w-5 h-5 mt-0.5 text-blue-600 animate-spin flex-shrink-0" />
              <div>
                <p className="font-medium text-blue-900">Auto-discovering CloudFormation stack...</p>
                <p className="text-blue-800 text-sm mt-1">
                  {stackStatus?.message || 'Checking stack status every 10 seconds'}
                </p>
              </div>
            </div>
          )}

          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <h3 className="font-semibold text-blue-900 mb-2">Step 1: Create IAM Role in AWS</h3>
            <p className="text-blue-800 text-sm mb-4">
              Click the button below to open AWS CloudFormation and create the required IAM role.
            </p>
            <a
              href={onboardingData.cloudformation_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-block px-4 py-2 bg-orange-500 hover:bg-orange-600 text-white rounded-lg font-medium transition"
            >
              Open CloudFormation Template
            </a>
          </div>

          <div className="bg-green-50 border border-green-200 rounded-lg p-4">
            <h3 className="font-semibold text-green-900 mb-2">Step 2: Get Role ARN</h3>
            <p className="text-green-800 text-sm mb-4">
              After CloudFormation stack creation completes, copy the Role ARN from the Outputs section and paste it below.
            </p>
            <div>
              <label className="block text-sm font-medium text-gray-900 mb-2">
                Role ARN
              </label>
              <input
                type="text"
                value={verificationData.aws_role_arn}
                onChange={(e) => setVerificationData({ ...verificationData, aws_role_arn: e.target.value })}
                placeholder="arn:aws:iam::123456789012:role/OnboardingServiceRole"
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                required
              />
            </div>
          </div>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-900 mb-2">
                External ID (pre-filled)
              </label>
              <input
                type="text"
                value={verificationData.external_id}
                readOnly
                className="w-full px-4 py-2 bg-gray-100 border border-gray-300 rounded-lg text-gray-600"
              />
            </div>
          </div>

          <div className="flex gap-3 justify-end pt-4 border-t border-gray-200">
            <button
              type="button"
              onClick={() => {
                setStep('form')
                setOnboardingData(null)
                setError(null)
              }}
              className="px-4 py-2 text-gray-700 hover:bg-gray-100 rounded-lg transition"
            >
              Back
            </button>
            <button
              onClick={handleVerify}
              disabled={loading || !verificationData.aws_role_arn}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg disabled:opacity-50 transition"
            >
              {loading ? 'Verifying...' : 'Verify Account'}
            </button>
          </div>
        </div>
        )}

        {step === 'verify' && (
        <div className="p-6 text-center space-y-4">
          <CheckCircle className="w-16 h-16 text-green-500 mx-auto" />
          <h3 className="text-2xl font-bold text-gray-900">Account Verified!</h3>
          <p className="text-gray-600">Your cloud account has been successfully onboarded and verified.</p>
          <p className="text-sm text-gray-500">Discovering resources... (redirecting soon)</p>
        </div>
        )}
      </div>
    </div>
  )
}
