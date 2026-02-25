from functools import wraps
from typing import Callable
from confluent_kafka import KafkaException
import time
import logging
from ..core.setting import settings

def kafka_retry(max_retries=3, backoff=1):
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            retries = 0
            while retries < max_retries:
                try:
                    return func(*args, **kwargs)
                except KafkaException as e:
                    retries += 1
                    if retries >= max_retries:
                        from ..core.notifications import admin_notifier  # Lazy import
                        error_msg = f"Kafka failed after {max_retries} attempts"
                        logging.error(error_msg)
                        admin_notifier.notify_administrator(error_msg, urgent=True)
                        raise
                    time.sleep(backoff * retries)
            return func(*args, **kwargs)  # Final attempt
        return wrapper
    return decorator  # Correct indentation