# core/notifications.py
import logging
from typing import Optional
from .setting import settings


logger = logging.getLogger(__name__)

class AdminNotifier:
    def __init__(self):
        from ..services.queue.producer import KafkaProducer
        self.producer = KafkaProducer()
        self.admin_topic = settings.KAFKA_NOTIFICATION_TOPIC  # Reuse existing config

    def notify_administrator(self, message: str, urgent: bool = False):
        """Send admin alerts via dedicated Kafka topic"""
        try:
            self.producer.produce(
                topic=self.admin_topic,
                key="admin_alert",
                value={
                    "system": "registration_service",
                    "severity": "CRITICAL" if urgent else "WARNING",
                    "message": message
                }
            )
        except Exception as e:
            # Fallback to logging if Kafka is completely down
            logger.critical(f"FAILED TO SEND ADMIN ALERT: {message}")
            logger.error(f"Notification system failure: {str(e)}")

# Singleton instance for easy reuse
admin_notifier = AdminNotifier()