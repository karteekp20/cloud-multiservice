# Inventory Module Implementation Checklist

Complete step-by-step checklist for integrating the inventory module into your account service.

## Phase 1: Setup & Configuration

### Database Setup
- [ ] Review `INVENTORY_MODULE.md` architecture section
- [ ] Create Alembic migration for inventory models
  ```bash
  alembic revision --autogenerate -m "Add inventory models and tables"
  ```
- [ ] Review migration file for correctness
- [ ] Apply migration
  ```bash
  alembic upgrade head
  ```
- [ ] Verify tables created:
  - `ec2_instances`
  - `s3_buckets`
  - `rds_instances`
  - `security_groups`
  - `iam_roles`
  - `vpcs`
  - `resource_vulnerabilities`
  - `scan_results`

### Environment Configuration
- [ ] Add to `.env`:
  ```env
  INVENTORY_AUTO_DISCOVER=true
  INVENTORY_DEFAULT_REGIONS=us-east-1,us-west-2,eu-west-1
  INVENTORY_DISCOVERY_TIMEOUT_SECONDS=300
  VULNERABILITY_AUTO_SCAN=true
  VULNERABILITY_SCAN_INTERVAL_DAYS=7
  VULNERABILITY_SCAN_TIMEOUT_SECONDS=600
  ```
- [ ] Update `src/app/core/config.py` with Settings
- [ ] Verify settings load correctly

### AWS Auth Service
- [ ] Review `AWS_AUTH_SERVICE_USAGE.md`
- [ ] Verify `aws_auth_service.py` exists
- [ ] Test `get_verified_account_credentials()` method
  ```bash
  python -c "from app.services.aws_auth_service import AwsAuthService; print('OK')"
  ```
- [ ] Add Lambda, DynamoDB, or other clients if needed

## Phase 2: Module Files

### Inventory Models
- [ ] File exists: `src/app/inventory/models.py`
- [ ] Contains models:
  - [ ] `EC2Instance`
  - [ ] `S3Bucket`
  - [ ] `RDSInstance`
  - [ ] `SecurityGroup`
  - [ ] `IAMRole`
  - [ ] `VPC`
  - [ ] `ResourceVulnerability`
  - [ ] `ScanResult`
- [ ] All models have proper indexes
- [ ] Enums defined: `ResourceState`, `VulnerabilitySeverity`, `ScanStatus`

### Resource Registry
- [ ] File exists: `src/app/inventory/resource_registry.py`
- [ ] Contains handlers:
  - [ ] `EC2Handler`
  - [ ] `S3Handler`
  - [ ] `RDSHandler`
  - [ ] `SecurityGroupHandler`
  - [ ] `IAMRoleHandler`
  - [ ] `VPCHandler`
- [ ] `ResourceRegistry` class properly registers all handlers
- [ ] Test registry initialization:
  ```python
  from app.inventory.resource_registry import ResourceRegistry
  registry = ResourceRegistry()
  assert registry.get_handler('ec2') is not None
  assert len(registry.get_all_handlers()) == 6
  ```

### Repositories
- [ ] File exists: `src/app/inventory/repositories.py`
- [ ] Contains repository classes:
  - [ ] `EC2Repository`
  - [ ] `S3Repository`
  - [ ] `RDSRepository`
  - [ ] `SecurityGroupRepository`
  - [ ] `VulnerabilityRepository`
  - [ ] `ScanResultRepository`
- [ ] Each repository has methods:
  - [ ] `get_by_id()`
  - [ ] `get_by_account()`
  - [ ] `save()` / `bulk_save()`
  - [ ] Specific query methods

### Inventory Service
- [ ] File exists: `src/app/inventory/service.py`
- [ ] Contains `InventoryService` class
- [ ] Methods implemented:
  - [ ] `discover_all_resources()`
  - [ ] `get_account_inventory()`
  - [ ] `get_resource_details()`
  - [ ] `_save_resources()`
- [ ] Creates scan records
- [ ] Handles errors gracefully

### Vulnerability Scanner
- [ ] File exists: `src/app/inventory/vulnerability/scanner.py`
- [ ] Contains scanner strategies:
  - [ ] `EC2SecurityGroupScanner`
  - [ ] `S3BucketScanner`
  - [ ] `RDSSecurityScanner`
  - [ ] `EC2SecurityScanner`
- [ ] `VulnerabilityScanner` class orchestrates all strategies
- [ ] Scanners return `ResourceVulnerability` objects

### API Routes
- [ ] File exists: `src/app/inventory/routes.py`
- [ ] Endpoints implemented:
  - [ ] `POST /api/v1/inventory/accounts/{id}/discover`
  - [ ] `POST /api/v1/inventory/accounts/{id}/scan-vulnerabilities`
  - [ ] `GET /api/v1/inventory/accounts/{id}`
  - [ ] `GET /api/v1/inventory/accounts/{id}/resources/ec2`
  - [ ] `GET /api/v1/inventory/accounts/{id}/resources/s3`
  - [ ] `GET /api/v1/inventory/accounts/{id}/resources/rds`
  - [ ] `GET /api/v1/inventory/accounts/{id}/vulnerabilities`
  - [ ] `PATCH /api/v1/inventory/accounts/{id}/vulnerabilities/{id}/remediate`

### Init Files
- [ ] File exists: `src/app/inventory/__init__.py`
- [ ] Exports main classes
- [ ] File exists: `src/app/inventory/vulnerability/__init__.py`
- [ ] Exports scanner classes

## Phase 3: Application Integration

### Update Main Application
- [ ] Update `src/main.py`:
  ```python
  from app.inventory.routes import router as inventory_router
  app.include_router(inventory_router)
  ```
- [ ] Test application starts without errors
  ```bash
  python src/main.py
  ```

### Update Onboarding Strategy
- [ ] Update `src/app/services/aws_onboarding_strategy.py`
- [ ] Import `InventoryService` and `BackgroundTasks`
- [ ] Update `verify_account()` signature to accept `background_tasks`
- [ ] After successful verification, add background task:
  ```python
  if background_tasks:
      background_tasks.add_task(
          InventoryService(session).discover_all_resources,
          account=cloud_account
      )
  ```
- [ ] Update verification endpoint to pass `background_tasks`

### Update Repository
- [ ] Ensure `AccountRepository` can query accounts by ID
- [ ] Ensure accounts have `onboarding_status` field

## Phase 4: Testing

### Unit Tests
- [ ] Create `tests/test_inventory_models.py`
  - [ ] Test model creation
  - [ ] Test required fields
  - [ ] Test relationships
  
- [ ] Create `tests/test_resource_registry.py`
  - [ ] Test handler registration
  - [ ] Test handler lookup
  - [ ] Test handler parsing
  
- [ ] Create `tests/test_repositories.py`
  - [ ] Test CRUD operations
  - [ ] Test query filters
  - [ ] Test bulk operations
  
- [ ] Create `tests/test_inventory_service.py`
  - [ ] Test discovery orchestration
  - [ ] Test error handling
  - [ ] Test scan recording
  
- [ ] Create `tests/test_vulnerability_scanner.py`
  - [ ] Test scanner strategies
  - [ ] Test vulnerability detection
  - [ ] Test severity classification

### Integration Tests
- [ ] Create test AWS account fixture
- [ ] Create mock AWS responses
- [ ] Test end-to-end discovery flow
  ```python
  # Pseudo-code
  account = create_verified_account()
  result = await inventory_service.discover_all_resources(account)
  assert result['status'] == 'success'
  assert len(result['resources_discovered']) > 0
  ```
- [ ] Test vulnerability scan end-to-end

### Manual Testing Checklist
- [ ] Start application: `python src/main.py`
- [ ] Create/verify a test AWS account
- [ ] Trigger discovery:
  ```bash
  curl -X POST http://localhost:8000/api/v1/inventory/accounts/1/discover
  ```
- [ ] Wait 2-5 minutes
- [ ] Check inventory:
  ```bash
  curl http://localhost:8000/api/v1/inventory/accounts/1
  ```
- [ ] Verify resources appear:
  ```bash
  curl http://localhost:8000/api/v1/inventory/accounts/1/resources/ec2
  ```
- [ ] Trigger vulnerability scan:
  ```bash
  curl -X POST http://localhost:8000/api/v1/inventory/accounts/1/scan-vulnerabilities
  ```
- [ ] Check vulnerabilities:
  ```bash
  curl http://localhost:8000/api/v1/inventory/accounts/1/vulnerabilities
  ```
- [ ] Mark vulnerability resolved:
  ```bash
  curl -X PATCH http://localhost:8000/api/v1/inventory/accounts/1/vulnerabilities/1/remediate
  ```

## Phase 5: Documentation

### Documentation Files
- [ ] `AWS_AUTH_SERVICE_USAGE.md` - Complete
- [ ] `INVENTORY_MODULE.md` - Complete
- [ ] `INVENTORY_SETUP.md` - Complete
- [ ] `EXTENDING_INVENTORY.md` - Complete
- [ ] `INVENTORY_SUMMARY.md` - Complete

### Code Documentation
- [ ] All classes have docstrings
- [ ] All methods have docstrings with Args/Returns
- [ ] Complex logic has inline comments
- [ ] Examples provided in docstrings

### API Documentation
- [ ] Update API_DOCUMENTATION.md with inventory endpoints
- [ ] Add request/response examples
- [ ] Document query parameters
- [ ] Document error responses

## Phase 6: Performance & Optimization

### Database Performance
- [ ] Verify all indexes created
  ```sql
  SELECT * FROM information_schema.statistics 
  WHERE table_schema='your_db' AND table_name LIKE '%ec2%'
  ```
- [ ] Test query performance:
  - [ ] List 1000 EC2 instances < 100ms
  - [ ] List 100 vulnerabilities < 100ms
  - [ ] Get account summary < 200ms
- [ ] Monitor slow queries in logs

### Background Task Performance
- [ ] Measure discovery time for test account
- [ ] Measure scan time for test account
- [ ] Verify timeouts don't trigger prematurely
- [ ] Test with multiple concurrent accounts

### Memory Usage
- [ ] Test discovery doesn't consume excessive memory
- [ ] Monitor bulk insert performance
- [ ] Verify no memory leaks in long-running scans

## Phase 7: Deployment

### Pre-deployment
- [ ] All tests pass
  ```bash
  pytest tests/test_inventory*.py -v
  ```
- [ ] Code review completed
- [ ] Documentation reviewed
- [ ] Performance testing done
- [ ] Security review done (no credentials stored)

### Deployment Steps
- [ ] Backup production database
- [ ] Deploy code changes
- [ ] Run database migrations
  ```bash
  alembic upgrade head
  ```
- [ ] Verify application starts
- [ ] Run smoke tests
- [ ] Monitor logs for errors
- [ ] Trigger test discovery on non-critical account
- [ ] Verify data appears in database

### Post-deployment
- [ ] Monitor application logs for errors
- [ ] Check database size growth
- [ ] Verify vulnerability scan triggers correctly
- [ ] Test API endpoints with production data
- [ ] Validate background tasks complete

## Phase 8: Enhancement (Future)

### Future Enhancements to Plan
- [ ] Phase 2: Compliance scanning
  - [ ] CIS Benchmarks
  - [ ] Custom policies
  - [ ] Compliance reports
  
- [ ] Phase 3: Advanced Scanners
  - [ ] AWS Config integration
  - [ ] Prowler integration
  - [ ] Code vulnerability scanning
  - [ ] Cost optimization
  
- [ ] Phase 4: Remediation Engine
  - [ ] Auto-fix capabilities
  - [ ] Terraform generation
  - [ ] Approval workflows
  - [ ] Change tracking

## Troubleshooting

### Discovery Not Starting
- [ ] Verify account is in VERIFIED state
- [ ] Check background tasks enabled
- [ ] Review logs for errors
- [ ] Verify AWS credentials valid
- [ ] Check AWS region permissions

### Missing Resources
- [ ] Verify all handlers registered
- [ ] Check repository bulk_save methods
- [ ] Verify database tables exist
- [ ] Check foreign key constraints
- [ ] Review handler parse_resource methods

### Vulnerabilities Not Detected
- [ ] Verify resources exist in database
- [ ] Check scanner is registered
- [ ] Review vulnerability detection logic
- [ ] Verify resource states populated
- [ ] Check scan result created

### Performance Issues
- [ ] Check database indexes
- [ ] Monitor query performance
- [ ] Review timeout values
- [ ] Check resource count in account
- [ ] Monitor background task queue

## Sign-Off Checklist

- [ ] All tests pass
- [ ] Code reviewed and approved
- [ ] Documentation complete and reviewed
- [ ] Performance acceptable
- [ ] Security review completed
- [ ] Deployment runbook created
- [ ] Monitoring/alerting configured
- [ ] Stakeholders notified
- [ ] Ready for production deployment

---

**Total Time Estimate**: 2-3 weeks
- Phase 1 (Setup): 2-3 days
- Phase 2 (Files): 3-4 days (code already created)
- Phase 3 (Integration): 2-3 days
- Phase 4 (Testing): 3-5 days
- Phase 5 (Documentation): 1-2 days
- Phase 6 (Performance): 2-3 days
- Phase 7 (Deployment): 1 day
- Phase 8 (Enhancements): Ongoing

**Success Criteria**:
- ✅ All resources discoverable in verified accounts
- ✅ Vulnerabilities detected and displayed
- ✅ No critical issues in logs
- ✅ Discovery/scan < 5 minutes for typical account
- ✅ API response time < 200ms
- ✅ Zero data loss in test cycles
