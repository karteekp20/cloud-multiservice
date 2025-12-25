# Extending the Inventory Module

Guide for adding new resource types and scanning strategies.

## Adding a New Resource Type

Example: Adding Lambda Functions

### Step 1: Create Resource Model

In `src/app/inventory/models.py`:

```python
class LambdaFunction(SQLModel, table=True):
    """AWS Lambda Function resource details"""
    __tablename__ = "lambda_functions"
    __table_args__ = (
        Index("idx_lambda_account_id", "cloud_account_id"),
        Index("idx_lambda_function_name", "function_name", unique=True),
        Index("idx_lambda_region", "region"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    cloud_account_id: int = Field(foreign_key="cloud_accounts.id", index=True)
    
    # Function Info
    function_name: str = Field(max_length=255, unique=True)
    function_arn: str = Field(max_length=255)
    runtime: str = Field(max_length=100)
    handler: str = Field(max_length=255)
    code_sha256: str = Field(max_length=255)
    
    # Configuration
    memory_mb: int = Field(default=128)
    timeout_seconds: int = Field(default=3)
    ephemeral_storage_mb: Optional[int] = Field(default=None)
    
    # Execution
    role_arn: str = Field(max_length=255)
    vpc_config: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON)
    )
    environment_variables: Dict[str, str] = Field(
        default_factory=dict,
        sa_column=Column(JSON)
    )
    
    # Security
    tracing_mode: str = Field(max_length=50, default="PassThrough")
    kms_key_arn: Optional[str] = Field(default=None, max_length=255)
    
    # Location
    region: str = Field(max_length=50)
    
    # Metadata
    last_modified: datetime
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON)
    )
    tags: Dict[str, str] = Field(
        default_factory=dict,
        sa_column=Column(JSON)
    )
    
    # Audit
    discovered_at: datetime = Field(default_factory=datetime.utcnow)
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    last_scanned: Optional[datetime] = Field(default=None)
```

### Step 2: Create Resource Handler

In `src/app/inventory/resource_registry.py`:

```python
class LambdaHandler(ResourceHandler):
    """Lambda Function resource handler"""
    
    resource_type = "lambda"
    model_class = LambdaFunction
    
    async def discover(self, account, client, regions: list = None) -> list:
        """Discover Lambda functions across regions"""
        functions = []
        
        if not regions:
            regions = ['us-east-1', 'us-west-2', 'eu-west-1']
        
        for region in regions:
            try:
                lambda_client = client.get_lambda_client(account, region=region)
                
                if not lambda_client:
                    continue
                
                paginator = lambda_client.get_paginator('list_functions')
                
                for page in paginator.paginate():
                    for func in page.get('Functions', []):
                        parsed = self.parse_resource(func)
                        parsed['cloud_account_id'] = account.id
                        parsed['region'] = region
                        functions.append(parsed)
                
                logger.debug(
                    f"Discovered {len(functions)} Lambda functions in {region}",
                    extra={"account_id": account.id}
                )
            
            except Exception as e:
                logger.warning(
                    f"Failed to discover Lambda in {region}: {str(e)}",
                    extra={"account_id": account.id}
                )
        
        return functions
    
    def parse_resource(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Lambda function from AWS API response"""
        return {
            'function_name': raw['FunctionName'],
            'function_arn': raw['FunctionArn'],
            'runtime': raw.get('Runtime', 'unknown'),
            'handler': raw.get('Handler', ''),
            'code_sha256': raw.get('CodeSha256', ''),
            'memory_mb': raw.get('MemorySize', 128),
            'timeout_seconds': raw.get('Timeout', 3),
            'ephemeral_storage_mb': raw.get('EphemeralStorage', {}).get('Size'),
            'role_arn': raw.get('Role', ''),
            'vpc_config': raw.get('VpcConfig', {}),
            'environment_variables': raw.get('Environment', {}).get('Variables', {}),
            'tracing_mode': raw.get('TracingConfig', {}).get('Mode', 'PassThrough'),
            'kms_key_arn': raw.get('KMSKeyArn'),
            'last_modified': datetime.fromisoformat(raw['LastModified'].replace('Z', '+00:00')),
            'metadata': {
                'description': raw.get('Description'),
                'package_type': raw.get('PackageType'),
                'architectures': raw.get('Architectures', []),
            },
            'tags': raw.get('Tags', {})
        }
```

### Step 3: Register Handler

In `src/app/inventory/resource_registry.py`, update `ResourceRegistry.__init__`:

```python
class ResourceRegistry:
    def __init__(self):
        """Initialize with built-in handlers"""
        self._handlers: Dict[str, ResourceHandler] = {}
        
        # Register built-in handlers
        self.register(EC2Handler())
        self.register(S3Handler())
        self.register(RDSHandler())
        self.register(SecurityGroupHandler())
        self.register(IAMRoleHandler())
        self.register(VPCHandler())
        self.register(LambdaHandler())  # Add this
```

### Step 4: Create Repository

In `src/app/inventory/repositories.py`:

```python
class LambdaRepository(ResourceRepository):
    """Lambda Function data access"""
    
    def get_by_id(self, function_id: int) -> Optional[LambdaFunction]:
        """Get Lambda function by ID"""
        return self.session.exec(
            select(LambdaFunction).where(LambdaFunction.id == function_id)
        ).first()
    
    def get_by_name(self, function_name: str) -> Optional[LambdaFunction]:
        """Get Lambda function by name"""
        return self.session.exec(
            select(LambdaFunction).where(LambdaFunction.function_name == function_name)
        ).first()
    
    def get_by_account(self, account_id: int) -> List[LambdaFunction]:
        """Get all Lambda functions for account"""
        return self.session.exec(
            select(LambdaFunction).where(LambdaFunction.cloud_account_id == account_id)
        ).all()
    
    def get_unencrypted(self, account_id: int) -> List[LambdaFunction]:
        """Get Lambda functions without KMS encryption"""
        return self.session.exec(
            select(LambdaFunction).where(
                LambdaFunction.cloud_account_id == account_id,
                LambdaFunction.kms_key_arn == None
            )
        ).all()
    
    def save(self, function: LambdaFunction) -> LambdaFunction:
        """Save Lambda function"""
        self.session.add(function)
        self.session.commit()
        self.session.refresh(function)
        return function
    
    def bulk_save(self, functions: List[LambdaFunction]) -> None:
        """Bulk save Lambda functions"""
        for func in functions:
            existing = self.get_by_name(func.function_name)
            if existing:
                for key, value in func.dict(exclude_unset=True).items():
                    setattr(existing, key, value)
            else:
                self.session.add(func)
        self.session.commit()
```

### Step 5: Update Inventory Service

In `src/app/inventory/service.py`:

```python
from app.inventory.models import LambdaFunction
from app.inventory.repositories import LambdaRepository

class InventoryService:
    def __init__(self, session: Session):
        # ... existing code ...
        self.lambda_repo = LambdaRepository(session)
    
    def _save_resources(self, resource_type: str, resources: list) -> None:
        """Save discovered resources to database"""
        
        if resource_type == 'ec2':
            # ... existing code ...
        elif resource_type == 'lambda':
            lambda_functions = [LambdaFunction(**r) for r in resources]
            self.lambda_repo.bulk_save(lambda_functions)
```

### Step 6: Add API Endpoint

In `src/app/inventory/routes.py`:

```python
@router.get("/accounts/{account_id}/resources/lambda")
async def list_lambda_functions(
    account_id: int,
    session: Session = Depends(get_session)
):
    """List Lambda functions for account"""
    
    from app.inventory.repositories import LambdaRepository
    
    repo = AccountRepository(session)
    if not repo.get_by_id(account_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    lambda_repo = LambdaRepository(session)
    functions = lambda_repo.get_by_account(account_id)
    
    return {
        "count": len(functions),
        "functions": [f.dict() for f in functions]
    }
```

---

## Adding a New Vulnerability Scanner

Example: Adding Lambda Security Scanner

### Step 1: Create Scanner Class

In `src/app/inventory/vulnerability/scanner.py`:

```python
class LambdaSecurityScanner(ScanStrategy):
    """Scans Lambda functions for security vulnerabilities"""
    
    strategy_name = "lambda_security"
    
    async def scan(self, account: CloudAccount, session: Session) -> List[ResourceVulnerability]:
        """Scan Lambda functions for common issues"""
        
        vulnerabilities = []
        from app.inventory.repositories import LambdaRepository
        
        lambda_repo = LambdaRepository(session)
        
        logger.info("Scanning Lambda functions", extra={"account_id": account.id})
        
        functions = lambda_repo.get_by_account(account.id)
        
        for func in functions:
            
            # Check for unencrypted environment variables
            if func.environment_variables and not func.kms_key_arn:
                vulnerabilities.append(ResourceVulnerability(
                    cloud_account_id=account.id,
                    resource_type="lambda",
                    resource_id=func.function_name,
                    resource_name=func.function_name,
                    vulnerability_id=f"LAMBDA-001-{func.function_name}",
                    title="Lambda environment variables not encrypted",
                    description=f"Function {func.function_name} has environment variables but no KMS encryption",
                    severity=VulnerabilitySeverity.HIGH,
                    category="security",
                    rule_id="lambda-001",
                    source="custom",
                    remediation_status="open",
                    remediation_steps="Enable KMS encryption for environment variables",
                    remediation_effort="low"
                ))
            
            # Check for VPC configuration
            if not func.vpc_config or not func.vpc_config.get('SubnetIds'):
                vulnerabilities.append(ResourceVulnerability(
                    cloud_account_id=account.id,
                    resource_type="lambda",
                    resource_id=func.function_name,
                    resource_name=func.function_name,
                    vulnerability_id=f"LAMBDA-002-{func.function_name}",
                    title="Lambda function not in VPC",
                    description=f"Function {func.function_name} is not running in a VPC",
                    severity=VulnerabilitySeverity.MEDIUM,
                    category="security",
                    rule_id="lambda-002",
                    source="custom",
                    remediation_status="open",
                    remediation_steps="Configure Lambda to run in a VPC for better security",
                    remediation_effort="medium"
                ))
            
            # Check for X-Ray tracing
            if func.tracing_mode != "Active":
                vulnerabilities.append(ResourceVulnerability(
                    cloud_account_id=account.id,
                    resource_type="lambda",
                    resource_id=func.function_name,
                    resource_name=func.function_name,
                    vulnerability_id=f"LAMBDA-003-{func.function_name}",
                    title="Lambda X-Ray tracing not enabled",
                    description=f"Function {func.function_name} does not have X-Ray tracing enabled",
                    severity=VulnerabilitySeverity.LOW,
                    category="monitoring",
                    rule_id="lambda-003",
                    source="custom",
                    remediation_status="open",
                    remediation_steps="Enable X-Ray tracing for debugging and monitoring",
                    remediation_effort="low"
                ))
        
        logger.info(
            f"Found {len(vulnerabilities)} Lambda vulnerabilities",
            extra={"account_id": account.id}
        )
        
        return vulnerabilities
```

### Step 2: Register Scanner

In `src/app/inventory/vulnerability/scanner.py`, update `VulnerabilityScanner.__init__`:

```python
class VulnerabilityScanner:
    def __init__(self, session: Session):
        """Initialize scanner with scanning strategies"""
        self.session = session
        
        # Register scanning strategies
        self.strategies: List[ScanStrategy] = [
            EC2SecurityGroupScanner(),
            S3BucketScanner(),
            RDSSecurityScanner(),
            EC2SecurityScanner(),
            LambdaSecurityScanner(),  # Add this
        ]
```

---

## Example: Advanced Scanner with Multiple Rules

```python
class CompliancePolicyScanner(ScanStrategy):
    """Scans resources for compliance with custom policies"""
    
    strategy_name = "compliance_policy"
    
    # Define compliance rules
    COMPLIANCE_RULES = {
        'ec2': [
            {
                'name': 'IMDSv2_Required',
                'severity': VulnerabilitySeverity.HIGH,
                'description': 'All EC2 instances must require IMDSv2',
                'remediation': 'Enable IMDSv2 and disable IMDSv1'
            },
            {
                'name': 'EBS_Encrypted',
                'severity': VulnerabilitySeverity.HIGH,
                'description': 'All EBS volumes must be encrypted',
                'remediation': 'Enable encryption at rest'
            }
        ],
        's3': [
            {
                'name': 'Server_Side_Encryption',
                'severity': VulnerabilitySeverity.HIGH,
                'description': 'All S3 buckets must have server-side encryption',
                'remediation': 'Enable SSE-S3 or SSE-KMS'
            },
            {
                'name': 'Public_Access_Block',
                'severity': VulnerabilitySeverity.CRITICAL,
                'description': 'All S3 buckets must block public access',
                'remediation': 'Enable Block Public Access'
            }
        ]
    }
    
    async def scan(self, account: CloudAccount, session: Session) -> List[ResourceVulnerability]:
        """Scan resources against compliance policies"""
        
        vulnerabilities = []
        
        for resource_type, rules in self.COMPLIANCE_RULES.items():
            for rule in rules:
                vulns = await self._check_rule(account, session, resource_type, rule)
                vulnerabilities.extend(vulns)
        
        return vulnerabilities
    
    async def _check_rule(
        self,
        account: CloudAccount,
        session: Session,
        resource_type: str,
        rule: Dict[str, Any]
    ) -> List[ResourceVulnerability]:
        """Check a specific compliance rule"""
        
        if resource_type == 'ec2':
            return await self._check_ec2_rule(account, session, rule)
        elif resource_type == 's3':
            return await self._check_s3_rule(account, session, rule)
        
        return []
```

---

## Testing New Resource Types

```python
# tests/test_inventory_lambda.py
import pytest
from app.inventory.models import LambdaFunction
from app.inventory.repositories import LambdaRepository
from app.inventory.service import InventoryService

@pytest.mark.asyncio
async def test_lambda_discovery(session, mock_aws_account):
    """Test Lambda function discovery"""
    
    inventory_service = InventoryService(session)
    result = await inventory_service.discover_all_resources(
        mock_aws_account,
        resource_types=['lambda']
    )
    
    assert result['status'] == 'success'
    assert 'lambda' in result['resources_discovered']

def test_lambda_repository(session, lambda_function):
    """Test Lambda repository"""
    
    repo = LambdaRepository(session)
    saved = repo.save(lambda_function)
    
    retrieved = repo.get_by_name(lambda_function.function_name)
    assert retrieved.id == saved.id
    
    unencrypted = repo.get_unencrypted(lambda_function.cloud_account_id)
    assert lambda_function in unencrypted

@pytest.mark.asyncio
async def test_lambda_security_scanner(session, lambda_function):
    """Test Lambda security scanner"""
    
    from app.inventory.vulnerability.scanner import LambdaSecurityScanner
    
    scanner = LambdaSecurityScanner()
    vulns = await scanner.scan(mock_account, session)
    
    # Check for expected findings
    assert any(v.rule_id == "lambda-001" for v in vulns)  # Unencrypted env vars
    assert any(v.rule_id == "lambda-002" for v in vulns)  # Not in VPC
```

---

## Summary Checklist

When adding a new resource type:

- [ ] Create SQLModel in `models.py`
- [ ] Create Handler class in `resource_registry.py`
- [ ] Register handler in `ResourceRegistry.__init__`
- [ ] Create Repository class in `repositories.py`
- [ ] Update `InventoryService._save_resources()`
- [ ] Add API endpoint in `routes.py`
- [ ] Create Scanner class (if scanning needed)
- [ ] Register scanner in `VulnerabilityScanner.__init__`
- [ ] Update AWS auth service if new AWS API client needed
- [ ] Write tests
- [ ] Update documentation

When adding a new scanner:

- [ ] Create ScanStrategy subclass
- [ ] Implement `scan()` method
- [ ] Register in `VulnerabilityScanner.__init__`
- [ ] Write tests
- [ ] Document findings and remediation steps
