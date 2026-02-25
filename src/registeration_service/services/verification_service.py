# src/services/verification_service.py
import logging
import json 
from datetime import timedelta
from typing import Dict, Any
#from ..utils.redis_client import RedisClient
from ..utils.user_status import UserStatus
from ..db.mongodb import MongoDB
from ..core.setting import settings
from ..core.exceptions import VerificationFailedError, DatabaseError
from ..services.queue.producer import AsyncKafkaProducer
from ..utils.redis_client import get_redis
from redis.asyncio import Redis
from fastapi import  Depends
from bson import ObjectId
from ..services.registration_producer import RegistrationProducer
from ..services.verification_strategy import (
    SMSVerificationStrategy,
    EmailVerificationStrategy,
    IDVerificationStrategy
)

logger = logging.getLogger(__name__)
async def get_mongo_db():
    """Proper MongoDB dependency with event loop handling"""
    db = MongoDB()
    await db.initialize()
    return db

async def get_kafka_producer():
    """Async Kafka producer dependency"""
    producer = AsyncKafkaProducer()
    await producer.start()
    try:
        yield producer
    finally:
        await producer.stop()

async def get_registration_producer(producer: AsyncKafkaProducer = Depends(get_kafka_producer)):
    return RegistrationProducer(producer)

def get_verification_service(
    redis_client: Redis = Depends(get_redis),
    mongo_db: MongoDB = Depends(get_mongo_db),
    producer: AsyncKafkaProducer = Depends(get_kafka_producer),
    registration_producer: RegistrationProducer = Depends(get_registration_producer)
) -> 'VerificationService':
    """Factory function for VerificationService with dependencies"""
    return VerificationService(redis_client, mongo_db, producer, registration_producer)

class VerificationService:
    def __init__(self,
        redis_client: Redis = Depends(get_redis),
        mongo_db: MongoDB = Depends(get_mongo_db),
        producer: AsyncKafkaProducer = Depends(get_kafka_producer) ,
        registration_producer: RegistrationProducer = Depends(get_registration_producer)
        ):
        self.redis = redis_client
        self.db =mongo_db
        self.producer = producer
        self.registration_producer = registration_producer
        self.strategies = {
            "phone": SMSVerificationStrategy(redis_client),
            "email": EmailVerificationStrategy(redis_client),
            "id": IDVerificationStrategy(redis_client)
        }

    async def initiate_verification(self, user_id: str, methods: list[str]):
        """Initialize verification process for new user"""
        try:
            # Store verification context
            verification_ctx = {
                "required_methods": methods,
                "verified_methods": [],
                "attempts": 0,
                "status": UserStatus.PENDING.value
            }
            
            await self.redis.setex(
                f"verification:{user_id}",
                settings.VERIFICATION_CODE_TTL_MINUTES * 60,
                json.dumps(verification_ctx)  # Convert dict to JSON string
            )

            # Get user contact info
            user = await self.db.get_user(ObjectId(user_id))
            if not user:
                raise VerificationFailedError("User not found")

            # Send verification codes via all required methods
            for method in methods:
                strategy = self.strategies.get(method)
                if not strategy:
                    continue
                
                contact_info = user.get("contact_info", {}).get(method)
                if not contact_info:
                    logger.warning(f"Missing contact info for {method} verification")
                    continue
                
                try:
                    # Strategy handles code generation and sending
                    success = await strategy.send_code(user_id, contact_info)
                    if not success:
                        raise VerificationFailedError(f"Failed to send {method} verification")
                    #await self._publish_status_update(user_id,  UserStatus.PENDING.value, [])  
                    await self.registration_producer.send_verification_request(user_id, method)
                except DatabaseError as e:
                        logger.error(f"Database operation failed: {str(e)}")
                        raise
                except Exception as e:
                        logger.critical(f"Verification initiation failed: {str(e)}")
                        raise VerificationFailedError("Could not start verification process")

            # Update user status in DB
            await self.db.update_user(
                user_id,
                {"status": UserStatus.PENDING.value}
            )

        except DatabaseError as e:
            logger.error(f"Database operation failed: {str(e)}")
            raise
        except Exception as e:
            logger.critical(f"Verification initiation failed: {str(e)}")
            raise VerificationFailedError("Could not start verification process")

    async def handle_verification_request(self, data: Dict[str, Any]):
        """Process verification attempt from queue"""
        logger.info(f"Handling verification request: {data}")
        try:
            # Validate required fields
            required_fields = ['user_id', 'method', 'code']
            if not all(field in data for field in required_fields):
                raise VerificationFailedError(f"Missing required fields: {required_fields}")
            
            user_id = data["user_id"]
            method = data["method"]
            code = data["code"]

            # Get verification context
            ctx = await self.redis.get(f"verification:{user_id}")
            if not ctx:
                await self._handle_expired_verification(user_id)
                return

            # Validate attempt count
            if ctx["attempts"] >= settings.MAX_VERIFICATION_ATTEMPTS:
                await self._handle_max_attempts(user_id)
                return

            # Verify code using appropriate strategy
            strategy = self.strategies.get(method)
            if not strategy:
                raise VerificationFailedError(f"Invalid verification method: {method}")

            is_valid = await strategy.verify_code(user_id, code)
            if not is_valid:
                await self._handle_failed_attempt(user_id, ctx)
                return

            await self._handle_successful_verification(user_id, method, json.loads(ctx))

        except KeyError as e:
            logger.error(f"Invalid verification request: Missing {str(e)}")
            raise VerificationFailedError("Invalid request format")
        except DatabaseError as e:
            logger.error(f"Database error during verification: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Verification processing failed: {str(e)}")
            raise VerificationFailedError("Verification process error")

    async def _handle_successful_verification(self, user_id: str, method: str, ctx: Dict):
        """Update state for successful verification"""
        ctx["verified_methods"].append(method)
        
        # Check if all methods are verified
        if set(ctx["verified_methods"]) == set(ctx["required_methods"]):
            new_status = UserStatus.COMPLETED.value
            await self.redis.delete(f"verification:{user_id}")
        else:
            new_status = UserStatus[f"{method.upper()}_VERIFIED"].value
            await self.redis.setex(
                f"verification:{user_id}",
                int(settings.VERIFICATION_CODE_TTL_MINUTES.total_seconds()),
                ctx
            )

        # Update database and notify UI
        await self.db.update_user(user_id, {"status": new_status})
        await self._publish_status_update(user_id, new_status, ctx["required_methods"])

    async def _handle_failed_attempt(self, user_id: str, ctx: Dict):
        """Handle failed verification attempt"""
        ctx["attempts"] += 1
        await self.redis.setex(
            f"verification:{user_id}",
            int(settings.VERIFICATION_TTL.total_seconds()),
            ctx
        )
        await self._publish_status_update(
            user_id,
            UserStatus.PENDING.value,
            ctx["required_methods"],
            attempts_left=settings.MAX_VERIFICATION_ATTEMPTS - ctx["attempts"]
        )

    async def _handle_max_attempts(self, user_id: str):
        """Handle maximum failed attempts reached"""
        await self.db.update_user(
            user_id,
            {"status": UserStatus.EXPIRED.value}
        )
        await self.redis.delete(f"verification:{user_id}")
        await self._publish_status_update(
            user_id,
            UserStatus.EXPIRED.value,
            []
        )

    async def _handle_expired_verification(self, user_id: str):
        """Handle expired verification session"""
        await self.db.update_user(
            user_id,
            {"status": UserStatus.EXPIRED.value}
        )
        await self._publish_status_update(
            user_id,
            UserStatus.EXPIRED.value,
            []
        )

    async def _publish_status_update(
        self,
        user_id: str,
        status: str,
        required_methods: list[str],
        attempts_left: int = None
    ):
        """Publish status update to UI queue"""
        try:
            current_status = await self.db.get_user(ObjectId(user_id))
            message = {
                "user_id": user_id,
                "status": status,
                "verified_methods": current_status.get("verification_status", {}),
                "required_methods": required_methods,
                "attempts_remaining": attempts_left
            }
            
            if attempts_left is not None:
                message["attempts_remaining"] = attempts_left

            await self.producer.produce(
                topic=settings.KAFKA_UI_TOPIC,
                key=user_id,
                value=message
            )
        except Exception as e:
            logger.error(f"Failed to publish status update: {str(e)}")
            raise