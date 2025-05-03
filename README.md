# Superego Langgraph Demo with Email Integration

This project includes a backend server built with FastAPI and a frontend application built with Svelte. The system now includes SendGrid email integration for user notifications.

## Email Integration Status

The SendGrid email integration is fully implemented in the codebase and ready to use once proper sender verification is completed. See [Email Setup Documentation](docs/email_setup.md) for detailed instructions.

**Important**: Before emails can be sent successfully, you must:
1. Verify your sending domain or email in SendGrid 
2. Use that verified domain/email as the `SENDGRID_FROM_EMAIL` value

## Requirements

- Python 3.9+ 
- Node.js 16+ and npm (for frontend)

## Running the Project Locally

### 1. Backend Setup

In the project root directory:

```bash
# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create necessary directories
mkdir -p data/constitutions data/marketplace
```

#### Configure environment variables

Create a `.env` file in the project root with:

```
# SendGrid Email Configuration
SENDGRID_API_KEY=your_sendgrid_api_key_here
SENDGRID_FROM_EMAIL=your.verified@email.com
SENDGRID_FROM_NAME=Your Application Name

# Backend Configuration
ENCRYPTION_SECRET=your_encryption_secret_here
```

#### Start the backend server

```bash
# Make the run script executable
chmod +x run_server.sh

# Run the server
./run_server.sh
```

### 2. Frontend Setup

In the superego-frontend directory:

```bash
# Install dependencies
npm install

# Start the development server
npm run dev
```

## Email Notification Testing

To test email notifications:

1. Submit a constitution with your email address
2. Use the API to approve or reject the constitution:

```bash
# Approve a constitution
curl -X POST http://localhost:8000/api/marketplace/constitutions/{constitution_id}/approve \
  -H "Content-Type: application/json" \
  -d '{"feedback": "Your constitution has been approved!"}'

# Reject a constitution
curl -X POST http://localhost:8000/api/marketplace/constitutions/{constitution_id}/reject \
  -H "Content-Type: application/json" \
  -d '{"feedback": "Your constitution needs revision."}'
```

For detailed instructions on setting up and troubleshooting email functionality, see [Email Setup Documentation](docs/email_setup.md).