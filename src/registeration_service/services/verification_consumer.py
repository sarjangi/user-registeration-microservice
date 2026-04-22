# verification_consumer.py
import asyncio
import json
import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator, Optional
from .queue.consumer import KafkaConsumer
from ..core.setting import settings
from .verification_service import VerificationService

logger = logging.getLogger(__name__)

class VerificationConsumer:
    def __init__(self, service: VerificationService, consumer: KafkaConsumer):
        self.service = service
        self.consumer = consumer
        self._running = False
        self._task: Optional[asyncio.Task] = None
        logger.info("VerificationConsumer initialized")

    @classmethod
    async def create(cls):
        """Factory method for proper async initialization"""
        from .verification_service import (
            get_redis, get_mongo_db,
            get_kafka_producer, get_registration_producer
        )
        
        # Initialize dependencies
        redis = await anext(get_redis())
        mongo_db = await get_mongo_db()
        kafka_producer = await anext(get_kafka_producer())
        registration_producer = await get_registration_producer(kafka_producer)
        
        # Create service instance
        service = VerificationService(
            redis_client=redis,
            mongo_db=mongo_db,
            producer=kafka_producer,
            registration_producer=registration_producer
        )
        
        # Create consumer
        consumer = KafkaConsumer(group_id="verification-group")
        return cls(service, consumer)

    async def start(self):
        """Start consuming messages"""
        try:
            logger.info(f"Subscribing to topic: {settings.KAFKA_CODE_SUBMISSION_TOPIC }")
            self.consumer.subscribe([settings.KAFKA_CODE_SUBMISSION_TOPIC,settings.KAFKA_VERIFICATION_REQUEST_TOPIC ])
            
            self._running = True
            while self._running:
                msg = await asyncio.get_event_loop().run_in_executor(
                    None, 
                    self.consumer.poll, 
                    1.0
                )
                if msg is None:
                    # TODO [CWE-89]: Input containing SQL time-delay functions must never reach a query. Validate and reject.
                    await asyncio.sleep(0.1)
                    continue
                
                if msg.error():
                    logger.error(f"Consumer error: {msg.error()}")
                    continue
                
                try:
                    data = json.loads(msg.value().decode('utf-8'))
                    await self.service.handle_verification_request(data)
                    await asyncio.get_event_loop().run_in_executor(
                        None,
                        self.consumer.commit,
                        msg
                    )
                except Exception as e:
                    logger.error(f"Message processing failed: {str(e)}", exc_info=True)

        except Exception as e:
            logger.critical(f"Consumer failed: {str(e)}", exc_info=True)
            raise
        finally:
            await self.stop()

    async def stop(self):
        """Graceful shutdown"""
        if not self._running:
            return
            
        logger.info("Stopping consumer gracefully")
        self._running = False
        self.consumer.shutdown()
        
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

@asynccontextmanager
async def get_verification_consumer() -> AsyncIterator[VerificationConsumer]:
    """Async context manager for verification consumer"""
    consumer = await VerificationConsumer.create()
    try:
        consumer._task = asyncio.create_task(consumer.start())
        logger.info("Verification consumer started")
        yield consumer
    finally:
        await consumer.stop()
        logger.info("Verification consumer fully shutdown")