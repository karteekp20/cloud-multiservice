# Inventory Web Integration Guide

This guide explains how to integrate the Inventory API with your web frontend (Svelte, React, Vue, etc.).

## API Endpoints Available

All inventory data is available via REST API:

```
GET  /api/v1/inventory/accounts/{account_id}/resources
GET  /api/v1/inventory/accounts/{account_id}/summary
GET  /api/v1/inventory/accounts/{account_id}/compute
GET  /api/v1/inventory/accounts/{account_id}/storage
GET  /api/v1/inventory/accounts/{account_id}/databases
GET  /api/v1/inventory/accounts/{account_id}/network
GET  /api/v1/inventory/accounts/{account_id}/resources/{resource_id}
GET  /api/v1/inventory/accounts/{account_id}/ec2
GET  /api/v1/inventory/accounts/{account_id}/s3
POST /api/v1/inventory/accounts/{account_id}/sync
```

Full documentation: See `INVENTORY_API.md`

---

## Frontend Examples

### Example 1: Svelte Component (Basic Dashboard)

```svelte
<!-- src/pages/Inventory.svelte -->
<script>
  import { onMount } from 'svelte';
  
  let accountId = 1;
  let resources = [];
  let summary = null;
  let loading = true;
  let error = null;
  
  onMount(async () => {
    await loadData();
  });
  
  async function loadData() {
    try {
      loading = true;
      error = null;
      
      // Load summary
      const summaryRes = await fetch(
        `/api/v1/inventory/accounts/${accountId}/summary`
      );
      summary = await summaryRes.json();
      
      // Load resources
      const resourcesRes = await fetch(
        `/api/v1/inventory/accounts/${accountId}/resources?limit=50`
      );
      resources = (await resourcesRes.json()).resources;
    } catch (err) {
      error = err.message;
    } finally {
      loading = false;
    }
  }
  
  async function refreshInventory() {
    await fetch(
      `/api/v1/inventory/accounts/${accountId}/sync`,
      { method: 'POST' }
    );
    alert('Inventory sync started');
  }
</script>

<div class="inventory-container">
  <h1>Cloud Inventory</h1>
  
  {#if error}
    <div class="alert alert-error">{error}</div>
  {/if}
  
  {#if loading}
    <p>Loading inventory...</p>
  {:else if summary}
    <!-- Summary Cards -->
    <div class="summary-grid">
      <div class="card">
        <h3>Total Resources</h3>
        <p class="metric">{summary.total_resources}</p>
      </div>
      
      <div class="card">
        <h3>By Cloud</h3>
        {#each Object.entries(summary.by_cloud) as [cloud, count]}
          <p>{cloud}: {count}</p>
        {/each}
      </div>
      
      <div class="card">
        <h3>Running vs Stopped</h3>
        <p>Running: {summary.by_state.running || 0}</p>
        <p>Stopped: {summary.by_state.stopped || 0}</p>
      </div>
    </div>
    
    <!-- Resources Table -->
    <div class="resources-section">
      <h2>Resources</h2>
      <button on:click={refreshInventory}>Refresh Inventory</button>
      
      <table>
        <thead>
          <tr>
            <th>Name</th>
            <th>Type</th>
            <th>Cloud</th>
            <th>Region</th>
            <th>State</th>
          </tr>
        </thead>
        <tbody>
          {#each resources as resource}
            <tr>
              <td>{resource.resource_name || resource.resource_id}</td>
              <td>{resource.resource_type}</td>
              <td>{resource.cloud_provider}</td>
              <td>{resource.region}</td>
              <td>
                <span class="state-badge state-{resource.state}">
                  {resource.state}
                </span>
              </td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  {/if}
</div>

<style>
  .summary-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
    gap: 20px;
    margin: 20px 0;
  }
  
  .card {
    border: 1px solid #ddd;
    border-radius: 8px;
    padding: 20px;
    background: #f9f9f9;
  }
  
  .metric {
    font-size: 2.5em;
    font-weight: bold;
    color: #0066cc;
  }
  
  table {
    width: 100%;
    border-collapse: collapse;
    margin-top: 20px;
  }
  
  th, td {
    padding: 12px;
    text-align: left;
    border-bottom: 1px solid #ddd;
  }
  
  th {
    background-color: #f5f5f5;
    font-weight: bold;
  }
  
  .state-running {
    background-color: #d4edda;
    color: #155724;
  }
  
  .state-stopped {
    background-color: #f8d7da;
    color: #721c24;
  }
  
  .state-pending {
    background-color: #fff3cd;
    color: #856404;
  }
</style>
```

---

### Example 2: React Hook for Inventory Data

```javascript
// src/hooks/useInventory.js
import { useState, useEffect } from 'react';

export function useInventory(accountId) {
  const [resources, setResources] = useState([]);
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  const loadData = async () => {
    try {
      setLoading(true);
      setError(null);
      
      // Load summary
      const summaryRes = await fetch(
        `/api/v1/inventory/accounts/${accountId}/summary`
      );
      setSummary(await summaryRes.json());
      
      // Load resources
      const resourcesRes = await fetch(
        `/api/v1/inventory/accounts/${accountId}/resources?limit=100`
      );
      const data = await resourcesRes.json();
      setResources(data.resources);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };
  
  useEffect(() => {
    loadData();
  }, [accountId]);
  
  const refresh = async () => {
    await fetch(`/api/v1/inventory/accounts/${accountId}/sync`, {
      method: 'POST'
    });
    // Reload after sync
    setTimeout(loadData, 2000);
  };
  
  return { resources, summary, loading, error, refresh };
}

// Usage in component:
// const { resources, summary, loading } = useInventory(accountId);
```

---

### Example 3: Vue Component for Resource Filtering

```vue
<!-- src/components/InventoryTable.vue -->
<template>
  <div class="inventory-table">
    <h2>Cloud Resources</h2>
    
    <!-- Filters -->
    <div class="filters">
      <select v-model="filters.cloudProvider">
        <option value="">All Clouds</option>
        <option value="aws">AWS</option>
        <option value="azure">Azure</option>
        <option value="gcp">GCP</option>
      </select>
      
      <select v-model="filters.resourceType">
        <option value="">All Types</option>
        <option value="compute_instance">Compute</option>
        <option value="object_storage">Storage</option>
        <option value="database">Database</option>
      </select>
      
      <select v-model="filters.state">
        <option value="">All States</option>
        <option value="running">Running</option>
        <option value="stopped">Stopped</option>
      </select>
    </div>
    
    <!-- Resources Table -->
    <table v-if="filteredResources.length">
      <thead>
        <tr>
          <th>Name</th>
          <th>Type</th>
          <th>Cloud</th>
          <th>Region</th>
          <th>State</th>
          <th>Discovered</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="resource in filteredResources" :key="resource.id">
          <td>{{ resource.resource_name || resource.resource_id }}</td>
          <td>{{ resource.resource_type }}</td>
          <td>{{ resource.cloud_provider }}</td>
          <td>{{ resource.region }}</td>
          <td>
            <span :class="['state-badge', `state-${resource.state}`]">
              {{ resource.state }}
            </span>
          </td>
          <td>{{ formatDate(resource.discovered_at) }}</td>
        </tr>
      </tbody>
    </table>
    <p v-else>No resources found</p>
  </div>
</template>

<script>
export default {
  props: {
    accountId: Number
  },
  data() {
    return {
      resources: [],
      filters: {
        cloudProvider: '',
        resourceType: '',
        state: ''
      }
    };
  },
  computed: {
    filteredResources() {
      return this.resources.filter(r => {
        if (this.filters.cloudProvider && r.cloud_provider !== this.filters.cloudProvider) return false;
        if (this.filters.resourceType && r.resource_type !== this.filters.resourceType) return false;
        if (this.filters.state && r.state !== this.filters.state) return false;
        return true;
      });
    }
  },
  methods: {
    async loadResources() {
      const res = await fetch(
        `/api/v1/inventory/accounts/${this.accountId}/resources?limit=100`
      );
      const data = await res.json();
      this.resources = data.resources;
    },
    formatDate(date) {
      return new Date(date).toLocaleDateString();
    }
  },
  mounted() {
    this.loadResources();
  }
};
</script>

<style scoped>
.inventory-table {
  padding: 20px;
}

.filters {
  display: flex;
  gap: 10px;
  margin: 20px 0;
}

select {
  padding: 8px 12px;
  border: 1px solid #ddd;
  border-radius: 4px;
}

table {
  width: 100%;
  border-collapse: collapse;
}

th, td {
  padding: 12px;
  text-align: left;
  border-bottom: 1px solid #ddd;
}

th {
  background-color: #f5f5f5;
  font-weight: bold;
}

.state-badge {
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 0.85em;
  font-weight: bold;
}

.state-running {
  background-color: #d4edda;
  color: #155724;
}

.state-stopped {
  background-color: #f8d7da;
  color: #721c24;
}
</style>
```

---

## Setup Instructions

### 1. Backend API is Ready
The inventory API routes are already integrated in `/src/main.py`

### 2. Test the API

```bash
# Start the backend
cd account-service
source venv/bin/activate
python -m uvicorn src.main:app --reload

# Test an endpoint
curl http://localhost:8000/api/v1/inventory/accounts/1/summary
```

### 3. Display in Frontend

Choose your framework and use one of the examples above:

- **Svelte**: Use the Svelte component example
- **React**: Use the React hook example
- **Vue**: Use the Vue component example
- **Other**: Use the REST API directly

### 4. Add to Navigation

Add a link to your main navigation:

```html
<nav>
  <a href="/inventory">Cloud Inventory</a>
</nav>
```

---

## Common Integration Patterns

### Pattern 1: Load and Display Summary

```javascript
async function loadSummary(accountId) {
  const response = await fetch(
    `/api/v1/inventory/accounts/${accountId}/summary`
  );
  return response.json();
}

// In component
const summary = await loadSummary(1);
console.log(`Total resources: ${summary.total_resources}`);
console.log(`AWS resources: ${summary.by_cloud.aws}`);
```

### Pattern 2: Filter by Type

```javascript
async function getComputeInstances(accountId) {
  const response = await fetch(
    `/api/v1/inventory/accounts/${accountId}/compute`
  );
  return (await response.json()).resources;
}
```

### Pattern 3: Real-time Updates

```javascript
// Refresh every 30 seconds
setInterval(async () => {
  const summary = await loadSummary(accountId);
  updateUI(summary);
}, 30000);
```

### Pattern 4: Search and Filter

```javascript
async function searchResources(accountId, filters) {
  let url = `/api/v1/inventory/accounts/${accountId}/resources?`;
  if (filters.cloud) url += `cloud_provider=${filters.cloud}&`;
  if (filters.type) url += `resource_type=${filters.type}&`;
  if (filters.state) url += `state=${filters.state}&`;
  if (filters.region) url += `region=${filters.region}&`;
  
  const response = await fetch(url);
  return (await response.json()).resources;
}
```

---

## Display Tips

### Show Resource Status
```javascript
const stateColors = {
  'running': '#28a745',    // green
  'stopped': '#dc3545',    // red
  'pending': '#ffc107',    // yellow
  'terminated': '#6c757d'  // gray
};
```

### Format Dates
```javascript
new Date(resource.discovered_at).toLocaleDateString('en-US', {
  year: 'numeric',
  month: 'short',
  day: 'numeric',
  hour: '2-digit',
  minute: '2-digit'
});
```

### Group by Cloud
```javascript
const grouped = resources.reduce((acc, r) => {
  if (!acc[r.cloud_provider]) acc[r.cloud_provider] = [];
  acc[r.cloud_provider].push(r);
  return acc;
}, {});
```

---

## Performance Optimization

### 1. Pagination
```javascript
// Load 50 items at a time
const limit = 50;
const page = 1;
const offset = (page - 1) * limit;

const url = `/api/v1/inventory/accounts/${accountId}/resources?limit=${limit}&offset=${offset}`;
```

### 2. Caching
```javascript
const cache = {};
async function getCachedResources(accountId) {
  if (!cache[accountId]) {
    cache[accountId] = await fetch(`/api/v1/inventory/accounts/${accountId}/resources`);
  }
  return cache[accountId];
}
```

### 3. Lazy Loading
```javascript
// Load compute instances on demand
async function loadComputeOnDemand() {
  if (!loadedCompute) {
    computeInstances = await fetch(`/api/v1/inventory/accounts/${accountId}/compute`);
    loadedCompute = true;
  }
}
```

---

## Next Steps

1. ✅ API routes created
2. Choose your frontend framework
3. Implement one of the example components
4. Test with sample data
5. Add pagination, filtering, and search
6. Deploy to production

---

## Troubleshooting

### API returns 404
- Check account_id is valid
- Ensure account has discovered resources

### Slow API response
- Use pagination with `limit` parameter
- Filter by `cloud_provider` to narrow results
- Use specialized endpoints (e.g., `/ec2` instead of `/resources`)

### No resources showing
- Call POST `/api/v1/inventory/accounts/{account_id}/sync` to trigger discovery
- Wait 30-60 seconds for discovery to complete
- Refresh the page

---

## API Response Examples

See `INVENTORY_API.md` for detailed response formats and examples.
