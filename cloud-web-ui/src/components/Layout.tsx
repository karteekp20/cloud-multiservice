import { ReactNode } from 'react'
import { Cloud, Menu, X } from 'lucide-react'
import { useState } from 'react'

interface LayoutProps {
  children: ReactNode
  currentPage: 'dashboard' | 'accounts' | 'inventory'
  onNavigate: (page: 'dashboard' | 'accounts' | 'inventory') => void
  onOpenOnboarding: () => void
}

export function Layout({ children, currentPage, onNavigate, onOpenOnboarding }: LayoutProps) {
  const [sidebarOpen, setSidebarOpen] = useState(true)

  return (
    <div className="flex h-screen bg-gray-50">
      {/* Sidebar */}
      <aside
        className={`${
          sidebarOpen ? 'w-64' : 'w-20'
        } bg-gray-900 text-white transition-all duration-300 flex flex-col`}
      >
        {/* Logo */}
        <div className="flex items-center justify-between p-4 border-b border-gray-800">
          {sidebarOpen && (
            <div className="flex items-center gap-2">
              <Cloud className="w-6 h-6 text-blue-400" />
              <span className="font-bold text-lg">CloudAcct</span>
            </div>
          )}
          <button
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="p-1 hover:bg-gray-800 rounded"
          >
            {sidebarOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 p-4 space-y-2">
          <button
            onClick={() => onNavigate('dashboard')}
            className={`flex items-center gap-3 p-3 rounded-lg transition w-full ${
              currentPage === 'dashboard' ? 'bg-gray-800' : 'hover:bg-gray-800'
            }`}
          >
            <span className="text-lg">📊</span>
            {sidebarOpen && <span>Dashboard</span>}
          </button>
          <button
            onClick={() => onNavigate('accounts')}
            className={`flex items-center gap-3 p-3 rounded-lg transition w-full ${
              currentPage === 'accounts' ? 'bg-gray-800' : 'hover:bg-gray-800'
            }`}
          >
            <span className="text-lg">🏢</span>
            {sidebarOpen && <span>Accounts</span>}
          </button>
          <button
            onClick={() => onNavigate('inventory')}
            className={`flex items-center gap-3 p-3 rounded-lg transition w-full ${
              currentPage === 'inventory' ? 'bg-gray-800' : 'hover:bg-gray-800'
            }`}
          >
            <span className="text-lg">📦</span>
            {sidebarOpen && <span>Inventory</span>}
          </button>
          <button
            onClick={onOpenOnboarding}
            className="flex items-center gap-3 p-3 rounded-lg hover:bg-gray-800 transition w-full"
          >
            <span className="text-lg">🚀</span>
            {sidebarOpen && <span>Onboarding</span>}
          </button>
          <button
            className="flex items-center gap-3 p-3 rounded-lg hover:bg-gray-800 transition w-full opacity-50 cursor-not-allowed"
          >
            <span className="text-lg">🔧</span>
            {sidebarOpen && <span>Settings</span>}
          </button>
        </nav>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col overflow-hidden">
        {/* Header */}
        <header className="bg-white border-b border-gray-200 px-6 py-4 flex items-center justify-between">
          <h1 className="text-2xl font-bold text-gray-900">Cloud Account Service</h1>
          <div className="flex items-center gap-4">
            <button className="p-2 hover:bg-gray-100 rounded-lg">🔔</button>
            <button className="p-2 hover:bg-gray-100 rounded-lg">👤</button>
          </div>
        </header>

        {/* Content */}
        <div className="flex-1 overflow-auto">{children}</div>
      </main>
    </div>
  )
}
