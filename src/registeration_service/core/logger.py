# logger.py
import logging
import json
from logging.handlers import RotatingFileHandler
from pathlib import Path
from ..core.setting import settings

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_entry = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "service": "user-registeration",  # Fixed typo in service name
            "message": record.getMessage(),
            "module": record.module,
            "line": record.lineno
        }
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_entry)

def setup_logging():
    logger = logging.getLogger()
    logger.setLevel(settings.LOG_LEVEL.upper())

    # Clear existing handlers to avoid duplicate logs
    logger.handlers.clear()

    # File handler
    file_handler = RotatingFileHandler(
        settings.LOG_FILE_PATH,
        maxBytes=settings.LOG_MAX_SIZE_MB * 1024 * 1024,
        backupCount=settings.LOG_BACKUP_COUNT
    )
    file_handler.setFormatter(JSONFormatter())

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(JSONFormatter())

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

# Initialize logging when module is imported
setup_logging()

# Expose standard logging methods at module level
error = logging.getLogger().error
warning = logging.getLogger().warning
info = logging.getLogger().info
debug = logging.getLogger().debug
critical = logging.getLogger().critical
exception = logging.getLogger().exception