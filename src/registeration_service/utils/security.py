import bcrypt
import secrets
from typing import Optional
from ..core.setting import settings
import hmac
from ..core.exceptions import SecurityException

def hash_password(password: str) -> str:
    try:
        salt = bcrypt.gensalt(rounds=settings.PASSWORD_HASH_ROUNDS)
        return bcrypt.hashpw(password.encode(), salt).decode()
    except ValueError as e:
        raise SecurityException(f"Invalid password: {str(e)}")
    except Exception as e:
        raise SecurityException(f"Hashing failed: {str(e)}")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode(),
            hashed_password.encode()
        )
    except Exception as e:
        raise SecurityException(f"Verification failed: {str(e)}")
def generate_secure_code(length: Optional[int] = None) -> str:
    """Generate a secure numeric verification code"""
    # Get length from config or default to 6
    code_length = length or settings.VERIFICATION_CODE_LENGTH
    
    # Generate using cryptographically secure random
    return ''.join(
        secrets.choice("0123456789")  # Only numeric characters
        for _ in range(code_length)
    )
def secure_compare(a: str, b: str) -> bool:
    """Constant-time comparison to prevent timing attacks"""
    return hmac.compare_digest(a.encode(), b.encode())