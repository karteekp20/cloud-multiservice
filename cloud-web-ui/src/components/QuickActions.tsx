/**
 * Quick Actions Component
 *
 * Provides quick access to common actions from the dashboard.
 */

import React from 'react';
import { Plus, RefreshCw, Settings, FileText, Users, Cloud } from 'lucide-react';

interface QuickAction {
  id: string;
  label: string;
  description: string;
  icon: React.ComponentType<{ size?: number; className?: string }>;
  color: string;
  onClick?: () => void;
}

const defaultActions: QuickAction[] = [
  {
    id: 'add-account',
    label: 'Add Account',
    description: 'Onboard a new cloud account',
    icon: Plus,
    color: 'bg-blue-50 hover:bg-blue-100 border-blue-200',
  },
  {
    id: 'sync-resources',
    label: 'Sync Resources',
    description: 'Refresh inventory data',
    icon: RefreshCw,
    color: 'bg-green-50 hover:bg-green-100 border-green-200',
  },
  {
    id: 'view-inventory',
    label: 'View Inventory',
    description: 'Browse all resources',
    icon: Cloud,
    color: 'bg-purple-50 hover:bg-purple-100 border-purple-200',
  },
  {
    id: 'manage-users',
    label: 'Manage Users',
    description: 'User access control',
    icon: Users,
    color: 'bg-orange-50 hover:bg-orange-100 border-orange-200',
  },
  {
    id: 'reports',
    label: 'Reports',
    description: 'Generate compliance reports',
    icon: FileText,
    color: 'bg-cyan-50 hover:bg-cyan-100 border-cyan-200',
  },
  {
    id: 'settings',
    label: 'Settings',
    description: 'Configure preferences',
    icon: Settings,
    color: 'bg-gray-50 hover:bg-gray-100 border-gray-300',
  },
];

interface QuickActionsProps {
  actions?: QuickAction[];
  onActionClick?: (actionId: string) => void;
  onNavigate?: (page: 'dashboard' | 'accounts' | 'inventory') => void;
  onOpenOnboarding?: () => void;
}

export const QuickActions: React.FC<QuickActionsProps> = ({
  actions = defaultActions,
  onActionClick,
  onNavigate,
  onOpenOnboarding,
}) => {
  const handleActionClick = (action: QuickAction) => {
    // Handle navigation based on action ID
    switch (action.id) {
      case 'add-account':
        if (onOpenOnboarding) {
          onOpenOnboarding();
        }
        break;
      case 'sync-resources':
        // Navigate to accounts page where sync can be triggered
        if (onNavigate) {
          onNavigate('accounts');
        }
        break;
      case 'view-inventory':
        if (onNavigate) {
          onNavigate('inventory');
        }
        break;
      case 'manage-users':
        // Placeholder - implement when users page is ready
        console.log('Manage users - coming soon');
        break;
      case 'reports':
        // Placeholder - implement when reports page is ready
        console.log('Reports - coming soon');
        break;
      case 'settings':
        // Placeholder - implement when settings page is ready
        console.log('Settings - coming soon');
        break;
      default:
        break;
    }

    // Call custom onClick if provided
    if (action.onClick) {
      action.onClick();
    }

    // Call parent callback if provided
    if (onActionClick) {
      onActionClick(action.id);
    }
  };

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-gray-900">Quick Actions</h2>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
        {actions.map((action) => {
          const Icon = action.icon;
          return (
            <button
              key={action.id}
              onClick={() => handleActionClick(action)}
              className={`${action.color} p-4 rounded-lg border transition-all hover:shadow-md text-left`}
            >
              <div className="flex items-start gap-3">
                <Icon size={20} className="flex-shrink-0 mt-0.5 text-gray-700" />
                <div className="min-w-0">
                  <p className="font-medium text-sm text-gray-900 truncate">{action.label}</p>
                  <p className="text-xs text-gray-600 mt-0.5 line-clamp-1">
                    {action.description}
                  </p>
                </div>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
};
