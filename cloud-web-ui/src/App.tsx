import { useState } from 'react'
import { Layout } from '@/components/Layout'
import { Dashboard } from '@/components/Dashboard'
import { AccountsList } from '@/components/AccountsList'
import { InventoryPage } from '@/components/InventoryPage'
import { OnboardingModal } from '@/components/OnboardingModal'

type Page = 'dashboard' | 'accounts' | 'inventory'

function App() {
  const [currentPage, setCurrentPage] = useState<Page>('dashboard')
  const [onboardingOpen, setOnboardingOpen] = useState(false)

  return (
    <Layout currentPage={currentPage} onNavigate={setCurrentPage} onOpenOnboarding={() => setOnboardingOpen(true)}>
      {currentPage === 'dashboard' && <Dashboard onNavigate={setCurrentPage} onOpenOnboarding={() => setOnboardingOpen(true)} />}
      {currentPage === 'accounts' && <AccountsList onNavigate={setCurrentPage} onOpenOnboarding={() => setOnboardingOpen(true)} />}
      {currentPage === 'inventory' && <InventoryPage />}
      <OnboardingModal isOpen={onboardingOpen} onClose={() => setOnboardingOpen(false)} />
    </Layout>
  )
}

export default App
