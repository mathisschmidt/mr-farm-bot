#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CORE_DIR="$SCRIPT_DIR/../../core"

cd "$CORE_DIR"

echo "Checking core container status..."
docker compose ps --format "table {{.Name}}\t{{.Status}}"

echo ""
echo "Starting any stopped containers..."
docker compose start

echo ""
echo "Done."
docker compose ps --format "table {{.Name}}\t{{.Status}}"
