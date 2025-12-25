/**
 * Enhanced Stats Card Component
 *
 * Beautiful, reusable stat card with icons, trends, and visual styling.
 */

import React from 'react';
import { type LucideIcon, TrendingUp, TrendingDown, Minus } from 'lucide-react';

export interface StatsCardProps {
  title: string;
  value: string | number;
  icon: LucideIcon;
  trend?: {
    value: number;
    label: string;
  };
  color?: 'blue' | 'green' | 'orange' | 'purple' | 'red' | 'cyan';
  loading?: boolean;
}

const colorClasses = {
  blue: {
    bg: 'from-blue-50 to-blue-100',
    border: 'border-blue-200',
    icon: 'text-blue-600',
    value: 'text-blue-700',
  },
  green: {
    bg: 'from-green-50 to-green-100',
    border: 'border-green-200',
    icon: 'text-green-600',
    value: 'text-green-700',
  },
  orange: {
    bg: 'from-orange-50 to-orange-100',
    border: 'border-orange-200',
    icon: 'text-orange-600',
    value: 'text-orange-700',
  },
  purple: {
    bg: 'from-purple-50 to-purple-100',
    border: 'border-purple-200',
    icon: 'text-purple-600',
    value: 'text-purple-700',
  },
  red: {
    bg: 'from-red-50 to-red-100',
    border: 'border-red-200',
    icon: 'text-red-600',
    value: 'text-red-700',
  },
  cyan: {
    bg: 'from-cyan-50 to-cyan-100',
    border: 'border-cyan-200',
    icon: 'text-cyan-600',
    value: 'text-cyan-700',
  },
};

export const StatsCard: React.FC<StatsCardProps> = ({
  title,
  value,
  icon: Icon,
  trend,
  color = 'blue',
  loading = false,
}) => {
  const colors = colorClasses[color];

  const getTrendIcon = () => {
    if (!trend) return null;
    if (trend.value > 0) return <TrendingUp className="text-green-600" size={16} />;
    if (trend.value < 0) return <TrendingDown className="text-red-600" size={16} />;
    return <Minus className="text-gray-400" size={16} />;
  };

  const getTrendColor = () => {
    if (!trend) return '';
    if (trend.value > 0) return 'text-green-600';
    if (trend.value < 0) return 'text-red-600';
    return 'text-gray-500';
  };

  if (loading) {
    return (
      <div className={`bg-gradient-to-br ${colors.bg} border ${colors.border} rounded-lg p-6 animate-pulse`}>
        <div className="flex items-center justify-between mb-3">
          <div className="h-4 bg-gray-300 rounded w-24"></div>
          <div className="h-8 w-8 bg-gray-300 rounded-lg"></div>
        </div>
        <div className="h-8 bg-gray-300 rounded w-16 mb-2"></div>
      </div>
    );
  }

  return (
    <div className={`bg-gradient-to-br ${colors.bg} border ${colors.border} rounded-lg p-6 transition-all hover:shadow-md`}>
      <div className="flex items-center justify-between mb-3">
        <p className="text-sm font-medium text-gray-600">{title}</p>
        <div className={`p-2 rounded-lg bg-white shadow-sm ${colors.icon}`}>
          <Icon size={20} />
        </div>
      </div>

      <div className="flex items-end justify-between">
        <div>
          <p className={`text-3xl font-bold ${colors.value}`}>{value}</p>
          {trend && (
            <div className="flex items-center gap-1 mt-2">
              {getTrendIcon()}
              <span className={`text-xs font-medium ${getTrendColor()}`}>
                {Math.abs(trend.value)}% {trend.label}
              </span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
