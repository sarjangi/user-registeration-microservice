# core/kafka.py
from ..core.setting import settings
import logging
logger = logging.getLogger(__name__)
class KafkaConfig:
    @staticmethod
    def get_producer_config():
        """Get base producer configuration from settings"""
        return {
            'bootstrap.servers': settings.KAFKA_BOOTSTRAP_SERVERS,
            'security.protocol': 'PLAINTEXT',        # Required if not set in settings
            'client.id': 'python-producer',
            'message.send.max.retries': settings.KAFKA_MAX_RETRIES,
            'retry.backoff.ms': settings.KAFKA_RETRY_BACKOFF_MS,
            'enable.idempotence': True,  # Optional: Add safety features
            'acks': 'all'  # Optional: Ensure full commit
        }
        # Add security if configured
        if settings.KAFKA_SECURITY_PROTOCOL:
            config.update({
                'security.protocol': settings.KAFKA_SECURITY_PROTOCOL,
                'sasl.mechanisms': settings.KAFKA_SASL_MECHANISM,
                'sasl.username': settings.KAFKA_SASL_USERNAME,
                'sasl.password': settings.KAFKA_SASL_PASSWORD,
                'ssl.ca.location': settings.KAFKA_SSL_CA_LOCATION
            })
        
        logger.debug(f"Producer config: {config}")
        return config

    @classmethod
    def get_consumer_config(cls, group_id: str):
            """Get consumer configuration with proper offset management"""
            config = {
                'bootstrap.servers': settings.KAFKA_BOOTSTRAP_SERVERS,
                'group.id': group_id,
                'auto.offset.reset': 'earliest',
                'enable.auto.commit': False,
                'max.poll.interval.ms': 300000,
                'session.timeout.ms': 10000,
                'heartbeat.interval.ms': 3000,
                'client.id': f"{settings.KAFKA_CLIENT_ID}-consumer",
                'isolation.level': 'read_committed'
            }
            
            # Add security if configured
            if settings.KAFKA_SECURITY_PROTOCOL:
                config.update({
                    'security.protocol': settings.KAFKA_SECURITY_PROTOCOL,
                    'sasl.mechanisms': settings.KAFKA_SASL_MECHANISM,
                    'sasl.username': settings.KAFKA_SASL_USERNAME,
                    'sasl.password': settings.KAFKA_SASL_PASSWORD,
                    'ssl.ca.location': settings.KAFKA_SSL_CA_LOCATION
                })
            
            logger.debug(f"Consumer config for group {group_id}: {config}")
            return config