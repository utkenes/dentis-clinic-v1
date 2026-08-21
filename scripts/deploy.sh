#!/usr/bin/env bash
set -e

echo "=== Dentis Clinic Deployment Process ==="

# 1. Check environment variables
if [ "$ENVIRONMENT" = "production" ]; then
    if [ -z "$SECRET_KEY" ] || [ "$SECRET_KEY" = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7" ]; then
        echo "ERROR: SECRET_KEY must be set securely in production!"
        exit 1
    fi
fi

# 2. Migration-on-Deploy Strategy (Single Execution Before App Startup)
echo "Executing database migrations..."
cd backend
PYTHONPATH=. alembic upgrade head
echo "Database migrations completed successfully."

# 3. Start Backend Process
echo "Starting application server..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
