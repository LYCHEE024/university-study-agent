"""
Email Service - Alibaba Cloud DirectMail
"""
import logging
import hmac
import hashlib
import base64
import urllib.parse
import uuid
from datetime import datetime
import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailService:
    """
    Email service using Alibaba Cloud DirectMail
    """

    def __init__(self):
        self.access_key_id = settings.OSS_ACCESS_KEY_ID
        self.access_key_secret = settings.OSS_ACCESS_KEY_SECRET
        self.region = getattr(settings, 'DIRECTMAIL_REGION', 'cn-hangzhou')
        self.sender_email = getattr(settings, 'SENDER_EMAIL', 'noreply@magic-study.cn')
        self.sender_name = getattr(settings, 'SENDER_NAME', 'Magic Learning')

        # DirectMail API endpoint
        self.endpoint = f"https://dm.aliyuncs.com"

    def _sign(self, params: dict) -> str:
        """Generate signature for Alibaba Cloud API"""
        # Sort parameters
        sorted_params = sorted(params.items())

        # Build canonicalized query string
        canonicalized = '&'.join([
            f"{urllib.parse.quote(k, safe='')}={urllib.parse.quote(str(v), safe='')}"
            for k, v in sorted_params
        ])

        # Build string to sign
        string_to_sign = f"POST&%2F&{urllib.parse.quote(canonicalized, safe='')}"

        # Calculate signature
        key = f"{self.access_key_secret}&"
        signature = base64.b64encode(
            hmac.new(
                key.encode('utf-8'),
                string_to_sign.encode('utf-8'),
                hashlib.sha1
            ).digest()
        ).decode('utf-8')

        return signature

    async def send_email(
        self,
        to_address: str,
        subject: str,
        html_body: str,
        text_body: str = None
    ) -> bool:
        """
        Send an email using Alibaba Cloud DirectMail

        Args:
            to_address: Recipient email address
            subject: Email subject
            html_body: HTML content of the email
            text_body: Plain text content (optional)

        Returns:
            True if email sent successfully, False otherwise
        """
        try:
            # Common parameters
            params = {
                'Format': 'JSON',
                'Version': '2015-11-23',
                'AccessKeyId': self.access_key_id,
                'SignatureMethod': 'HMAC-SHA1',
                'Timestamp': datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'),
                'SignatureVersion': '1.0',
                'SignatureNonce': str(uuid.uuid4()),
                'Action': 'SingleSendMail',
                'AccountName': self.sender_email,
                'ReplyToAddress': 'false',
                'AddressType': '1',
                'ToAddress': to_address,
                'FromAlias': self.sender_name,
                'Subject': subject,
                'HtmlBody': html_body,
            }

            if text_body:
                params['TextBody'] = text_body

            # Generate signature
            signature = self._sign(params)
            params['Signature'] = signature

            # Send request
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    self.endpoint,
                    data=params
                )

                if response.status_code == 200:
                    result = response.json()
                    if 'RequestId' in result:
                        logger.info(f"Email sent successfully to {to_address}, RequestId: {result['RequestId']}")
                        return True
                    else:
                        logger.error(f"DirectMail error: {result}")
                        return False
                else:
                    logger.error(f"DirectMail HTTP error: {response.status_code} - {response.text}")
                    return False

        except Exception as e:
            logger.error(f"Failed to send email: {str(e)}", exc_info=True)
            return False

    async def send_password_reset_email(
        self,
        to_address: str,
        reset_link: str,
        username: str = None
    ) -> bool:
        """
        Send password reset email

        Args:
            to_address: User's email address
            reset_link: Password reset link
            username: User's name (optional)

        Returns:
            True if email sent successfully
        """
        greeting = f"Hi {username}," if username else "Hi,"

        subject = "Reset Your Password - Magic Learning"

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: linear-gradient(135deg, #fbbf24, #f59e0b); padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                .header h1 {{ color: #1e293b; margin: 0; font-size: 24px; }}
                .content {{ background: #ffffff; padding: 30px; border: 1px solid #e2e8f0; }}
                .button {{ display: inline-block; background: linear-gradient(135deg, #fbbf24, #f59e0b); color: #1e293b; padding: 14px 30px; text-decoration: none; border-radius: 8px; font-weight: 700; margin: 20px 0; }}
                .footer {{ background: #f8fafc; padding: 20px; text-align: center; font-size: 12px; color: #64748b; border-radius: 0 0 10px 10px; }}
                .warning {{ background: #fef3c7; border-left: 4px solid #f59e0b; padding: 12px; margin: 20px 0; font-size: 14px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🔮 Magic Learning</h1>
                </div>
                <div class="content">
                    <p>{greeting}</p>
                    <p>We received a request to reset your password. Click the button below to create a new password:</p>

                    <p style="text-align: center;">
                        <a href="{reset_link}" class="button">Reset My Password</a>
                    </p>

                    <div class="warning">
                        ⏰ This link will expire in <strong>1 hour</strong>.
                    </div>

                    <p>If you didn't request this password reset, you can safely ignore this email. Your password will remain unchanged.</p>

                    <p>Best regards,<br>The Magic Learning Team</p>
                </div>
                <div class="footer">
                    <p>© 2024 Magic Learning. All rights reserved.</p>
                    <p>This email was sent to {to_address}</p>
                </div>
            </div>
        </body>
        </html>
        """

        text_body = f"""
{greeting}

We received a request to reset your password.

Click here to reset your password:
{reset_link}

This link will expire in 1 hour.

If you didn't request this password reset, you can safely ignore this email.

Best regards,
The Magic Learning Team
        """

        return await self.send_email(
            to_address=to_address,
            subject=subject,
            html_body=html_body,
            text_body=text_body
        )


# Singleton instance
email_service = EmailService()
