/**
 * Resource Icons Utility
 *
 * Maps resource types to appropriate Lucide icons and colors
 * for visual consistency across the application.
 */

import {
  Server,        // Compute instances (EC2, VMs)
  Database,      // RDS/Databases
  HardDrive,     // S3/Storage
  Network,       // VPC/Network
  Shield,        // Security Groups
  Scale,         // Load Balancers
  Zap,          // Lambda/Serverless
  Container,     // ECS/Container clusters
  Lock,          // IAM Roles
  User,          // IAM Users
  Cloud,         // Generic cloud resource
  Boxes,         // Block storage
  Key,           // Keys/Secrets
  type LucideIcon,
} from 'lucide-react';

/**
 * Icon mapping for different resource types
 */
export const RESOURCE_ICONS: Record<string, LucideIcon> = {
  // Compute
  'compute_instance': Server,
  'ec2_instance': Server,
  'virtual_machine': Server,

  // Storage
  's3_bucket': HardDrive,
  'object_storage': HardDrive,
  'block_storage': Boxes,
  'storage_account': HardDrive,

  // Database
  'rds_database': Database,
  'database': Database,

  // Network
  'vpc': Network,
  'virtual_network': Network,
  'security_group': Shield,
  'load_balancer': Scale,

  // Serverless
  'lambda_function': Zap,
  'serverless_function': Zap,

  // Containers
  'container_cluster': Container,
  'ecs_cluster': Container,

  // Identity & Access
  'iam_role': Lock,
  'identity_role': Lock,
  'iam_user': User,
  'identity_user': User,
  'service_principal': Key,
};

/**
 * Color mapping for resource types
 * Using Tailwind CSS color classes
 */
export const RESOURCE_COLORS: Record<string, string> = {
  // Compute - Blue
  'compute_instance': 'text-blue-500',
  'ec2_instance': 'text-blue-500',
  'virtual_machine': 'text-blue-500',

  // Storage - Green
  's3_bucket': 'text-green-500',
  'object_storage': 'text-green-500',
  'block_storage': 'text-green-600',
  'storage_account': 'text-green-500',

  // Database - Purple
  'rds_database': 'text-purple-500',
  'database': 'text-purple-500',

  // Network - Cyan
  'vpc': 'text-cyan-500',
  'virtual_network': 'text-cyan-500',
  'security_group': 'text-red-500',
  'load_balancer': 'text-yellow-500',

  // Serverless - Orange
  'lambda_function': 'text-orange-500',
  'serverless_function': 'text-orange-500',

  // Containers - Indigo
  'container_cluster': 'text-indigo-500',
  'ecs_cluster': 'text-indigo-500',

  // Identity - Pink/Red
  'iam_role': 'text-pink-500',
  'identity_role': 'text-pink-500',
  'iam_user': 'text-rose-500',
  'identity_user': 'text-rose-500',
  'service_principal': 'text-amber-500',
};

/**
 * Background color mapping for badges
 */
export const RESOURCE_BG_COLORS: Record<string, string> = {
  'compute_instance': 'bg-blue-100 text-blue-800',
  'ec2_instance': 'bg-blue-100 text-blue-800',
  's3_bucket': 'bg-green-100 text-green-800',
  'object_storage': 'bg-green-100 text-green-800',
  'rds_database': 'bg-purple-100 text-purple-800',
  'database': 'bg-purple-100 text-purple-800',
  'vpc': 'bg-cyan-100 text-cyan-800',
  'virtual_network': 'bg-cyan-100 text-cyan-800',
  'security_group': 'bg-red-100 text-red-800',
  'load_balancer': 'bg-yellow-100 text-yellow-800',
  'lambda_function': 'bg-orange-100 text-orange-800',
  'serverless_function': 'bg-orange-100 text-orange-800',
  'container_cluster': 'bg-indigo-100 text-indigo-800',
  'iam_role': 'bg-pink-100 text-pink-800',
  'identity_role': 'bg-pink-100 text-pink-800',
};

/**
 * Get icon component for a resource type
 * Falls back to generic Cloud icon if not found
 */
export const getResourceIcon = (resourceType: string): LucideIcon => {
  return RESOURCE_ICONS[resourceType] || Cloud;
};

/**
 * Get color class for a resource type
 * Falls back to gray if not found
 */
export const getResourceColor = (resourceType: string): string => {
  return RESOURCE_COLORS[resourceType] || 'text-gray-500';
};

/**
 * Get background color class for badge
 * Falls back to gray background if not found
 */
export const getResourceBgColor = (resourceType: string): string => {
  return RESOURCE_BG_COLORS[resourceType] || 'bg-gray-100 text-gray-800';
};

/**
 * Provider-specific colors
 */
export const PROVIDER_COLORS: Record<string, string> = {
  'aws': 'text-orange-500',
  'azure': 'text-blue-600',
  'gcp': 'text-red-500',
};

/**
 * State colors for resource states
 */
export const STATE_COLORS: Record<string, string> = {
  'running': 'bg-green-100 text-green-800',
  'active': 'bg-green-100 text-green-800',
  'stopped': 'bg-gray-100 text-gray-800',
  'pending': 'bg-yellow-100 text-yellow-800',
  'stopping': 'bg-yellow-100 text-yellow-800',
  'terminated': 'bg-red-100 text-red-800',
  'failed': 'bg-red-100 text-red-800',
  'unknown': 'bg-gray-100 text-gray-800',
};

/**
 * Get state color class
 */
export const getStateColor = (state: string): string => {
  return STATE_COLORS[state.toLowerCase()] || 'bg-gray-100 text-gray-800';
};

/**
 * Format resource type for display
 * Converts snake_case to Title Case
 */
export const formatResourceType = (resourceType: string): string => {
  return resourceType
    .split('_')
    .map(word => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ');
};
