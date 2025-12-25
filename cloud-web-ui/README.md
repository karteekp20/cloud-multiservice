# Cloud Web UI

Modern, responsive web UI for managing multi-cloud accounts, onboarding workflows, and resource discovery across AWS, Azure, and GCP.

## Features

- **Dashboard**: Overview of all cloud accounts and resources
- **Account Management**: View, create, update, and delete cloud accounts
- **Account Onboarding**: Step-by-step CloudFormation-based AWS account setup
- **Account Verification**: Real-time verification status tracking with resource discovery
- **Multi-Cloud Support**: AWS, Azure, and GCP
- **Real-time Status Tracking**: Monitor onboarding and verification status
- **Resource Discovery**: View discovered EC2, S3, RDS, VPCs and other resources
- **Responsive Design**: Works on desktop, tablet, and mobile

## Tech Stack

- **React 18** - UI Framework
- **TypeScript** - Type safety
- **Tailwind CSS** - Styling
- **Vite** - Build tool
- **Zustand** - State management
- **Axios** - HTTP client
- **Lucide React** - Icons

## Setup

### Prerequisites
- Node.js 16+ 
- npm or yarn

### Installation

```bash
# Install dependencies
npm install

# Create environment file
cp .env.example .env

# Update API URL if needed
# .env
REACT_APP_API_URL=http://localhost:8000
```

### Development

```bash
# Start development server
npm run dev

# The app will be available at http://localhost:5173
```

### Build

```bash
# Build for production
npm run build

# Preview production build
npm run preview
```

## Project Structure

```
src/
├── api/              # API client and endpoints
├── components/       # React components
│   ├── Layout.tsx   # Main layout wrapper
│   ├── Dashboard.tsx # Dashboard page
│   ├── AccountsList.tsx # Accounts listing
│   └── OnboardingModal.tsx # Onboarding form
├── store/           # Zustand state management
├── types/           # TypeScript types
├── App.tsx          # Main app component
├── main.tsx         # Entry point
└── index.css        # Global styles
```

## API Integration

The UI communicates with backend services via the API Gateway on port 8000. Individual services can also be accessed directly if needed.

### Service URLs

- **API Gateway**: `http://localhost:8000` - Main API endpoint (routes to services)
- **Account Service**: `http://localhost:8001` - Account & onboarding management
- **Auth Service**: `http://localhost:8002` - Authentication
- **Notification Service**: `http://localhost:8003` - Notifications

Update the `REACT_APP_API_*` environment variables if services are running on different addresses.

### Available Endpoints

- `GET /api/v1/accounts` - List all accounts
- `POST /api/v1/accounts` - Create new account
- `GET /api/v1/accounts/{id}` - Get account details
- `PUT /api/v1/accounts/{id}` - Update account
- `DELETE /api/v1/accounts/{id}` - Delete account
- `POST /api/v1/onboarding/aws/initiate` - Initiate AWS account onboarding
- `POST /api/v1/onboarding/aws/verify/{token}` - Verify AWS account with CloudFormation
- `GET /api/v1/accounts/{id}/resources` - List discovered resources
- `GET /api/v1/accounts/{id}/statistics` - Get account statistics

## Docker

### Build Image

```bash
docker build -t cloud-web-ui:latest .
```

### Run Container

```bash
docker run -p 3000:3000 \
  -e REACT_APP_API_GATEWAY_URL=http://localhost:8000 \
  -e REACT_APP_ACCOUNT_SERVICE_URL=http://localhost:8001 \
  -e REACT_APP_AUTH_SERVICE_URL=http://localhost:8002 \
  cloud-web-ui:latest
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `REACT_APP_API_GATEWAY_URL` | `http://localhost:8000` | API Gateway URL (main endpoint) |
| `REACT_APP_ACCOUNT_SERVICE_URL` | `http://localhost:8001` | Account Service URL |
| `REACT_APP_AUTH_SERVICE_URL` | `http://localhost:8002` | Auth Service URL |
| `REACT_APP_NOTIFICATION_SERVICE_URL` | `http://localhost:8003` | Notification Service URL |
| `REACT_APP_API_URL` | `http://localhost:8000` | Primary API URL (defaults to API Gateway) |
| `REACT_APP_ENV` | `development` | Environment (development/production) |
| `NODE_ENV` | `development` | Node environment |

## Component Examples

### Dashboard
Displays statistics and overview of all cloud accounts with onboarding/verification status.

### AccountsList
Shows all connected accounts with quick actions (view, onboard, verify, delete).

### OnboardingModal
Multi-step form for initiating cloud account onboarding with provider-specific fields (AWS account number, etc.).

### VerificationModal
Shows CloudFormation instructions and handles role ARN submission for account verification.

## State Management

Using Zustand for global state:

```typescript
// Using the accounts store
const { accounts, loading, error, fetchAccounts } = useAccountsStore()
```

## Styling

The UI uses Tailwind CSS with custom configuration. See `tailwind.config.js` for theme customization.

## Contributing

1. Create a feature branch
2. Make changes
3. Test locally
4. Submit pull request

## License

MIT
