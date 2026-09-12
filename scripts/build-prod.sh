#!/usr/bin/env bash
set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "Building React frontend for production..."
cd frontend
npm run build

echo "Copying static build to backend/app/static..."
rm -rf ../backend/app/static
mkdir -p ../backend/app/static
cp -r dist/* ../backend/app/static/

echo "Production build completed successfully! Backend can now serve frontend with SERVE_STATIC=True."
