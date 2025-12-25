#!/bin/bash
# Stop all services

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_ROOT"

echo "🛑 Stopping services..."
docker-compose down

echo "✓ Services stopped"
echo ""
echo "To remove volumes and data:"
echo "  docker-compose down -v"
