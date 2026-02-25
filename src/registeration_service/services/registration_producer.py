from ..services.queue.producer import AsyncKafkaProducer
from ..core.setting import settings
import logging
from ..core.exceptions import QueueError
logger = logging.getLogger(__name__)
class RegistrationProducer:
    def __init__(self, producer: AsyncKafkaProducer):
        self.producer = producer

    async def send_verification_request(self, user_id: str, method: str):
        """Send verification codes to UI queue"""
        try:
            await self.producer.produce(
                topic=settings.KAFKA_VERIFICATION_REQUEST_TOPIC,
                key=user_id,
                value={
                    "user_id": user_id,
                    "methods": method,
                    "message": "Enter verification codes",
                    "status": "PENDING",  # Consistent with UserStatus.PENDING.value
                    "action": "enter_verification"
                }
            )
        except Exception as e:
            logger.error(f"Failed to send verification request: {str(e)}")
            raise QueueError("Failed to send verification request")