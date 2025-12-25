#!/bin/bash
# View service logs

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_ROOT"

if [ "$1" == "" ]; then
    echo "🔍 Viewing logs for all services..."
    docker-compose logs -f
else
    echo "🔍 Viewing logs for $1..."
    docker-compose logs -f "$1"
fi
