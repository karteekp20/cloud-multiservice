#!/bin/bash
# Start all services with Docker Compose

set -e

echo "🚀 Starting Cloud Multiservice Architecture..."
echo ""

# Check if docker-compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ docker-compose not found. Please install Docker."
    exit 1
fi

# Check if docker is running
if ! docker info &> /dev/null; then
    echo "❌ Docker daemon is not running."
    exit 1
fi

# Navigate to project root
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_ROOT"

echo "📦 Building images..."
docker-compose build --no-cache

echo ""
echo "🐳 Starting containers..."
docker-compose up -d

echo ""
echo "⏳ Waiting for services to be ready..."
sleep 5

echo ""
echo "✓ Services started!"
echo ""
echo "📋 Service Status:"
docker-compose ps

echo ""
echo "🔗 Access points:"
echo "  • API Gateway:       http://localhost:8000"
echo "  • Account Service:   http://localhost:8001"
echo "  • Auth Service:      http://localhost:8002"
echo "  • Notification:      http://localhost:8003"
echo ""
echo "📊 Databases:"
echo "  • PostgreSQL: localhost:5432 (user: user, pass: password, db: cloud_db)"
echo "  • Redis:      localhost:6379"
echo ""
echo "💡 Next steps:"
echo "  • Test health: curl http://localhost:8000/health"
echo "  • View logs:   docker-compose logs -f"
echo "  • Stop:        docker-compose down"
