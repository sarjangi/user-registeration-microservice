# src/models/user_status.py
from enum import Enum
from pydantic import BaseModel

class VerificationMethod(str, Enum):
    SMS = "sms"
    EMAIL = "email"
    ID = "id"

class UserStatus(str, Enum):
    PENDING = "pending"
    SMS_VERIFIED = "sms_verified"
    EMAIL_VERIFIED = "email_verified"
    COMPLETED = "completed"
    EXPIRED = "expired"

class UserVerification(BaseModel):
    user_id: str
    methods: dict[VerificationMethod, bool]
    status: UserStatus
    attempts: int = 0