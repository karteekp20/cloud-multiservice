/**
 * Enhanced Badge Component
 *
 * A reusable badge component with icon support for resource types,
 * states, and custom content.
 */

import React from 'react';
import { type LucideIcon } from 'lucide-react';
import {
  getResourceIcon,
  getResourceBgColor,
  getStateColor,
  formatResourceType,
} from '../utils/resourceIcons';

export type BadgeVariant = 'resource' | 'state' | 'custom';
export type BadgeSize = 'sm' | 'md' | 'lg';

interface BaseBadgeProps {
  size?: BadgeSize;
  className?: string;
}

interface ResourceBadgeProps extends BaseBadgeProps {
  variant: 'resource';
  resourceType: string;
  showIcon?: boolean;
  showText?: boolean;
}

interface StateBadgeProps extends BaseBadgeProps {
  variant: 'state';
  state: string;
  showIcon?: boolean;
}

interface CustomBadgeProps extends BaseBadgeProps {
  variant: 'custom';
  text: string;
  icon?: LucideIcon;
  colorClass?: string;
}

type BadgeProps = ResourceBadgeProps | StateBadgeProps | CustomBadgeProps;

const sizeClasses: Record<BadgeSize, string> = {
  sm: 'px-2 py-0.5 text-xs gap-1',
  md: 'px-2.5 py-1 text-sm gap-1.5',
  lg: 'px-3 py-1.5 text-base gap-2',
};

const iconSizes: Record<BadgeSize, number> = {
  sm: 12,
  md: 14,
  lg: 16,
};

export const Badge: React.FC<BadgeProps> = (props) => {
  const { size = 'md', className = '' } = props;

  const sizeClass = sizeClasses[size];
  const iconSize = iconSizes[size];

  // Resource Badge
  if (props.variant === 'resource') {
    const { resourceType, showIcon = true, showText = true } = props;
    const Icon = getResourceIcon(resourceType);
    const colorClass = getResourceBgColor(resourceType);
    const displayText = formatResourceType(resourceType);

    return (
      <span
        className={`inline-flex items-center font-medium rounded-full ${sizeClass} ${colorClass} ${className}`}
      >
        {showIcon && <Icon size={iconSize} />}
        {showText && <span>{displayText}</span>}
      </span>
    );
  }

  // State Badge
  if (props.variant === 'state') {
    const { state, showIcon = true } = props;
    const colorClass = getStateColor(state);
    const displayText = state.charAt(0).toUpperCase() + state.slice(1);

    // State indicator dot
    const StateIndicator = () => (
      <span className="w-1.5 h-1.5 rounded-full bg-current" />
    );

    return (
      <span
        className={`inline-flex items-center font-medium rounded-full ${sizeClass} ${colorClass} ${className}`}
      >
        {showIcon && <StateIndicator />}
        <span>{displayText}</span>
      </span>
    );
  }

  // Custom Badge
  const { text, icon: Icon, colorClass = 'bg-gray-100 text-gray-800' } = props;

  return (
    <span
      className={`inline-flex items-center font-medium rounded-full ${sizeClass} ${colorClass} ${className}`}
    >
      {Icon && <Icon size={iconSize} />}
      <span>{text}</span>
    </span>
  );
};

/**
 * Convenience wrapper for resource type badges
 */
export const ResourceBadge: React.FC<Omit<ResourceBadgeProps, 'variant'>> = (props) => (
  <Badge variant="resource" {...props} />
);

/**
 * Convenience wrapper for state badges
 */
export const StateBadge: React.FC<Omit<StateBadgeProps, 'variant'>> = (props) => (
  <Badge variant="state" {...props} />
);

/**
 * Convenience wrapper for custom badges
 */
export const CustomBadge: React.FC<Omit<CustomBadgeProps, 'variant'>> = (props) => (
  <Badge variant="custom" {...props} />
);
