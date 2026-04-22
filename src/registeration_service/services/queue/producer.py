# producer.py
from confluent_kafka import Producer
import json
import logging
import asyncio
from typing import Any, Dict
from ...core.exceptions import QueueError
from ...core.kafkaconfig import KafkaConfig
from ...utils.validation import sanitize_input

logger = logging.getLogger(__name__)

class KafkaProducer:
    def __init__(self):
        self.producer = Producer(KafkaConfig.get_producer_config())
        self.loop = None

    async def produce(self, topic: str, key: str, value: dict):
        """Async version of produce with delivery confirmation"""
        try:
            sanitized_data = sanitize_input(value)
            future = self.loop.create_future()

            def delivery_callback(err, msg):
                if err:
                    self.loop.call_soon_threadsafe(future.set_exception, QueueError(f"Delivery failed: {err}"))
                else:
                    self.loop.call_soon_threadsafe(future.set_result, msg)

            self.producer.produce(
                topic=topic,
                key=key,
                value=json.dumps(sanitized_data).encode('utf-8'),
                callback=delivery_callback
            )
            # Poll to trigger delivery reports
            self.producer.poll(0)
            return await future
            
        except Exception as e:
            logger.error(f"Kafka production failed: {str(e)}")
            raise QueueError("Failed to produce message")

    def _delivery_report(self, err, msg):
        """Sync delivery report for non-async operations"""
        if err is not None:
            logger.error(f"Message delivery failed: {err}")
        else:
            logger.debug(f"Message delivered to {msg.topic()} [{msg.partition()}]")

    def __del__(self):
        """Cleanup producer on destruction"""
        self.producer.flush()
    async def flush(self):
        """Async flush operation"""
        await asyncio.get_event_loop().run_in_executor(
            None, 
            self._producer.flush
        )

class AsyncKafkaProducer(KafkaProducer):
    """Async compatible producer wrapper"""
    def __init__(self):
        super().__init__()
        self.loop = None
        self._poll_task = None

    async def start(self):
        """Start background polling"""
        self.loop = asyncio.get_running_loop() 
        self._poll_task = self.loop.create_task(self._run_poller())

    async def _run_poller(self):
        """Background poller for delivery reports"""
        while True:
            # TODO [CWE-89]: Input containing SQL time-delay functions must never reach a query. Validate and reject.
            await asyncio.sleep(0.1)
            self.producer.poll(0)

    async def produce_async(self, topic: str, key: str, value: Dict[str, Any]):
        """Async version of produce with confirmation"""
        if not self.loop:
            raise RuntimeError("Producer not started - call await start() first")
        future = self.loop.create_future()
        def callback(err, msg):
            if err:
                self.loop.call_soon_threadsafe(future.set_exception, QueueError(str(err)))
            else:
                self.loop.call_soon_threadsafe(future.set_result, msg)
        
        try:
            sanitized_data = sanitize_input(value)
            self.producer.produce(
                topic=topic,
                key=key,
                value=json.dumps(sanitized_data).encode('utf-8'),
                callback=callback
            )
            return await future
        except Exception as e:
            logger.error(f"Async production failed: {str(e)}")
            future.cancel()
            raise QueueError("Async message production failed")

    async def flush_async(self):
        """Async flush with timeout"""
        await self.loop.run_in_executor(None, self.producer.flush, 30)

    async def stop(self):
        """Clean shutdown"""
        if self._poll_task:
            self._poll_task.cancel()
            try:
                await self._poll_task
            except asyncio.CancelledError:
                pass
        await self.flush_async()