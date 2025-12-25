# Multi-Cloud Architecture Design

## Overview

The inventory module now supports **AWS, Azure, and GCP** through a hybrid approach:

### 1. Generic Resource Table
All resources stored in unified `DiscoveredResource` table:
```
discovered_resources (1 table for all clouds/types)
├── resource_type: compute_instance, storage, database, etc.
├── cloud_provider: aws, azure, gcp
├── resource_data: Cloud-specific fields (JSON)
└── tags: Normalized across clouds
```

### 2. Specialized Tables (Performance)
High-query resources have dedicated tables:
```
AWS:
├── ec2_instances (optimized for compute)
├── s3_buckets (optimized for storage)

Azure:
├── azure_virtual_machines
├── azure_storage_accounts

GCP:
├── gcp_compute_instances
├── gcp_cloud_storage
```

## Resource Mapping

### Cloud Resource Types → Unified Types

| AWS | Azure | GCP | Unified Type |
|-----|-------|-----|--------------|
| EC2 | Virtual Machine | Compute Engine | `compute_instance` |
| S3 | Blob Storage | Cloud Storage | `object_storage` |
| RDS | CosmosDB/SQL DB | Cloud SQL | `database` |
| VPC | VNet | VPC | `virtual_network` |
| Security Group | NSG | Firewall Rules | `security_group` |

## Usage

### 1. Discover Resources (All Clouds)

```python
from app.inventory.models_multicloud import CloudProvider
from app.inventory.multicloud_handler import ResourceMapperRegistry

# Get mapper for cloud provider
mapper = ResourceMapperRegistry.get_mapper(CloudProvider.AWS)

# Map raw AWS resource to unified format
ec2_raw = {...}  # AWS EC2 describe response
unified_resource = mapper.map_compute_instance(ec2_raw)

# Save to database
session.add(unified_resource)
session.commit()
```

### 2. Query Resources (Multi-Cloud)

```python
from sqlmodel import Session, select
from app.inventory.models_multicloud import DiscoveredResource, CloudProvider

# All running instances across all clouds
stmt = select(DiscoveredResource).where(
    DiscoveredResource.state == "running"
)
all_instances = session.exec(stmt).all()

# Just Azure VMs
azure_vms = session.exec(
    select(DiscoveredResource).where(
        (DiscoveredResource.cloud_provider == CloudProvider.AZURE) &
        (DiscoveredResource.resource_type == "compute_instance")
    )
).all()

# High-performance: Query specialized table
from app.inventory.models_multicloud import EC2Instance
fast_query = session.exec(
    select(EC2Instance).where(EC2Instance.state == "running")
).all()
```

### 3. Add New Cloud Provider

```python
from app.inventory.multicloud_handler import CloudResourceMapper, ResourceMapperRegistry
from app.inventory.models_multicloud import CloudProvider

class MyCloudMapper(CloudResourceMapper):
    @property
    def cloud_provider(self):
        return CloudProvider.AWS  # Change to your cloud
    
    def map_compute_instance(self, raw_resource):
        # Implementation here
        pass
    
    # ... other methods

# Register
ResourceMapperRegistry.register_mapper(CloudProvider.AWS, MyCloudMapper())
```

### 4. Add New Resource Type

Add to `ResourceType` enum:
```python
class ResourceType(str, Enum):
    # ... existing types
    KUBERNETES_CLUSTER = "kubernetes_cluster"
```

Then implement mapping in each CloudMapper:
```python
def map_kubernetes_cluster(self, raw_resource):
    return DiscoveredResource(
        resource_type=ResourceType.KUBERNETES_CLUSTER,
        # ... other fields
    )
```

## Database Schema

### DiscoveredResource Table
```sql
discovered_resources
├── id (PK)
├── cloud_account_id (FK)
├── cloud_provider (aws/azure/gcp)
├── resource_type (compute_instance/storage/database/etc)
├── resource_id (unique per cloud)
├── resource_name
├── region
├── state (running/stopped/pending/etc)
├── resource_data (JSON - cloud-specific fields)
├── tags (JSON)
├── discovered_at
├── last_scanned
└── last_updated
```

### Specialized Tables (Example: EC2Instance)
```sql
ec2_instances
├── id (PK)
├── cloud_account_id (FK)
├── instance_id (unique)
├── instance_name
├── instance_type
├── state
├── region
├── vpc_id
├── ... (all EC2-specific fields)
└── (for fast queries on common filters)
```

## Benefits

### ✅ Advantages
- **Flexible**: Add resources without schema changes
- **Scalable**: Generic table handles any cloud/resource type
- **Performant**: Specialized tables for high-query resources
- **Normalized**: Consistent tag/state handling across clouds
- **Maintainable**: Separate mappers for each cloud provider

### ⚠️ Trade-offs
- **Hybrid Complexity**: Two storage patterns (generic + specialized)
- **Sync Overhead**: Keep generic and specialized tables in sync
- **JSON Storage**: Loses SQL-level type safety for cloud-specific fields

## Migration Path

1. **Phase 1**: AWS only (current state)
   - Use specialized AWS tables + generic table
   
2. **Phase 2**: Add Azure
   - Azure uses generic table + specialized tables
   - Cross-cloud queries work on generic table
   
3. **Phase 3**: Add GCP
   - GCP uses generic table + specialized tables
   - Unified dashboard across all clouds

4. **Phase 4**: Consolidate (Optional)
   - If specialized tables become redundant, migrate to generic only
   - Or keep for performance on high-volume resources

## Examples

### Example 1: Create AWS EC2

```python
from app.inventory.multicloud_handler import ResourceMapperRegistry
from app.inventory.models_multicloud import CloudProvider

# Get AWS mapper
aws_mapper = ResourceMapperRegistry.get_mapper(CloudProvider.AWS)

# Map EC2 response from boto3
ec2_response = {
    'InstanceId': 'i-001',
    'InstanceType': 't3.micro',
    'State': {'Name': 'running'},
    'Placement': {'AvailabilityZone': 'us-east-1a'},
    'LaunchTime': datetime.now(),
}

# Unified resource
resource = aws_mapper.map_compute_instance(ec2_response)
resource.cloud_account_id = account.id

# Also create specialized table for performance
ec2_instance = EC2Instance(
    cloud_account_id=account.id,
    instance_id='i-001',
    instance_type='t3.micro',
    state='running',
    region='us-east-1',
    # ... other fields
)

session.add(resource)  # Generic table
session.add(ec2_instance)  # Specialized table
session.commit()
```

### Example 2: Create Azure VM

```python
azure_mapper = ResourceMapperRegistry.get_mapper(CloudProvider.AZURE)

# Map Azure VM response
vm_response = {
    'id': '/subscriptions/.../vm1',
    'name': 'my-vm',
    'location': 'eastus',
    'properties': {'provisioningState': 'Succeeded'},
}

resource = azure_mapper.map_compute_instance(vm_response)
resource.cloud_account_id = account.id

session.add(resource)  # Generic table (no specialized table needed)
session.commit()
```

### Example 3: Cross-Cloud Inventory Report

```python
from sqlmodel import Session, select
from app.inventory.models_multicloud import DiscoveredResource, ResourceState

# Running instances across all clouds
running = session.exec(
    select(DiscoveredResource).where(
        DiscoveredResource.state == ResourceState.RUNNING
    )
).all()

# Group by cloud
by_cloud = {}
for resource in running:
    if resource.cloud_provider not in by_cloud:
        by_cloud[resource.cloud_provider] = []
    by_cloud[resource.cloud_provider].append(resource)

# Report
for cloud, resources in by_cloud.items():
    print(f"{cloud}: {len(resources)} running instances")
```

## Future Enhancements

- [ ] Cost estimation per resource
- [ ] Cross-cloud resource linking (same app on multiple clouds)
- [ ] Unified compliance reporting
- [ ] Multi-cloud capacity planning
- [ ] Disaster recovery across clouds
