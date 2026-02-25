from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Dict

class ContactInfo(BaseModel):
    phone: Optional[str] = Field(
        None,
        min_length=10,
        max_length=15,
        example="+1234567890"
    )
    email: Optional[EmailStr] = Field(
        None,
        example="user@example.com"
    )

class RegistrationRequest(BaseModel):
    user_data: Dict
    contact_info: ContactInfo

class RegistrationResponse(BaseModel):
    user_id: str
    status: str
    required_methods: list[str]
    message: str = "Verification process initiated"