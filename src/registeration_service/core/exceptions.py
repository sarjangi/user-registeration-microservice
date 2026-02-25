class RegisterationException(Exception):
    """Base exception for registeration service"""
    
class ValidationError(RegisterationException):
    """Data validation failure"""

class DatabaseError(RegisterationException):
    """Database operation failure"""

class ExternalServiceError(RegisterationException):
    """Third-party service failure"""

class SecurityException(RegisterationException):
    """Security-related errors"""

class RateLimitExceeded(RegisterationException):
    """Too many verification attempts"""

class AccountLockedError(SecurityException):
    """Account temporarily locked"""
class QueueError(RegisterationException):
    """not valid queue"""
class VerificationFailedError(RegisterationException):
    """Data verification failure"""