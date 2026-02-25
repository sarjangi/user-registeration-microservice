from twilio.rest import Client
from email.mime.text import MIMEText
import smtplib
import logging
from ..core.setting import settings
from ..core.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)

class VerificationStrategy:
    """Base class for verification methods"""
    def send(self, contact_info: dict, code: str) -> bool:
        raise NotImplementedError

class SMSVerificationStrategy(VerificationStrategy):
    def __init__(self):
        if settings.SMS_VERIFICATION_ENABLED:
            self.client = Client(
                settings.TWILIO_ACCOUNT_SID,
                settings.TWILIO_AUTH_TOKEN
            )
    
    def send(self, contact_info: dict, code: str) -> bool:
        if not settings.SMS_VERIFICATION_ENABLED:
            logger.info("SMS verification is disabled")
            return False
            
        try:
            phone = contact_info['phone']
            message = self.client.messages.create(
                body=settings.SMS_VERIFICATION_TEMPLATE.format(code=code),
                from_=settings.TWILIO_PHONE_NUMBER,
                to=phone
            )
            return message.sid is not None
        except Exception as e:
            logger.error(f"SMS verification failed: {str(e)}")
            raise ExternalServiceError("Failed to send SMS verification")

class EmailVerificationStrategy(VerificationStrategy):
    def __init__(self):
        self.enabled = settings.EMAIL_VERIFICATION_ENABLED
    
    def send(self, contact_info: dict, code: str) -> bool:
        if not self.enabled:
            logger.info("Email verification is disabled")
            return False
            
        try:
            email = contact_info['email']
            msg = MIMEText(settings.EMAIL_VERIFICATION_TEMPLATE.format(code=code))
            msg["Subject"] = settings.EMAIL_VERIFICATION_SUBJECT
            msg["From"] = settings.SMTP_USERNAME
            msg["To"] = email
            
            with smtplib.SMTP(settings.SMTP_SERVER, settings.SMTP_PORT) as server:
                server.starttls()
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.send_message(msg)
            return True
        except Exception as e:
            logger.error(f"Email verification failed: {str(e)}")
            raise ExternalServiceError("Failed to send email verification")

class IDVerificationStrategy(VerificationStrategy):
    """Placeholder for future ID verification"""
    def send(self, contact_info: dict, code: str) -> bool:
        logger.warning("ID verification not implemented yet")
        return False

class VerificationService:
    def __init__(self):
        self.strategies = {
            'sms': SMSVerificationStrategy(),
            'email': EmailVerificationStrategy(),
            'id': IDVerificationStrategy()
        }
    
    def send_verification(self, contact_info: dict, code: str, method: str = 'auto'):
        """
        Send verification code using specified method
        :param method: 'auto' (detect from contact_info), 'sms', 'email', or 'id'
        """
        if method == 'auto':
            method = 'sms' if 'phone' in contact_info else 'email'
        
        strategy = self.strategies.get(method)
        if not strategy:
            raise ValueError(f"Invalid verification method: {method}")
        
        return strategy.send(contact_info, code)

    async def _handle_verification(self, data: dict):
        """Process verification request from queue"""
        try:
            success = self.send_verification(
                contact_info=data['contact_info'],
                code=data['code'],
                method=data.get('method', 'auto')
            )
            
            if not success:
                logger.error(f"Verification failed for {data['contact_info']}")
                raise ExternalServiceError("Verification delivery failed")
                
            return True
            
        except KeyError as e:
            logger.error(f"Invalid verification request: {str(e)}")
            raise ValueError("Missing required fields in verification request")