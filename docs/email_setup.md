# Email Service Setup (SendGrid)

This document explains how to set up and configure the email service for sending notifications using SendGrid.

## Overview

The application uses SendGrid to send various email notifications:
- Constitution submission confirmations
- Constitution approval notifications
- Constitution rejection notifications
- Welcome emails
- General notifications

## Setup Instructions

### 1. Create a SendGrid Account

1. Sign up for a SendGrid account at [https://sendgrid.com/](https://sendgrid.com/)
2. Verify your account and complete the setup process

### 2. Create an API Key

1. In your SendGrid dashboard, navigate to **Settings** → **API Keys**
2. Click **Create API Key**
3. Name it something descriptive (e.g., "Superego Constitutional Marketplace")
4. Choose "Full Access" or select specific permissions (at minimum, you need "Mail Send" permissions)
5. Click **Create & View**
6. **IMPORTANT**: Copy the API key shown - it will only be displayed once!

### 3. Verify a Sender Identity (CRITICAL)

This step is **required** for emails to be sent successfully:

1. Navigate to **Settings** → **Sender Authentication**
2. Choose either "Single Sender Verification" or "Domain Authentication" (recommended for production)
3. Follow the steps to verify your email or domain
4. **IMPORTANT**: The `SENDGRID_FROM_EMAIL` environment variable must use a verified email address or domain

### 4. Create Email Templates (Optional but Recommended)

For consistent branding and easier maintenance, create dynamic templates:

1. Navigate to **Email API** → **Dynamic Templates**
2. Click **Create a Dynamic Template**
3. Name each template descriptively (e.g., "Constitution Approval", "Constitution Rejection")
4. Use the template editor to design your emails
5. Save the template ID for each template

#### Required Templates
- Constitution Approval Template
- Constitution Rejection Template
- Welcome Template
- Notification Template

### 5. Configure Environment Variables

Add the following variables to your `.env` file:

```
# SendGrid Email Configuration
SENDGRID_API_KEY=SG.your_api_key_here
SENDGRID_FROM_EMAIL=your.verified@email.com
SENDGRID_FROM_NAME=Your App Name

# SendGrid Email Templates
SENDGRID_TEMPLATE_APPROVED=d-your-template-id-here
SENDGRID_TEMPLATE_REJECTED=d-your-template-id-here
SENDGRID_TEMPLATE_WELCOME=d-your-template-id-here
SENDGRID_TEMPLATE_NOTIFICATION=d-your-template-id-here
```

### 6. Template Variables

When designing your templates in SendGrid, use the following dynamic variables:

#### Constitution Approval Template
- `{{constitution_title}}` - The title of the approved constitution
- `{{constitution_id}}` - The ID of the constitution
- `{{feedback}}` - Feedback from the reviewer
- `{{marketplace_url}}` - URL to view the constitution

#### Constitution Rejection Template
- `{{constitution_title}}` - The title of the rejected constitution
- `{{rejection_reason}}` - Reason for rejection
- `{{support_email}}` - Support email address

#### Welcome Template
- `{{username}}` - User's name or email username
- `{{app_url}}` - Main application URL
- `{{help_url}}` - Help/documentation URL

#### Notification Template
- `{{subject}}` - Email subject
- `{{message}}` - Notification message
- `{{action_url}}` - URL for call-to-action button
- `{{action_text}}` - Text for call-to-action button

## Testing the Setup

To test if your email configuration is working correctly:

1. Submit a constitution through the frontend interface with your email address
2. Use the backend API to approve or reject the constitution
3. Check your inbox for the emails (also check spam/junk folders)

## Troubleshooting

### Common Error: HTTP Error 400: Bad Request

This is often caused by:
- **Unverified sender domain/email**: Ensure the `SENDGRID_FROM_EMAIL` is from a verified domain or is a verified single sender
- **API key permissions**: Make sure your API key has "Mail Send" permissions
- **New account limitations**: New SendGrid accounts may have sending limitations until you complete verification

### SSL Certificate Errors

If you see SSL certificate verification errors in development:
- The code includes a workaround using `ssl._create_unverified_context` 
- This is for development only and should not be used in production

### Email Not Received
- Check the application logs for any errors
- Verify your SendGrid API key is correct
- Ensure the sender email is verified in SendGrid
- Check your SendGrid dashboard for delivery statistics and Activity Feed

### Template Rendering Issues
- Ensure all required template variables are present in your templates
- Test the templates using SendGrid's testing tools

### API Key Issues
- Ensure the API key has the necessary permissions
- If the key may be compromised, generate a new one and update your configuration

## Production Considerations

For production environments:
1. Use domain authentication rather than single sender verification
2. Remove the SSL verification bypass code
3. Implement proper error handling and retries for failed email delivery
4. Consider setting up SendGrid event webhooks for delivery tracking 