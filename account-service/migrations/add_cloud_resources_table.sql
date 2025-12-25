-- Migration: Add cloud_resources table with JSONB
-- Description: Creates unified resource table to replace specialized tables
-- Date: 2025-12-25

-- ============================================================
-- Create cloud_resources table with JSONB storage
-- ============================================================

CREATE TABLE IF NOT EXISTS cloud_resources (
    id BIGSERIAL PRIMARY KEY,
    account_id INTEGER NOT NULL REFERENCES cloud_accounts(id) ON DELETE CASCADE,

    -- Provider information
    cloud_provider VARCHAR(20) NOT NULL CHECK (cloud_provider IN ('aws', 'azure', 'gcp')),
    resource_type VARCHAR(50) NOT NULL,

    -- Resource identification
    resource_id VARCHAR(255) NOT NULL,
    resource_name VARCHAR(255),
    resource_arn VARCHAR(500),

    -- Location
    region VARCHAR(50) NOT NULL,
    availability_zone VARCHAR(100),

    -- State
    state VARCHAR(50) NOT NULL,

    -- JSONB storage for all resource-specific data
    resource_config JSONB NOT NULL DEFAULT '{}'::jsonb,
    tags JSONB NOT NULL DEFAULT '{}'::jsonb,

    -- Timestamps
    discovered_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_synced_at TIMESTAMPTZ,

    -- Soft delete
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
    deleted_at TIMESTAMPTZ,

    -- Cost tracking
    estimated_monthly_cost NUMERIC(12, 2),

    -- Compliance
    compliance_status VARCHAR(50)
);

-- ============================================================
-- Create indexes for performance
-- ============================================================

-- Unique constraint: one resource per account
CREATE UNIQUE INDEX IF NOT EXISTS idx_resource_unique
ON cloud_resources(account_id, cloud_provider, resource_id);

-- Composite indexes for common queries
CREATE INDEX IF NOT EXISTS idx_resource_account
ON cloud_resources(account_id);

CREATE INDEX IF NOT EXISTS idx_resource_account_type
ON cloud_resources(account_id, resource_type);

CREATE INDEX IF NOT EXISTS idx_resource_provider
ON cloud_resources(cloud_provider);

CREATE INDEX IF NOT EXISTS idx_resource_type
ON cloud_resources(resource_type);

CREATE INDEX IF NOT EXISTS idx_resource_provider_type
ON cloud_resources(cloud_provider, resource_type);

CREATE INDEX IF NOT EXISTS idx_resource_region
ON cloud_resources(region);

CREATE INDEX IF NOT EXISTS idx_resource_region_type
ON cloud_resources(region, resource_type);

CREATE INDEX IF NOT EXISTS idx_resource_state
ON cloud_resources(state);

CREATE INDEX IF NOT EXISTS idx_resource_state_type
ON cloud_resources(state, resource_type);

-- JSONB GIN indexes for fast JSON queries
CREATE INDEX IF NOT EXISTS idx_resource_config
ON cloud_resources USING GIN (resource_config);

CREATE INDEX IF NOT EXISTS idx_resource_tags
ON cloud_resources USING GIN (tags);

-- Soft delete index
CREATE INDEX IF NOT EXISTS idx_resource_deleted
ON cloud_resources(is_deleted, deleted_at);

-- ============================================================
-- Create backward compatibility views (optional)
-- Allows existing queries to continue working
-- ============================================================

-- S3 Buckets View
CREATE OR REPLACE VIEW s3_buckets_view AS
SELECT
    id,
    account_id as cloud_account_id,
    resource_id as bucket_name,
    region,
    (resource_config->>'creation_date')::timestamptz as creation_date,
    (resource_config->>'versioning_enabled')::boolean as versioning_enabled,
    (resource_config->>'encryption_enabled')::boolean as encryption_enabled,
    resource_config->>'encryption_algorithm' as encryption_algorithm,
    (resource_config->>'block_public_acls')::boolean as block_public_acls,
    (resource_config->>'block_public_policy')::boolean as block_public_policy,
    tags as resource_metadata,
    discovered_at,
    last_synced_at as last_updated
FROM cloud_resources
WHERE resource_type IN ('s3_bucket', 'object_storage')
  AND is_deleted = FALSE;

-- EC2 Instances View
CREATE OR REPLACE VIEW ec2_instances_view AS
SELECT
    id,
    account_id as cloud_account_id,
    resource_id as instance_id,
    resource_name as instance_name,
    resource_config->>'instance_type' as instance_type,
    state,
    region,
    availability_zone,
    resource_config->>'private_ip' as private_ip,
    resource_config->>'public_ip' as public_ip,
    resource_config->>'vpc_id' as vpc_id,
    resource_config->'security_groups' as security_groups,
    (resource_config->>'launch_time')::timestamptz as launch_time,
    tags as resource_metadata,
    discovered_at,
    last_synced_at as last_updated
FROM cloud_resources
WHERE resource_type = 'compute_instance'
  AND cloud_provider = 'aws'
  AND is_deleted = FALSE;

-- VPCs View
CREATE OR REPLACE VIEW vpcs_view AS
SELECT
    id,
    account_id as cloud_account_id,
    resource_id as vpc_id,
    state,
    resource_config->>'cidr_block' as cidr_block,
    region,
    (resource_config->>'dns_hostnames_enabled')::boolean as dns_hostnames_enabled,
    (resource_config->>'dns_support_enabled')::boolean as dns_support_enabled,
    (resource_config->>'flow_logs_enabled')::boolean as flow_logs_enabled,
    tags as resource_metadata,
    discovered_at,
    last_synced_at as last_updated
FROM cloud_resources
WHERE resource_type IN ('vpc', 'virtual_network')
  AND is_deleted = FALSE;

-- RDS Instances View
CREATE OR REPLACE VIEW rds_instances_view AS
SELECT
    id,
    account_id as cloud_account_id,
    resource_id as db_instance_identifier,
    resource_config->>'engine' as engine,
    resource_config->>'engine_version' as engine_version,
    resource_config->>'db_instance_class' as db_instance_class,
    state,
    region,
    availability_zone,
    (resource_config->>'encryption_enabled')::boolean as encryption_enabled,
    (resource_config->>'publicly_accessible')::boolean as publicly_accessible,
    resource_config->>'endpoint_address' as endpoint_address,
    (resource_config->>'endpoint_port')::integer as endpoint_port,
    tags as resource_metadata,
    discovered_at,
    last_synced_at as last_updated
FROM cloud_resources
WHERE resource_type IN ('rds_database', 'database')
  AND cloud_provider = 'aws'
  AND is_deleted = FALSE;

-- ============================================================
-- Example queries using JSONB
-- ============================================================

-- Find unencrypted S3 buckets
-- SELECT * FROM cloud_resources
-- WHERE resource_type = 's3_bucket'
--   AND resource_config->>'encryption_enabled' = 'false';

-- Find EC2 instances with specific security group
-- SELECT * FROM cloud_resources
-- WHERE resource_type = 'compute_instance'
--   AND resource_config->'security_groups' @> '["sg-12345"]'::jsonb;

-- Find publicly accessible RDS databases
-- SELECT * FROM cloud_resources
-- WHERE resource_type = 'rds_database'
--   AND resource_config->>'publicly_accessible' = 'true';

-- Find all production resources
-- SELECT * FROM cloud_resources
-- WHERE tags @> '{"Environment": "production"}'::jsonb;

-- Count resources by type and provider
-- SELECT cloud_provider, resource_type, COUNT(*)
-- FROM cloud_resources
-- WHERE is_deleted = FALSE
-- GROUP BY cloud_provider, resource_type
-- ORDER BY cloud_provider, COUNT(*) DESC;

COMMENT ON TABLE cloud_resources IS 'Unified cloud resource inventory with JSONB storage for all providers';
COMMENT ON COLUMN cloud_resources.resource_config IS 'Resource-specific configuration as JSONB - stores all provider-specific fields';
COMMENT ON COLUMN cloud_resources.tags IS 'Resource tags as JSONB for fast tag-based queries';
COMMENT ON INDEX idx_resource_config IS 'GIN index for fast JSON queries on resource configuration';
COMMENT ON INDEX idx_resource_tags IS 'GIN index for fast tag-based filtering';
