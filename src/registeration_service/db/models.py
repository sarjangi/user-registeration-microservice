from pydantic import BaseModel
from datetime import datetime

class UserBase(BaseModel):
    email: str
    phone: str
    industry: str

class UserCreate(UserBase):
    pass

class UserInDB(UserBase):
    id: str
    status: str
    created_at: datetime
    verification_attempts: int