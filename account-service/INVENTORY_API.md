# Inventory API Documentation

The Inventory API provides endpoints to query, filter, and analyze discovered cloud resources across AWS, Azure, and GCP.

## Base URL
```
/api/v1/inventory
```

## Authentication
All endpoints require authentication (bearer token in header).

## Endpoints

### 1. List Resources
Get all discovered resources for an account with optional filtering.

**Endpoint:** `GET /accounts/{account_id}/resources`

**Query Parameters:**
- `cloud_provider` (optional): Filter by `aws`, `azure`, or `gcp`
- `resource_type` (optional): Filter by resource type (see Resource Types below)
- `state` (optional): Filter by state (`running`, `stopped`, `pending`, `terminated`)
- `region` (optional): Filter by region/location
- `limit` (optional, default=100, max=1000): Number of results
- `offset` (optional, default=0): Pagination offset

**Example Request:**
```bash
curl -X GET "http://localhost:8000/api/v1/inventory/accounts/1/resources?cloud_provider=aws&state=running&limit=50"
```

**Response:**
```json
{
  "count": 45,
  "offset": 0,
  "limit": 50,
  "resources": [
    {
      "id": 1,
      "cloud_provider": "aws",
      "resource_type": "compute_instance",
      "resource_id": "i-001",
      "resource_name": "web-server-1",
      "region": "us-east-1",
      "state": "running",
      "discovered_at": "2025-12-23T10:00:00Z",
      "tags": {
        "Environment": "Production",
        "Team": "Backend"
      }
    }
  ]
}
```

---

### 2. Get Inventory Summary
Get statistics about discovered resources.

**Endpoint:** `GET /accounts/{account_id}/summary`

**Example Request:**
```bash
curl -X GET "http://localhost:8000/api/v1/inventory/accounts/1/summary"
```

**Response:**
```json
{
  "total_resources": 127,
  "by_cloud": {
    "aws": 85,
    "azure": 30,
    "gcp": 12
  },
  "by_type": {
    "compute_instance": 45,
    "object_storage": 25,
    "database": 15,
    "virtual_network": 20,
    "security_group": 22
  },
  "by_state": {
    "running": 100,
    "stopped": 20,
    "pending": 5,
    "terminated": 2
  },
  "last_updated": "2025-12-23T10:30:00Z"
}
```

---

### 3. List Compute Instances
Get all compute instances (EC2, Azure VMs, GCP Compute Engine).

**Endpoint:** `GET /accounts/{account_id}/compute`

**Query Parameters:**
- `cloud_provider` (optional): `aws`, `azure`, or `gcp`
- `state` (optional): `running`, `stopped`, etc.
- `region` (optional): Filter by region
- `limit` (optional): Max results

**Example Request:**
```bash
curl -X GET "http://localhost:8000/api/v1/inventory/accounts/1/compute?cloud_provider=aws&state=running"
```

**Response:**
```json
{
  "count": 35,
  "resources": [
    {
      "id": 1,
      "cloud_provider": "aws",
      "resource_id": "i-001",
      "resource_name": "app-server",
      "region": "us-east-1",
      "state": "running",
      "tags": {"Environment": "prod"}
    }
  ]
}
```

---

### 4. List Storage Resources
Get all storage resources (S3, Azure Storage, GCP Cloud Storage).

**Endpoint:** `GET /accounts/{account_id}/storage`

**Query Parameters:**
- `cloud_provider` (optional): `aws`, `azure`, or `gcp`
- `region` (optional): Filter by region
- `limit` (optional): Max results

**Example Request:**
```bash
curl -X GET "http://localhost:8000/api/v1/inventory/accounts/1/storage"
```

**Response:**
```json
{
  "count": 15,
  "resources": [
    {
      "id": 50,
      "cloud_provider": "aws",
      "resource_id": "my-bucket",
      "resource_name": "my-bucket",
      "region": "us-east-1",
      "tags": {"Type": "backup"}
    }
  ]
}
```

---

### 5. List Databases
Get all database instances (RDS, Azure CosmosDB, GCP Cloud SQL).

**Endpoint:** `GET /accounts/{account_id}/databases`

**Query Parameters:**
- `cloud_provider` (optional): `aws`, `azure`, or `gcp`
- `state` (optional): `running`, `stopped`, etc.
- `region` (optional): Filter by region
- `limit` (optional): Max results

**Example Request:**
```bash
curl -X GET "http://localhost:8000/api/v1/inventory/accounts/1/databases?state=running"
```

---

### 6. List Network Resources
Get all network resources (VPCs, Security Groups, Load Balancers).

**Endpoint:** `GET /accounts/{account_id}/network`

**Query Parameters:**
- `cloud_provider` (optional): `aws`, `azure`, or `gcp`
- `resource_type` (optional): `virtual_network`, `security_group`, `load_balancer`
- `region` (optional): Filter by region
- `limit` (optional): Max results

**Example Request:**
```bash
curl -X GET "http://localhost:8000/api/v1/inventory/accounts/1/network?resource_type=security_group"
```

---

### 7. Get Resource Details
Get detailed information about a specific resource.

**Endpoint:** `GET /accounts/{account_id}/resources/{resource_id}`

**Example Request:**
```bash
curl -X GET "http://localhost:8000/api/v1/inventory/accounts/1/resources/5"
```

**Response:**
```json
{
  "id": 5,
  "cloud_provider": "aws",
  "resource_type": "compute_instance",
  "resource_id": "i-001",
  "resource_name": "web-server-1",
  "region": "us-east-1",
  "availability_zone": "us-east-1a",
  "state": "running",
  "resource_data": {
    "InstanceType": "t3.micro",
    "ImageId": "ami-001",
    "SubnetId": "subnet-001",
    "KeyName": "my-key",
    "VpcId": "vpc-001"
  },
  "tags": {
    "Environment": "Production",
    "Team": "Backend"
  },
  "estimated_monthly_cost": 15.50,
  "discovered_at": "2025-12-23T10:00:00Z",
  "last_scanned": "2025-12-23T10:30:00Z",
  "created_at": "2025-12-23T10:00:00Z"
}
```

---

### 8. EC2 Instances (AWS-Optimized)
Get EC2 instances with AWS-specific fields.

**Endpoint:** `GET /accounts/{account_id}/ec2`

**Query Parameters:**
- `state` (optional): `running`, `stopped`, etc.
- `region` (optional): Filter by region
- `limit` (optional): Max results

**Example Request:**
```bash
curl -X GET "http://localhost:8000/api/v1/inventory/accounts/1/ec2?state=running"
```

**Response:**
```json
{
  "count": 20,
  "resources": [
    {
      "id": 1,
      "instance_id": "i-001",
      "instance_name": "web-server",
      "instance_type": "t3.micro",
      "state": "running",
      "region": "us-east-1",
      "availability_zone": "us-east-1a",
      "public_ip": "54.1.2.3",
      "private_ip": "10.0.1.5",
      "vpc_id": "vpc-001",
      "tags": {"Environment": "prod"}
    }
  ]
}
```

---

### 9. S3 Buckets (AWS-Optimized)
Get S3 buckets with AWS-specific fields.

**Endpoint:** `GET /accounts/{account_id}/s3`

**Query Parameters:**
- `region` (optional): Filter by region
- `encryption_enabled` (optional): Filter by encryption status (true/false)
- `limit` (optional): Max results

**Example Request:**
```bash
curl -X GET "http://localhost:8000/api/v1/inventory/accounts/1/s3?encryption_enabled=true"
```

**Response:**
```json
{
  "count": 8,
  "resources": [
    {
      "id": 50,
      "bucket_name": "my-bucket",
      "region": "us-east-1",
      "creation_date": "2024-01-15T10:00:00Z",
      "versioning_enabled": true,
      "encryption_enabled": true,
      "block_public_acls": true,
      "tags": {"Type": "backup"}
    }
  ]
}
```

---

### 10. Trigger Inventory Sync
Trigger background discovery of cloud resources for an account.

**Endpoint:** `POST /accounts/{account_id}/sync`

**Example Request:**
```bash
curl -X POST "http://localhost:8000/api/v1/inventory/accounts/1/sync"
```

**Response:**
```json
{
  "status": "sync_triggered",
  "account_id": 1,
  "message": "Inventory discovery started in background"
}
```

---

## Resource Types

Universal resource types across all clouds:

| Type | Description | AWS | Azure | GCP |
|------|-------------|-----|-------|-----|
| `compute_instance` | VMs/Instances | EC2 | VM | Compute Engine |
| `object_storage` | Object storage | S3 | Blob Storage | Cloud Storage |
| `database` | Databases | RDS | CosmosDB | Cloud SQL |
| `virtual_network` | Networks | VPC | VNet | VPC |
| `security_group` | Security rules | SG | NSG | Firewall Rules |
| `load_balancer` | Load balancing | ELB | LB | Cloud LB |
| `container_cluster` | Kubernetes | EKS | AKS | GKE |
| `serverless_function` | Functions | Lambda | Functions | Cloud Functions |
| `identity_role` | IAM roles | IAM Role | Role | Custom Role |

---

## State Values

Resource states are normalized across clouds:

- `running` - Resource is active/online
- `stopped` - Resource is stopped but exists
- `pending` - Resource is being created
- `terminated` - Resource is deleted
- `failed` - Resource creation failed
- `unknown` - State is unknown

---

## Example Usage Scenarios

### 1. Find all stopped EC2 instances
```bash
curl -X GET "http://localhost:8000/api/v1/inventory/accounts/1/ec2?state=stopped"
```

### 2. Find unencrypted S3 buckets
```bash
curl -X GET "http://localhost:8000/api/v1/inventory/accounts/1/s3?encryption_enabled=false"
```

### 3. Get all resources across all clouds
```bash
curl -X GET "http://localhost:8000/api/v1/inventory/accounts/1/resources?limit=500"
```

### 4. Get resources in specific region
```bash
curl -X GET "http://localhost:8000/api/v1/inventory/accounts/1/resources?region=us-east-1&limit=100"
```

### 5. Get inventory statistics
```bash
curl -X GET "http://localhost:8000/api/v1/inventory/accounts/1/summary"
```

---

## Error Responses

### 404 Not Found
```json
{
  "detail": "Account 999 not found"
}
```

### 500 Internal Server Error
```json
{
  "detail": "Error listing resources: database connection error"
}
```

---

## Rate Limiting
- No rate limits currently enforced
- Recommended: Implement rate limiting for production

---

## Pagination
Use `limit` and `offset` for pagination:
```bash
# Get page 1 (50 items)
/accounts/1/resources?limit=50&offset=0

# Get page 2 (50 items)
/accounts/1/resources?limit=50&offset=50

# Get page 3 (50 items)
/accounts/1/resources?limit=50&offset=100
```

---

## Filtering Examples

### Find all production resources
```bash
curl -X GET "http://localhost:8000/api/v1/inventory/accounts/1/resources" \
  -H "Tags: Environment:Production"
```

### Find AWS resources running in us-west-2
```bash
curl -X GET "http://localhost:8000/api/v1/inventory/accounts/1/resources?cloud_provider=aws&region=us-west-2"
```

### Find all Azure storage resources
```bash
curl -X GET "http://localhost:8000/api/v1/inventory/accounts/1/storage?cloud_provider=azure"
```

---

## Future Enhancements

- [ ] Export to CSV
- [ ] Cost analysis and estimation
- [ ] Compliance checking
- [ ] Resource recommendations
- [ ] Historical tracking
- [ ] Resource relationships/dependencies
- [ ] WebSocket for real-time updates
