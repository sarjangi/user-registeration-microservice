# src/services/verification_strategy.py
from abc import ABC, abstractmethod
from typing import Optional
import logging
import secrets
import bcrypt
from twilio.rest import Client
from email.mime.text import MIMEText
import smtplib
from ..core.setting import settings
from ..core.exceptions import ExternalServiceError
from ..utils.redis_client import redis
from ..utils.security import secure_compare
import asyncio
from redis.asyncio import Redis
logger = logging.getLogger(__name__)

class VerificationStrategy(ABC):
    @abstractmethod
    async def send_code(self, user_id: str, contact_info: str) -> bool:
        """MUST be implemented by subclasses"""
        raise NotImplementedError
    
    @abstractmethod
    async def verify_code(self, user_id: str, code: str) -> bool:
        """MUST be implemented by subclasses"""
        raise NotImplementedError

class SMSVerificationStrategy(VerificationStrategy):
    def __init__(self,redis_client: Redis):
        self.enabled = settings.SMS_VERIFICATION_ENABLED
        self.client = None
        self.redis = redis_client
        if self.enabled:
            self.client = Client(
                settings.TWILIO_ACCOUNT_SID,
                settings.TWILIO_AUTH_TOKEN
            )

    async def send_code(self, user_id: str, contact_info: str) -> bool:
        if not self.enabled:
            logger.info("SMS verification is disabled")
            raise ExternalServiceError("SMS verification is disabled")

        try:
            # Generate and store code
            code = secrets.token_hex(3).upper()[:6]  # 6-digit code
            hashed_code = bcrypt.hashpw(code.encode(), bcrypt.gensalt()).decode()
            
            await self.redis.setex(
                f"sms_verify:{user_id}",
                settings.VERIFICATION_CODE_TTL_MINUTES,
                hashed_code
            )
            
            # Use a thread pool executor for synchronous Twilio calls
            def _send_sms():
                return self.client.messages.create(
                    body=settings.SMS_VERIFICATION_TEMPLATE.format(code=code),
                    from_=settings.TWILIO_PHONE_NUMBER,
                    to=contact_info
                )

            loop = asyncio.get_running_loop()
            message = await loop.run_in_executor(None, _send_sms)
            return code if message.sid else None
            
        except Exception as e:
            logger.error(f"SMS verification failed: {str(e)}")
            raise ExternalServiceError("Failed to send SMS verification")

    async def verify_code(self, user_id: str, code: str) -> bool:
        stored_hash = await self.redis.get(f"sms_verify:{user_id}")
        if not stored_hash:
            return False
        return secure_compare(code.encode(), stored_hash.encode())

class EmailVerificationStrategy(VerificationStrategy):
    def __init__(self, redis_client: Redis):
        self.enabled = settings.EMAIL_VERIFICATION_ENABLED
        self.redis = redis_client
    async def send_code(self, user_id: str, contact_info: str) -> bool:
        if not self.enabled:
            logger.info("Email verification is disabled")
            return False

        try:
            # Generate and store code
            code = secrets.token_hex(3).upper()[:6]  # 6-digit code
            hashed_code = bcrypt.hashpw(code.encode(), bcrypt.gensalt()).decode()
            
            await self.redis.set(
                name=f"sms_verify:{user_id}",
                value=hashed_code,
                ex=settings.VERIFICATION_CODE_TTL_MINUTES
            )
            
            # Send Email
            msg = MIMEText(settings.EMAIL_VERIFICATION_TEMPLATE.format(code=code))
            msg["Subject"] = settings.EMAIL_VERIFICATION_SUBJECT
            msg["From"] = settings.SMTP_USERNAME
            msg["To"] = contact_info
            
            with smtplib.SMTP(settings.SMTP_SERVER, settings.SMTP_PORT) as server:
                server.starttls()
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.send_message(msg)
            return True
        except Exception as e:
            logger.error(f"Email verification failed: {str(e)}")
            raise ExternalServiceError("Failed to send email verification")

    async def verify_code(self, user_id: str, code: str) -> bool:
        stored_hash = await self.redis.get(f"email_verify:{user_id}")
        if not stored_hash:
            return False
        return secure_compare(code.encode(), stored_hash.encode())

class IDVerificationStrategy(VerificationStrategy):
    """Placeholder for future ID verification"""
    def __init__(self, redis_client: Redis):
        self.enabled = settings.ID_VERIFICATION_ENABLED
        self.redis = redis_client
    async def send_code(self, user_id: str, id_info: str) -> bool:
        logger.warning("ID verification not implemented yet")
        return False

    async def verify_code(self, user_id: str, code: str) -> bool:
        logger.warning("ID verification not implemented yet")
        return False