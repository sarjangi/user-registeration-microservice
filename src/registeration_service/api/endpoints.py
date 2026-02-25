from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from jsonschema import ValidationError
import logging
from typing import List
from ..services.registeration import RegisterationService
from ..services.verification_service import VerificationService
from ..schemas.registration import RegistrationRequest, RegistrationResponse
from ..core.exceptions import ExternalServiceError, AccountLockedError
from ..utils.validation import sanitize_input
from ..utils.user_status import UserStatus

router = APIRouter(prefix="/api/v1")
logger = logging.getLogger(__name__)

@router.get("/debug/error")
async def debug_error():
    """Test error handling"""
    raise ValueError("This is a test error")

@router.get("/debug/env")
async def debug_env():
    """Show environment variables"""
    import os
    return {
        "python_version": os.environ.get("PYTHON_VERSION", "unknown"),
        "environment": dict(os.environ)
    }

@router.post("/register/{industry}", 
            response_model=RegistrationResponse,
            status_code=status.HTTP_202_ACCEPTED)
async def register_user(
    industry: str, 
    request: RegistrationRequest,
    registration_svc: RegisterationService = Depends(),
    verification_svc: VerificationService = Depends()
):
    """Register new user with industry-specific validation"""
    try:
        # Sanitize and validate input
        sanitized_data = sanitize_input(request.dict())
        
        # Process registration
        user_id = await registration_svc.register_user(
            industry=industry,
            user_data=sanitized_data,
            contact_info=request.contact_info.dict()
        )
        # Get required verification methods from industry config
        verification_methods = registration_svc.get_industry_verification_methods(industry)
       # industry_config = registration_svc.get_industry_config(industry)
        
        # Initiate verification process
        await verification_svc.initiate_verification(
            user_id=user_id,
            methods=verification_methods
        )

        return JSONResponse(
            content={
                "status": UserStatus.PENDING.value,
                "user_id": user_id,
                "required_methods": verification_methods,
                "message": "Verification codes sent to registered contact methods"
            },
            status_code=status.HTTP_202_ACCEPTED
        )

    except AccountLockedError as e:
        logger.warning(f"Account locked: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail=str(e))
    
    except ValidationError as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=e.message)
    
    except ExternalServiceError as e:
        logger.error(f"External service error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Verification service temporarily unavailable")
    
    except Exception as e:
        logger.critical(f"Unexpected error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error")

@router.get("/health")
async def health_check():
    """Simplified health check"""
    return {"status": "healthy"}