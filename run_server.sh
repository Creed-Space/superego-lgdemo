#!/bin/bash
# Script to run the backend server with proper environment setup

# Kill any existing processes on port 8000
echo "Checking for existing processes on port 8000..."
if [ "$(uname)" == "Darwin" ]; then
  # macOS
  lsof -ti:8000 | xargs kill -9 2>/dev/null
else
  # Linux
  fuser -k 8000/tcp 2>/dev/null
fi

# Activate virtual environment
source .venv/bin/activate

# Set required environment variables
export ENCRYPTION_SECRET="test_encryption_secret_key_for_local_development"
export SENDGRID_API_KEY="REDACTED-sendgrid-key-rotate"
# Use a verified domain/email address here
export SENDGRID_FROM_EMAIL="notifications@example.com"
export SENDGRID_FROM_NAME="Superego Constitution Testing"

# Disable SSL verification for testing purposes (NOT recommended for production)
export PYTHONHTTPSVERIFY=0

# Run the server
echo "Starting backend server..."
python backend_server_async.py 