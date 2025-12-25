/**
 * Resource Health Overview Component
 *
 * Displays health status and distribution of cloud resources.
 */

import React from 'react';
import { Activity, AlertTriangle, CheckCircle, XCircle, Clock } from 'lucide-react';

export interface ResourceHealth {
  total: number;
  healthy: number;
  warning: number;
  critical: number;
  unknown: number;
}

interface ResourceHealthOverviewProps {
  health: ResourceHealth;
  loading?: boolean;
}

export const ResourceHealthOverview: React.FC<ResourceHealthOverviewProps> = ({
  health,
  loading = false,
}) => {
  const healthPercentage = health.total > 0 ? Math.round((health.healthy / health.total) * 100) : 0;
  const warningPercentage = health.total > 0 ? Math.round((health.warning / health.total) * 100) : 0;
  const criticalPercentage = health.total > 0 ? Math.round((health.critical / health.total) * 100) : 0;

  const getHealthColor = () => {
    if (healthPercentage >= 90) return 'text-green-600';
    if (healthPercentage >= 70) return 'text-yellow-600';
    return 'text-red-600';
  };

  const getHealthStatus = () => {
    if (healthPercentage >= 90) return 'Excellent';
    if (healthPercentage >= 70) return 'Good';
    if (healthPercentage >= 50) return 'Fair';
    return 'Poor';
  };

  if (loading) {
    return (
      <div className="bg-white rounded-lg shadow p-6 animate-pulse">
        <div className="flex items-center gap-2 mb-6">
          <div className="w-5 h-5 bg-gray-200 rounded"></div>
          <div className="h-5 bg-gray-200 rounded w-32"></div>
        </div>
        <div className="space-y-4">
          <div className="h-24 bg-gray-200 rounded"></div>
          <div className="h-4 bg-gray-200 rounded"></div>
          <div className="space-y-2">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-12 bg-gray-200 rounded"></div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (health.total === 0) {
    return (
      <div className="bg-white rounded-lg shadow p-6">
        <div className="flex items-center gap-2 mb-4">
          <Activity className="text-gray-600" size={20} />
          <h2 className="text-lg font-semibold text-gray-900">Resource Health</h2>
        </div>
        <div className="text-center py-8">
          <Activity className="text-gray-400 mx-auto mb-2" size={32} />
          <p className="text-gray-500 text-sm">No resources to monitor</p>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <div className="flex items-center gap-2 mb-6">
        <Activity className="text-gray-600" size={20} />
        <h2 className="text-lg font-semibold text-gray-900">Resource Health</h2>
      </div>

      {/* Overall Health Score */}
      <div className="bg-gradient-to-br from-gray-50 to-gray-100 rounded-lg p-6 mb-6 border border-gray-200">
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm font-medium text-gray-600">Overall Health</span>
          <span className={`text-sm font-semibold ${getHealthColor()}`}>
            {getHealthStatus()}
          </span>
        </div>
        <div className="flex items-end gap-3">
          <span className={`text-4xl font-bold ${getHealthColor()}`}>
            {healthPercentage}%
          </span>
          <span className="text-sm text-gray-500 mb-2">
            {health.healthy} of {health.total} healthy
          </span>
        </div>

        {/* Health Bar */}
        <div className="mt-4 h-2 bg-gray-200 rounded-full overflow-hidden flex">
          {health.healthy > 0 && (
            <div
              className="bg-green-500"
              style={{ width: `${(health.healthy / health.total) * 100}%` }}
            />
          )}
          {health.warning > 0 && (
            <div
              className="bg-yellow-500"
              style={{ width: `${(health.warning / health.total) * 100}%` }}
            />
          )}
          {health.critical > 0 && (
            <div
              className="bg-red-500"
              style={{ width: `${(health.critical / health.total) * 100}%` }}
            />
          )}
          {health.unknown > 0 && (
            <div
              className="bg-gray-400"
              style={{ width: `${(health.unknown / health.total) * 100}%` }}
            />
          )}
        </div>
      </div>

      {/* Detailed Breakdown */}
      <div className="space-y-3">
        <div className="flex items-center justify-between p-3 bg-green-50 rounded-lg border border-green-200">
          <div className="flex items-center gap-3">
            <CheckCircle className="text-green-600" size={20} />
            <div>
              <p className="text-sm font-medium text-gray-900">Healthy</p>
              <p className="text-xs text-gray-600">Running smoothly</p>
            </div>
          </div>
          <div className="text-right">
            <p className="text-lg font-bold text-green-700">{health.healthy}</p>
            <p className="text-xs text-green-600">{healthPercentage}%</p>
          </div>
        </div>

        {health.warning > 0 && (
          <div className="flex items-center justify-between p-3 bg-yellow-50 rounded-lg border border-yellow-200">
            <div className="flex items-center gap-3">
              <AlertTriangle className="text-yellow-600" size={20} />
              <div>
                <p className="text-sm font-medium text-gray-900">Warning</p>
                <p className="text-xs text-gray-600">Needs attention</p>
              </div>
            </div>
            <div className="text-right">
              <p className="text-lg font-bold text-yellow-700">{health.warning}</p>
              <p className="text-xs text-yellow-600">{warningPercentage}%</p>
            </div>
          </div>
        )}

        {health.critical > 0 && (
          <div className="flex items-center justify-between p-3 bg-red-50 rounded-lg border border-red-200">
            <div className="flex items-center gap-3">
              <XCircle className="text-red-600" size={20} />
              <div>
                <p className="text-sm font-medium text-gray-900">Critical</p>
                <p className="text-xs text-gray-600">Immediate action required</p>
              </div>
            </div>
            <div className="text-right">
              <p className="text-lg font-bold text-red-700">{health.critical}</p>
              <p className="text-xs text-red-600">{criticalPercentage}%</p>
            </div>
          </div>
        )}

        {health.unknown > 0 && (
          <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg border border-gray-200">
            <div className="flex items-center gap-3">
              <Clock className="text-gray-600" size={20} />
              <div>
                <p className="text-sm font-medium text-gray-900">Unknown</p>
                <p className="text-xs text-gray-600">Status unavailable</p>
              </div>
            </div>
            <div className="text-right">
              <p className="text-lg font-bold text-gray-700">{health.unknown}</p>
              <p className="text-xs text-gray-600">
                {Math.round((health.unknown / health.total) * 100)}%
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
