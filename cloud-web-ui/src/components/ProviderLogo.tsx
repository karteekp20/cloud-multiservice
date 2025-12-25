/**
 * Provider Logo Component
 *
 * Displays cloud provider logos with consistent styling.
 * Uses Lucide icons as simplified provider representations.
 */

import React from 'react';
import { Cloud, CloudCog, Database } from 'lucide-react';
import { PROVIDER_COLORS } from '../utils/resourceIcons';

export type ProviderType = 'aws' | 'azure' | 'gcp';

interface ProviderLogoProps {
  provider: ProviderType;
  size?: 'sm' | 'md' | 'lg' | 'xl';
  showName?: boolean;
  className?: string;
}

const sizeMap = {
  sm: 16,
  md: 20,
  lg: 24,
  xl: 32,
};

const textSizeMap = {
  sm: 'text-xs',
  md: 'text-sm',
  lg: 'text-base',
  xl: 'text-lg',
};

const providerNames: Record<ProviderType, string> = {
  aws: 'AWS',
  azure: 'Azure',
  gcp: 'GCP',
};

const providerIcons: Record<ProviderType, React.ComponentType<{ size?: number }>> = {
  aws: CloudCog,      // AWS - orange
  azure: Cloud,       // Azure - blue
  gcp: Database,      // GCP - red (using Database as a distinctive icon)
};

export const ProviderLogo: React.FC<ProviderLogoProps> = ({
  provider,
  size = 'md',
  showName = false,
  className = '',
}) => {
  const Icon = providerIcons[provider];
  const iconSize = sizeMap[size];
  const textSize = textSizeMap[size];
  const colorClass = PROVIDER_COLORS[provider] || 'text-gray-500';

  if (showName) {
    return (
      <div className={`inline-flex items-center gap-1.5 ${className}`}>
        <Icon size={iconSize} className={colorClass} />
        <span className={`font-medium ${textSize} ${colorClass}`}>
          {providerNames[provider]}
        </span>
      </div>
    );
  }

  return <Icon size={iconSize} className={`${colorClass} ${className}`} />;
};

/**
 * Provider Badge - Combines logo with styled badge background
 */
interface ProviderBadgeProps {
  provider: ProviderType;
  size?: 'sm' | 'md' | 'lg';
  className?: string;
}

const badgeSizeClasses = {
  sm: 'px-2 py-0.5 text-xs gap-1',
  md: 'px-2.5 py-1 text-sm gap-1.5',
  lg: 'px-3 py-1.5 text-base gap-2',
};

const providerBgColors: Record<ProviderType, string> = {
  aws: 'bg-orange-100 text-orange-800',
  azure: 'bg-blue-100 text-blue-800',
  gcp: 'bg-red-100 text-red-800',
};

export const ProviderBadge: React.FC<ProviderBadgeProps> = ({
  provider,
  size = 'md',
  className = '',
}) => {
  const Icon = providerIcons[provider];
  const iconSize = sizeMap[size];
  const sizeClass = badgeSizeClasses[size];
  const bgColor = providerBgColors[provider];

  return (
    <span
      className={`inline-flex items-center font-medium rounded-full ${sizeClass} ${bgColor} ${className}`}
    >
      <Icon size={iconSize} />
      <span>{providerNames[provider]}</span>
    </span>
  );
};
