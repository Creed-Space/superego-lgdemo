"""
Email service for sending notifications via SendGrid.
"""
import os
import logging
import ssl
from typing import List, Dict, Any, Optional
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, From, To, Subject, PlainTextContent, HtmlContent, TemplateId, Personalization

# Configure logging
logger = logging.getLogger(__name__)

# Remove unsafe global SSL context modification
# ssl._create_default_https_context = ssl._create_unverified_context

# Constants
SENDGRID_API_KEY_ENV = "SENDGRID_API_KEY"
DEFAULT_FROM_EMAIL = os.getenv("SENDGRID_FROM_EMAIL", "noreply@superego.ai")
DEFAULT_FROM_NAME = os.getenv("SENDGRID_FROM_NAME", "Superego AI")

# Templates
TEMPLATE_CONSTITUTION_APPROVED = os.getenv("SENDGRID_TEMPLATE_APPROVED", "d-constitution-approved-template-id")
TEMPLATE_CONSTITUTION_REJECTED = os.getenv("SENDGRID_TEMPLATE_REJECTED", "d-constitution-rejected-template-id")
TEMPLATE_WELCOME = os.getenv("SENDGRID_TEMPLATE_WELCOME", "d-welcome-template-id")
TEMPLATE_NOTIFICATION = os.getenv("SENDGRID_TEMPLATE_NOTIFICATION", "d-notification-template-id")


class EmailService:
    """Email service for sending notifications via SendGrid."""
    
    def __init__(self):
        """Initialize the email service."""
        self.api_key = os.getenv(SENDGRID_API_KEY_ENV)
        self.client = None
        self.from_email = DEFAULT_FROM_EMAIL
        self.from_name = DEFAULT_FROM_NAME
        self.verify_ssl = not os.getenv("PYTHONHTTPSVERIFY", "1") == "0"
        
        if not self.api_key:
            logger.warning(f"{SENDGRID_API_KEY_ENV} environment variable not set. Email service will not function.")
        else:
            try:
                # Create client with proper SSL verification settings
                self.client = SendGridAPIClient(api_key=self.api_key)
                if not self.verify_ssl:
                    logger.warning("SSL verification is disabled. This is not recommended for production.")
                    self.client.client.verify = False
                logger.info("SendGrid client initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize SendGrid client: {e}")
                self.client = None
    
    def is_configured(self) -> bool:
        """Check if the email service is properly configured."""
        return self.client is not None and bool(self.api_key)

    async def send_email(
        self, 
        to_email: str,
        subject: str,
        plain_text: str,
        html_content: Optional[str] = None,
        template_id: Optional[str] = None,
        dynamic_template_data: Optional[Dict[str, Any]] = None,
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
        cc: Optional[List[str]] = None,
        bcc: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Send an email using SendGrid.
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            plain_text: Plain text content
            html_content: HTML content (optional)
            template_id: SendGrid template ID (optional)
            dynamic_template_data: Data for template personalization (optional)
            from_email: Sender email address (optional, uses default if not provided)
            from_name: Sender name (optional, uses default if not provided)
            cc: Carbon copy recipients (optional)
            bcc: Blind carbon copy recipients (optional)
            
        Returns:
            Dict containing status and message
        """
        if not self.is_configured():
            logger.error("Email service not properly configured. Email not sent.")
            return {"status": "error", "message": "Email service not configured"}
        
        try:
            # Set up the message
            message = Mail()
            
            # Set from address
            message.from_email = From(
                email=from_email or self.from_email,
                name=from_name or self.from_name
            )
            
            # Add recipient
            message.to = [To(email=to_email)]
            
            # Set subject and content for non-template emails
            if not template_id:
                message.subject = Subject(subject)
                message.plain_content = PlainTextContent(plain_text)
                if html_content:
                    message.html_content = HtmlContent(html_content)
            else:
                # Use template
                message.template_id = TemplateId(template_id)
                
                # Add personalization with dynamic template data
                personalization = Personalization()
                personalization.add_to(To(email=to_email))
                
                if dynamic_template_data:
                    personalization.dynamic_template_data = dynamic_template_data
                
                message.add_personalization(personalization)
            
            # Add CC recipients if provided
            if cc:
                for cc_email in cc:
                    message.add_cc(cc_email)
            
            # Add BCC recipients if provided
            if bcc:
                for bcc_email in bcc:
                    message.add_bcc(bcc_email)
            
            # Send the email
            response = self.client.send(message)
            
            logger.info(f"Email sent to {to_email}, status code: {response.status_code}")
            return {
                "status": "success",
                "message": f"Email sent successfully to {to_email}",
                "status_code": response.status_code
            }
            
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {e}")
            return {"status": "error", "message": str(e)}

    async def send_constitution_approval_email(
        self, 
        to_email: str, 
        constitution_title: str,
        constitution_id: str,
        feedback: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Send an approval notification for a submitted constitution.
        
        Args:
            to_email: User's email address
            constitution_title: Title of the approved constitution
            constitution_id: ID of the constitution
            feedback: Optional feedback from reviewer
            
        Returns:
            Dict containing status and message
        """
        template_data = {
            "constitution_title": constitution_title,
            "constitution_id": constitution_id,
            "feedback": feedback or "Your constitution has been reviewed and approved.",
            "marketplace_url": f"/marketplace/constitutions/{constitution_id}"
        }
        
        return await self.send_email(
            to_email=to_email,
            subject=f"Constitution Approved: {constitution_title}",
            plain_text=f"Your constitution '{constitution_title}' has been approved.",
            template_id=TEMPLATE_CONSTITUTION_APPROVED,
            dynamic_template_data=template_data
        )

    async def send_constitution_rejection_email(
        self, 
        to_email: str, 
        constitution_title: str,
        reason: str
    ) -> Dict[str, Any]:
        """
        Send a rejection notification for a submitted constitution.
        
        Args:
            to_email: User's email address
            constitution_title: Title of the rejected constitution
            reason: Reason for rejection
            
        Returns:
            Dict containing status and message
        """
        template_data = {
            "constitution_title": constitution_title,
            "rejection_reason": reason,
            "support_email": "support@superego.ai"
        }
        
        return await self.send_email(
            to_email=to_email,
            subject=f"Constitution Submission Review: {constitution_title}",
            plain_text=f"We've reviewed your constitution '{constitution_title}' and cannot approve it at this time. Reason: {reason}",
            template_id=TEMPLATE_CONSTITUTION_REJECTED,
            dynamic_template_data=template_data
        )

    async def send_welcome_email(self, to_email: str, username: Optional[str] = None) -> Dict[str, Any]:
        """
        Send a welcome email to a new user.
        
        Args:
            to_email: User's email address
            username: Optional username
            
        Returns:
            Dict containing status and message
        """
        template_data = {
            "username": username or to_email.split('@')[0],
            "app_url": "https://superego.ai",
            "help_url": "https://superego.ai/help"
        }
        
        return await self.send_email(
            to_email=to_email,
            subject="Welcome to Superego Constitutional Marketplace",
            plain_text="Welcome to Superego! Thank you for joining our platform.",
            template_id=TEMPLATE_WELCOME,
            dynamic_template_data=template_data
        )

    async def send_notification_email(
        self, 
        to_email: str,
        subject: str,
        message: str,
        action_url: Optional[str] = None,
        action_text: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Send a general notification email.
        
        Args:
            to_email: User's email address
            subject: Email subject
            message: Notification message
            action_url: Optional URL for call-to-action button
            action_text: Optional text for call-to-action button
            
        Returns:
            Dict containing status and message
        """
        template_data = {
            "subject": subject,
            "message": message,
            "action_url": action_url,
            "action_text": action_text
        }
        
        return await self.send_email(
            to_email=to_email,
            subject=subject,
            plain_text=message,
            template_id=TEMPLATE_NOTIFICATION,
            dynamic_template_data=template_data
        )


# Create a singleton instance
email_service = EmailService() 