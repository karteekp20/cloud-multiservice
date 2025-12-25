# Compliance Module UI Components Specification

## Dashboard Layouts

### 1. Compliance Dashboard

#### Header Section
```
┌─────────────────────────────────────────────────────────────┐
│  Compliance Dashboard - AWS Account: prod-001               │
│  Last Updated: 2025-01-15 14:30 UTC                         │
│  [Refresh] [Export CSV] [Generate Report]                   │
└─────────────────────────────────────────────────────────────┘
```

#### KPI Cards Row
```
┌──────────────┬──────────────┬──────────────┬──────────────┐
│ Overall Score│ Frameworks   │ Critical     │ Pending      │
│   78.5%      │ Assessed: 5  │ Issues: 3    │ Controls: 12 │
│ ↑ 2.1% MoM   │              │ Red          │ Orange       │
└──────────────┴──────────────┴──────────────┴──────────────┘
```

#### Radar Chart (HIPAA Safeguards)
```
Component: RadarChart
Data Source: GET /api/v1/compliance/hipaa/{account_id}/safeguards

Series:
  - Technical Safeguards: 85%
  - Physical Safeguards: 72%
  - Administrative Safeguards: 90%

Chart Type: Radar/Spider
Color Scheme:
  - Excellent (>=90%): Green (#10B981)
  - Good (70-89%): Yellow (#F59E0B)
  - Poor (<70%): Red (#EF4444)
```

#### Donut Chart (HIPAA Controls Status)
```
Component: DonutChart
Data Source: GET /api/v1/compliance/hipaa/{account_id}/controls-status

Segments:
  - Implemented (78.6%): Blue (#3B82F6)
  - In-Progress (14.3%): Yellow (#FBBF24)
  - Not Started (7.1%): Red (#EF4444)

Center Text: "42 Controls Assessed"
```

#### Heatmap (5x5 Risk Assessment Matrix)
```
Component: Heatmap
Data Source: GET /api/v1/compliance/risk-matrix/{account_id}

Axes:
  - X: Likelihood (1=Unlikely to 5=Almost Certain)
  - Y: Impact (1=Minimal to 5=Catastrophic)

Color Scale:
  - Green: Risk < 8
  - Yellow: Risk 8-15
  - Orange: Risk 16-20
  - Red: Risk 21-25

Interaction:
  - Hover: Show threat examples
  - Click: Drill down to related vulnerabilities
```

#### Framework Score Cards
```
┌─────────────────────────────────────────────────────────────┐
│ HIPAA          │ PCI-DSS        │ SOC2           │ ISO27001   │
│ 78.5%          │ 82.1%          │ 71.3%          │ 85.2%      │
│ [Medium Risk]  │ [Low Risk]     │ [High Risk]    │ [Low Risk] │
│ [View Details] │ [View Details] │ [View Details] │ [Details]  │
└─────────────────────────────────────────────────────────────┘
```

#### Critical Findings Table
```
┌──────────────┬──────────────────────┬──────────┬─────────────┐
│ Control ID   │ Finding              │ Severity │ Framework   │
├──────────────┼──────────────────────┼──────────┼─────────────┤
│ HIPAA-003    │ Encryption not       │ Critical │ HIPAA       │
│              │ enabled on RDS       │          │             │
├──────────────┼──────────────────────┼──────────┼─────────────┤
│ PCI-DSS-002  │ IAM policy too       │ High     │ PCI-DSS     │
│              │ permissive           │          │             │
├──────────────┼──────────────────────┼──────────┼─────────────┤
│ SOC2-A-2     │ Incomplete logging   │ Medium   │ SOC2        │
│              │ of access events     │          │             │
└──────────────┴──────────────────────┴──────────┴─────────────┘
```

---

### 2. Vulnerability Dashboard

#### Severity Summary Cards
```
┌────────────┬────────────┬────────────┬────────────┐
│ Critical   │ High       │ Medium     │ Low        │
│ 2          │ 5          │ 12         │ 8          │
│ Red        │ Orange     │ Yellow     │ Green      │
│ [View All] │ [View All] │ [View All] │ [View All] │
└────────────┴────────────┴────────────┴────────────┘
```

#### Stacked Bar Chart (Severity by Department)
```
Component: StackedBarChart
Data Source: GET /api/v1/compliance/vulnerabilities/{account_id}

X-Axis: Department (Engineering, DevOps, Data, Security)
Y-Axis: Vulnerability Count

Stacks (bottom to top):
  - Critical: Red (#EF4444)
  - High: Orange (#F97316)
  - Medium: Yellow (#FBBF24)
  - Low: Green (#10B981)

Interaction:
  - Click bar: Filter table by department
  - Hover: Show exact counts
```

#### Remediation Trend Chart (Line Chart)
```
Component: LineChart
Data Source: GET /api/v1/compliance/vulnerabilities/{account_id}/trends

Two Lines:
  1. Open Vulnerabilities: Red line
     - Starting: 47 (30 days ago)
     - Current: 27 (today)
  
  2. Patched Vulnerabilities: Green line
     - Starting: 0
     - Current: 20

Y-Axis: Count
X-Axis: Date (30 days rolling window)

Trend Analysis: "Remediation rate: 66% in 30 days"
```

#### Vulnerability Aging Histogram
```
Component: Histogram/BarChart
Data Source: GET /api/v1/compliance/vulnerabilities/{account_id}/aging

Buckets:
  - 0-30 days: 8 (25%)
  - 30-60 days: 12 (38%)
  - 60-90 days: 7 (22%)
  - 90-180 days: 4 (12%)
  - 180+ days: 1 (3%)

Color: Gradient Red→Yellow→Green based on age

Insight: "Oldest vulnerability: 215 days unpatched"
```

#### Recent Vulnerabilities Table
```
┌──────────┬────────────┬──────────────┬──────────┬──────────────┐
│ Vuln ID  │ Asset      │ Title        │ Severity │ Discovered   │
├──────────┼────────────┼──────────────┼──────────┼──────────────┤
│ MISC-001 │ bucket-1   │ S3 Public    │ Critical │ 2 days ago   │
│          │ (S3)       │ Access       │ 🔴       │              │
├──────────┼────────────┼──────────────┼──────────┼──────────────┤
│ IAM-002  │ role-dev   │ Overly       │ High     │ 5 days ago   │
│          │ (IAM)      │ Permissive   │ 🟠       │              │
├──────────┼────────────┼──────────────┼──────────┼──────────────┤
│ ENC-003  │ db-prod-01 │ No Encrypt   │ High     │ 1 week ago   │
│          │ (RDS)      │ at Rest      │ 🟠       │              │
└──────────┴────────────┴──────────────┴──────────┴──────────────┘
```

---

### 3. AI Search Results Page

#### Search Bar
```
┌─────────────────────────────────────────────────────────────┐
│ 🔍 Search security issues...                                 │
│                                                              │
│ Example queries:                                             │
│ • Which HIPAA controls are failing?                          │
│ • Show critical IAM issues                                   │
│ • Unencrypted databases in India region                      │
└─────────────────────────────────────────────────────────────┘
```

#### Search Results Layout
```
Query: "Which HIPAA controls are failing?"
Confidence: 87.5% ⭐⭐⭐⭐

Results Grouped By Type:

[Compliance Controls] (3 results)
├─ HIPAA-003: Technical Safeguards - Encryption
│  Status: In-Progress
│  Impact: High
│  
├─ HIPAA-001: Administrative Safeguards
│  Status: Implemented
│  Impact: Medium

[Vulnerabilities] (5 results)
├─ RDS Encryption Not Enabled
│  Asset: db-prod-01
│  Severity: Critical
│
├─ S3 Bucket Public Access
│  Asset: config-bucket
│  Severity: Critical

[Recommendations] (2 results)
├─ Enable encryption at rest for all RDS
│  Priority: Critical
│  Effort: 2 hours
│
├─ Review IAM policies
│  Priority: High
│  Effort: 4 hours

[Actionable Insights]
• Your production environment has 3 critical issues
• RDS encryption is blocking HIPAA compliance
• Can achieve 90% compliance in 1 week
```

---

## Component React/Vue Specifications

### 1. Radar Chart Component

**Framework**: Chart.js / Recharts

```typescript
interface RadarChartProps {
  data: {
    labels: string[];
    datasets: Array<{
      label: string;
      data: number[];
      borderColor: string;
      backgroundColor: string;
      fill: boolean;
    }>;
  };
  title: string;
  dataSource: string;
  refreshInterval?: number;
}

// Data Format:
{
  labels: ['Technical', 'Physical', 'Administrative'],
  datasets: [{
    label: 'HIPAA Safeguards',
    data: [85, 72, 90],
    borderColor: '#3B82F6',
    backgroundColor: 'rgba(59, 130, 246, 0.1)'
  }]
}
```

### 2. Donut Chart Component

```typescript
interface DonutChartProps {
  data: {
    labels: string[];
    datasets: Array<{
      data: number[];
      backgroundColor: string[];
    }>;
  };
  title: string;
  centerText?: string;
  dataSource: string;
}

// Data Format:
{
  labels: ['Implemented', 'In-Progress', 'Not Started'],
  datasets: [{
    data: [33, 6, 3],
    backgroundColor: ['#3B82F6', '#FBBF24', '#EF4444']
  }]
}
```

### 3. Heatmap Component

```typescript
interface HeatmapProps {
  data: number[][];  // 5x5 matrix
  xLabels: string[]; // Likelihood
  yLabels: string[]; // Impact
  title: string;
  onCellClick?: (x: number, y: number) => void;
  colorScale?: 'risk' | 'probability' | 'custom';
}

// CSS Styling:
.heatmap-cell {
  cursor: pointer;
  transition: all 0.2s ease;
}

.heatmap-cell.risk-green { background: #10B981; }
.heatmap-cell.risk-yellow { background: #FBBF24; }
.heatmap-cell.risk-orange { background: #F97316; }
.heatmap-cell.risk-red { background: #EF4444; }
```

### 4. Stacked Bar Chart Component

```typescript
interface StackedBarChartProps {
  data: Array<{
    department: string;
    critical: number;
    high: number;
    medium: number;
    low: number;
  }>;
  title: string;
  onBarClick?: (department: string) => void;
}
```

### 5. Line Chart Component (Remediation Trend)

```typescript
interface LineChartProps {
  data: Array<{
    date: Date;
    open: number;
    patched: number;
  }>;
  title: string;
  yLabel: string;
  xLabel: string;
  showTrendline?: boolean;
}

// Colors:
open: '#EF4444'    // Red
patched: '#10B981' // Green
```

---

## CSS Classes and Styling

### Severity Badge
```css
.badge-critical { background: #FEE2E2; color: #DC2626; }
.badge-high { background: #FEF3C7; color: #D97706; }
.badge-medium { background: #FEF3C7; color: #F59E0B; }
.badge-low { background: #ECFDF5; color: #059669; }
```

### Control Status Badge
```css
.status-implemented { background: #DBEAFE; color: #1E40AF; }
.status-in-progress { background: #FEF3C7; color: #92400E; }
.status-not-started { background: #F3F4F6; color: #374151; }
.status-failed { background: #FEE2E2; color: #7F1D1D; }
```

### Framework Colors
```css
.framework-hipaa { border-left: 4px solid #8B5CF6; }
.framework-pci { border-left: 4px solid #EC4899; }
.framework-soc2 { border-left: 4px solid #06B6D4; }
.framework-iso { border-left: 4px solid #F59E0B; }
.framework-gdpr { border-left: 4px solid #3B82F6; }
.framework-ccpa { border-left: 4px solid #10B981; }
.framework-dpdpa { border-left: 4px solid #F97316; }
.framework-lgpd { border-left: 4px solid #8B5CF6; }
```

---

## Data Refresh and Updates

### Real-time Updates
```typescript
// WebSocket subscription for live updates
socket.on('compliance:assessment:updated', (data) => {
  updateComplianceDashboard(data);
});

socket.on('vulnerability:discovered', (data) => {
  showNotification(`Critical: ${data.title}`, 'critical');
});
```

### Polling Intervals
```typescript
// Dashboard data refresh
const REFRESH_INTERVALS = {
  compliance: 3600000,  // 1 hour
  vulnerabilities: 300000, // 5 minutes
  search: 30000,        // 30 seconds for ongoing tasks
  riskMatrix: 3600000   // 1 hour
};
```

---

## Export Functionality

### CSV Export Format

**Compliance Report:**
```csv
Control ID,Framework,Title,Status,Risk Level,Region,Last Checked,Implementation %
HIPAA-001,HIPAA,Administrative Safeguards,Implemented,Low,Global,2025-01-15,100%
HIPAA-003,HIPAA,Technical Safeguards,In-Progress,Medium,Global,2025-01-14,85%
```

**Vulnerability Report:**
```csv
Vuln ID,Asset Type,Asset Name,Title,Severity,Discovered,Status,Department
MISC-001,S3,bucket-1,Public Access,Critical,2025-01-13,Open,Engineering
ENC-003,RDS,db-prod-01,No Encryption,High,2025-01-08,Open,Data
```

---

## Mobile Responsive Design

### Breakpoints
```css
@media (max-width: 768px) {
  /* Stack cards vertically */
  .kpi-cards { flex-direction: column; }
  
  /* Hide detailed tables, show summary */
  .detailed-table { display: none; }
  .summary-cards { display: grid; }
  
  /* Adjust chart sizes */
  .chart-container { height: 300px; }
}
```

### Mobile Navigation
```
┌─────────────────────────┐
│ ☰ Menu  Compliance  🔍  │
├─────────────────────────┤
│ [Dashboard]             │
│ [Vulnerabilities]       │
│ [Search]                │
│ [Reports]               │
│ [Settings]              │
└─────────────────────────┘
```

---

## Accessibility Features

- **WCAG 2.1 AA Compliance**
- Alt text for all charts
- Keyboard navigation support
- Color contrast ratios >= 4.5:1
- Screen reader friendly labels
- Aria labels for interactive elements

```html
<div 
  role="figure"
  aria-label="HIPAA Safeguards Radar Chart showing Technical at 85%, Physical at 72%, Administrative at 90%"
>
  <!-- Radar chart -->
</div>
```
