-- Migration: Consolidate Resource Models and Add Performance Optimizations
-- This migration:
-- 1. Consolidates DiscoveredResource data into CloudResource
-- 2. Adds missing indexes for performance
-- 3. Creates materialized views for dashboards
-- 4. Adds foreign key cascades
-- 5. Creates partitions for large tables

-- ========================================
-- STEP 1: Migrate DiscoveredResource to CloudResource
-- ========================================

-- Copy data from discovered_resources to cloud_resources
INSERT INTO cloud_resources (
    account_id,
    cloud_provider,
    resource_type,
    resource_id,
    resource_name,
    resource_arn,
    region,
    availability_zone,
    state,
    resource_config,
    tags,
    discovered_at,
    last_synced_at,
    is_deleted
)
SELECT
    dr.cloud_account_id,
    dr.provider::text,
    dr.resource_type::text,
    dr.provider_resource_id,
    dr.resource_name,
    dr.provider_resource_id, -- Use as ARN equivalent
    COALESCE(dr.region, 'unknown'),
    dr.availability_zone,
    dr.state,
    dr.resource_metadata, -- Map metadata to config
    dr.tags,
    dr.discovered_at,
    dr.last_synced_at,
    NOT dr.is_running -- Map is_running to is_deleted (inverted)
FROM discovered_resources dr
WHERE NOT EXISTS (
    SELECT 1 FROM cloud_resources cr
    WHERE cr.account_id = dr.cloud_account_id
    AND cr.resource_id = dr.provider_resource_id
)
ON CONFLICT (account_id, cloud_provider, resource_id) DO NOTHING;

-- Drop discovered_resources table after migration
-- DROP TABLE discovered_resources CASCADE;

-- ========================================
-- STEP 2: Add Missing Indexes
-- ========================================

-- Composite index for common filtering queries
CREATE INDEX IF NOT EXISTS idx_cloud_resources_account_type_state
ON cloud_resources(account_id, resource_type, state)
WHERE is_deleted = FALSE;

-- Index for region-based queries
CREATE INDEX IF NOT EXISTS idx_cloud_resources_region_provider
ON cloud_resources(region, cloud_provider)
WHERE is_deleted = FALSE;

-- Partial index for active (non-deleted) resources
CREATE INDEX IF NOT EXISTS idx_cloud_resources_active
ON cloud_resources(account_id, cloud_provider)
WHERE is_deleted = FALSE;

-- Index for cost queries
CREATE INDEX IF NOT EXISTS idx_cloud_resources_cost
ON cloud_resources(estimated_monthly_cost DESC NULLS LAST)
WHERE is_deleted = FALSE AND estimated_monthly_cost IS NOT NULL;

-- Index for compliance queries
CREATE INDEX IF NOT EXISTS idx_cloud_resources_compliance
ON cloud_resources(compliance_status)
WHERE is_deleted = FALSE AND compliance_status IS NOT NULL;

-- ========================================
-- STEP 3: Create Materialized Views for Dashboards
-- ========================================

-- View 1: Account Resource Summary (for dashboard stats)
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_account_resource_summary AS
SELECT
    account_id,
    cloud_provider,
    resource_type,
    region,
    state,
    COUNT(*) as resource_count,
    SUM(CASE WHEN state = 'running' THEN 1 ELSE 0 END) as running_count,
    SUM(CASE WHEN state = 'stopped' THEN 1 ELSE 0 END) as stopped_count,
    SUM(estimated_monthly_cost) as total_estimated_cost,
    MAX(last_synced_at) as last_sync
FROM cloud_resources
WHERE is_deleted = FALSE
GROUP BY account_id, cloud_provider, resource_type, region, state;

CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_account_summary_pk
ON mv_account_resource_summary(account_id, cloud_provider, resource_type, region, state);

-- View 2: Compliance Status Summary
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_compliance_summary AS
SELECT
    account_id,
    compliance_status,
    resource_type,
    COUNT(*) as resource_count,
    COUNT(DISTINCT region) as region_count
FROM cloud_resources
WHERE is_deleted = FALSE
AND compliance_status IS NOT NULL
GROUP BY account_id, compliance_status, resource_type;

CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_compliance_summary_pk
ON mv_compliance_summary(account_id, compliance_status, resource_type);

-- View 3: Regional Distribution (for heatmaps)
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_regional_distribution AS
SELECT
    account_id,
    region,
    cloud_provider,
    COUNT(*) as total_resources,
    SUM(estimated_monthly_cost) as regional_cost,
    jsonb_object_agg(resource_type, type_count) as resource_breakdown
FROM (
    SELECT
        account_id,
        region,
        cloud_provider,
        resource_type,
        COUNT(*) as type_count
    FROM cloud_resources
    WHERE is_deleted = FALSE
    GROUP BY account_id, region, cloud_provider, resource_type
) subq
GROUP BY account_id, region, cloud_provider;

CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_regional_dist_pk
ON mv_regional_distribution(account_id, region, cloud_provider);

-- ========================================
-- STEP 4: Add Foreign Key Cascades
-- ========================================

-- Drop existing foreign keys without cascades
ALTER TABLE cloud_resources
DROP CONSTRAINT IF EXISTS cloud_resources_account_id_fkey;

-- Add foreign key with CASCADE delete
ALTER TABLE cloud_resources
ADD CONSTRAINT cloud_resources_account_id_fkey
FOREIGN KEY (account_id)
REFERENCES cloud_accounts(id)
ON DELETE CASCADE;

-- Same for compliance tables
ALTER TABLE compliance_assessments
DROP CONSTRAINT IF EXISTS compliance_assessments_account_id_fkey;

ALTER TABLE compliance_assessments
ADD CONSTRAINT compliance_assessments_account_id_fkey
FOREIGN KEY (account_id)
REFERENCES cloud_accounts(id)
ON DELETE CASCADE;

ALTER TABLE vulnerabilities
DROP CONSTRAINT IF EXISTS vulnerabilities_account_id_fkey;

ALTER TABLE vulnerabilities
ADD CONSTRAINT vulnerabilities_account_id_fkey
FOREIGN KEY (account_id)
REFERENCES cloud_accounts(id)
ON DELETE CASCADE;

-- ========================================
-- STEP 5: Create Partitions for Large Tables
-- ========================================

-- Note: Partitioning requires re-creating the table
-- This is a template - implement based on your data volume

-- Example for future implementation:
/*
-- Create partitioned table
CREATE TABLE cloud_resources_partitioned (
    LIKE cloud_resources INCLUDING ALL
) PARTITION BY LIST (cloud_provider);

-- Create partitions
CREATE TABLE cloud_resources_aws PARTITION OF cloud_resources_partitioned
    FOR VALUES IN ('aws');

CREATE TABLE cloud_resources_azure PARTITION OF cloud_resources_partitioned
    FOR VALUES IN ('azure');

CREATE TABLE cloud_resources_gcp PARTITION OF cloud_resources_partitioned
    FOR VALUES IN ('gcp');

-- Migrate data
INSERT INTO cloud_resources_partitioned SELECT * FROM cloud_resources;

-- Swap tables
ALTER TABLE cloud_resources RENAME TO cloud_resources_old;
ALTER TABLE cloud_resources_partitioned RENAME TO cloud_resources;
*/

-- ========================================
-- STEP 6: Add Performance Tuning Parameters
-- ========================================

-- Increase work_mem for complex queries (session level)
-- SET work_mem = '256MB';

-- Enable parallel query execution
-- SET max_parallel_workers_per_gather = 4;

-- ========================================
-- STEP 7: Create Refresh Function for Materialized Views
-- ========================================

CREATE OR REPLACE FUNCTION refresh_dashboard_views()
RETURNS void AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY mv_account_resource_summary;
    REFRESH MATERIALIZED VIEW CONCURRENTLY mv_compliance_summary;
    REFRESH MATERIALIZED VIEW CONCURRENTLY mv_regional_distribution;
END;
$$ LANGUAGE plpgsql;

-- Create a scheduled job to refresh views (requires pg_cron extension)
-- SELECT cron.schedule('refresh-dashboard-views', '*/5 * * * *', 'SELECT refresh_dashboard_views()');

-- ========================================
-- STEP 8: Add Query Performance Monitoring
-- ========================================

-- Enable pg_stat_statements for slow query tracking
-- CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

-- Query to find slow queries:
/*
SELECT
    query,
    calls,
    total_exec_time,
    mean_exec_time,
    max_exec_time
FROM pg_stat_statements
WHERE mean_exec_time > 1000  -- Queries > 1 second
ORDER BY mean_exec_time DESC
LIMIT 20;
*/

-- ========================================
-- STEP 9: Add Cleanup Job for Old Data
-- ========================================

CREATE OR REPLACE FUNCTION cleanup_old_deleted_resources()
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    -- Delete resources that have been soft-deleted for > 90 days
    DELETE FROM cloud_resources
    WHERE is_deleted = TRUE
    AND deleted_at < NOW() - INTERVAL '90 days';

    GET DIAGNOSTICS deleted_count = ROW_COUNT;

    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- Schedule cleanup job (requires pg_cron)
-- SELECT cron.schedule('cleanup-deleted-resources', '0 2 * * 0', 'SELECT cleanup_old_deleted_resources()');

-- ========================================
-- VERIFICATION QUERIES
-- ========================================

-- Check table sizes
SELECT
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
AND tablename LIKE '%resource%'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Check index usage
SELECT
    schemaname,
    tablename,
    indexname,
    idx_scan as index_scans,
    idx_tup_read as tuples_read,
    idx_tup_fetch as tuples_fetched
FROM pg_stat_user_indexes
WHERE schemaname = 'public'
ORDER BY idx_scan DESC;

-- Verify materialized view counts
SELECT
    'mv_account_resource_summary' as view_name,
    COUNT(*) as row_count
FROM mv_account_resource_summary
UNION ALL
SELECT
    'mv_compliance_summary',
    COUNT(*)
FROM mv_compliance_summary
UNION ALL
SELECT
    'mv_regional_distribution',
    COUNT(*)
FROM mv_regional_distribution;
