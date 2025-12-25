/**
 * Recent Activity Component
 *
 * Displays a timeline of recent account and resource activities.
 */

import React from 'react';
import {
  CheckCircle,
  AlertCircle,
  Clock,
  Cloud,
  UserPlus,
  RefreshCw,
  Activity
} from 'lucide-react';
import { ProviderBadge } from './ProviderLogo';

export interface ActivityItem {
  id: string;
  type: 'account_added' | 'account_verified' | 'sync_completed' | 'sync_failed' | 'resource_discovered' | 'account_removed';
  title: string;
  description: string;
  timestamp: string | Date;
  provider?: 'aws' | 'azure' | 'gcp';
  status?: 'success' | 'warning' | 'error' | 'info';
}

interface RecentActivityProps {
  activities: ActivityItem[];
  maxItems?: number;
  loading?: boolean;
}

const activityIcons = {
  account_added: UserPlus,
  account_verified: CheckCircle,
  sync_completed: RefreshCw,
  sync_failed: AlertCircle,
  resource_discovered: Cloud,
  account_removed: AlertCircle,
};

const activityColors = {
  success: 'text-green-600 bg-green-100',
  warning: 'text-yellow-600 bg-yellow-100',
  error: 'text-red-600 bg-red-100',
  info: 'text-blue-600 bg-blue-100',
};

const getActivityStatus = (type: ActivityItem['type']): ActivityItem['status'] => {
  switch (type) {
    case 'account_verified':
    case 'sync_completed':
    case 'resource_discovered':
      return 'success';
    case 'sync_failed':
    case 'account_removed':
      return 'error';
    case 'account_added':
      return 'info';
    default:
      return 'info';
  }
};

const formatTimestamp = (timestamp: string | Date): string => {
  const date = typeof timestamp === 'string' ? new Date(timestamp) : timestamp;
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  const diffHours = Math.floor(diffMs / 3600000);
  const diffDays = Math.floor(diffMs / 86400000);

  if (diffMins < 1) return 'Just now';
  if (diffMins < 60) return `${diffMins}m ago`;
  if (diffHours < 24) return `${diffHours}h ago`;
  if (diffDays < 7) return `${diffDays}d ago`;
  return date.toLocaleDateString();
};

export const RecentActivity: React.FC<RecentActivityProps> = ({
  activities,
  maxItems = 10,
  loading = false,
}) => {
  const displayedActivities = activities.slice(0, maxItems);

  if (loading) {
    return (
      <div className="bg-white rounded-lg shadow p-6">
        <div className="flex items-center gap-2 mb-4">
          <Activity className="text-gray-600" size={20} />
          <h2 className="text-lg font-semibold text-gray-900">Recent Activity</h2>
        </div>
        <div className="space-y-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="flex gap-4 animate-pulse">
              <div className="w-10 h-10 bg-gray-200 rounded-full"></div>
              <div className="flex-1 space-y-2">
                <div className="h-4 bg-gray-200 rounded w-3/4"></div>
                <div className="h-3 bg-gray-200 rounded w-1/2"></div>
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (activities.length === 0) {
    return (
      <div className="bg-white rounded-lg shadow p-6">
        <div className="flex items-center gap-2 mb-4">
          <Activity className="text-gray-600" size={20} />
          <h2 className="text-lg font-semibold text-gray-900">Recent Activity</h2>
        </div>
        <div className="text-center py-8">
          <Clock className="text-gray-400 mx-auto mb-2" size={32} />
          <p className="text-gray-500 text-sm">No recent activity</p>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <div className="flex items-center gap-2 mb-4">
        <Activity className="text-gray-600" size={20} />
        <h2 className="text-lg font-semibold text-gray-900">Recent Activity</h2>
      </div>

      <div className="space-y-4">
        {displayedActivities.map((activity, index) => {
          const Icon = activityIcons[activity.type] || Cloud;
          const status = activity.status || getActivityStatus(activity.type);
          const colorClass = activityColors[status];

          return (
            <div
              key={activity.id}
              className={`flex gap-4 pb-4 ${
                index < displayedActivities.length - 1 ? 'border-b border-gray-100' : ''
              }`}
            >
              <div className={`w-10 h-10 rounded-full ${colorClass} flex items-center justify-center flex-shrink-0`}>
                <Icon size={18} />
              </div>

              <div className="flex-1 min-w-0">
                <div className="flex items-start justify-between gap-2 mb-1">
                  <p className="font-medium text-gray-900 text-sm">{activity.title}</p>
                  <span className="text-xs text-gray-500 whitespace-nowrap">
                    {formatTimestamp(activity.timestamp)}
                  </span>
                </div>

                <p className="text-sm text-gray-600 mb-2">{activity.description}</p>

                {activity.provider && (
                  <ProviderBadge provider={activity.provider} size="sm" />
                )}
              </div>
            </div>
          );
        })}
      </div>

      {activities.length > maxItems && (
        <div className="mt-4 pt-4 border-t border-gray-200 text-center">
          <button className="text-sm text-blue-600 hover:text-blue-800 font-medium">
            View all activity ({activities.length})
          </button>
        </div>
      )}
    </div>
  );
};
