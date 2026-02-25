# consumer.py
import json
import logging
from typing import Callable, Optional, Any
from confluent_kafka import Consumer, KafkaException, Message
from ...core.exceptions import QueueError

logger = logging.getLogger(__name__)

class KafkaConsumer:
    def __init__(self, group_id: str = "verification-group"):
        from ...core.kafkaconfig import KafkaConfig
        self.config = KafkaConfig.get_consumer_config(group_id)
        self._consumer: Optional[Consumer] = None
        self.running = False
        logger.info(f"Initializing Kafka consumer for group: {group_id}")

    @property
    def _confluent_consumer(self) -> Consumer:
        """Lazy initialization of the underlying consumer"""
        if self._consumer is None:
            self._consumer = Consumer(self.config)
        return self._consumer

    def subscribe(self, topics: list[str]):
        """Subscribe to Kafka topics"""
        self._confluent_consumer.subscribe(topics)
        logger.info(f"Subscribed to topics: {topics}")

    def poll(self, timeout: float = 1.0) -> Optional[Message]:
        """Poll for messages"""
        return self._confluent_consumer.poll(timeout)

    def commit(self, message: Optional[Message] = None, asynchronous: bool = False):
        """Commit message offset"""
        if message:
            self._confluent_consumer.commit(message, asynchronous=asynchronous)
        else:
            self._confluent_consumer.commit(asynchronous=asynchronous)

    def list_topics(self, topic: Optional[str] = None, timeout: float = 10) -> Any:
        """List topics metadata"""
        return self._confluent_consumer.list_topics(topic, timeout)

    def consume(self, process_callback: Callable[[dict], None]):
        """Start consuming messages (alternative to manual polling)"""
        self.running = True
        try:
            while self.running:
                msg = self.poll(1.0)
                if msg is None:
                    continue
                if msg.error():
                    self._handle_kafka_error(msg.error())
                    continue
                
                try:
                    process_callback({
                        'topic': msg.topic(),
                        'partition': msg.partition(),
                        'offset': msg.offset(),
                        'key': msg.key().decode('utf-8') if msg.key() else None,
                        'value': json.loads(msg.value().decode('utf-8'))
                    })
                    self.commit(msg)
                except Exception as e:
                    logger.error(f"Message processing failed: {str(e)}")
        finally:
            self.shutdown()

    def _handle_kafka_error(self, error):
        if error.code() == KafkaException._PARTITION_EOF:
            logger.debug("Reached end of partition")
        else:
            logger.error(f"Consumer error: {error.str()}")
            raise QueueError(f"Kafka error: {error.str()}")

    def shutdown(self):
        """Graceful shutdown"""
        if not self.running:
            return
            
        self.running = False
        if self._consumer is not None:
            try:
                self._consumer.close()
                logger.info("Consumer shutdown completed")
            except Exception as e:
                logger.error(f"Error during consumer shutdown: {str(e)}")
            finally:
                self._consumer = None