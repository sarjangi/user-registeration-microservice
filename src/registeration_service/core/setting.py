from pydantic_settings import BaseSettings
from pydantic import Field, DirectoryPath, AnyUrl, field_validator
from pathlib import Path
from typing import List
from datetime import timedelta
from typing import Optional
import logging
import logging.handlers

class Settings(BaseSettings):
    # ===== Core Application Settings =====
    DEBUG: bool = Field(default=False, env="DEBUG")
    # ===== Database Configuration =====
    MONGODB_URI: AnyUrl = Field(
        default="mongodb://admin:password@mongodb:27017/user_registeration_db?authSource=admin",
        env="MONGODB_URI"
    )
    MONGO_DB_NAME: str = Field(default="user_registeration_db", env="MONGO_DB_NAME")
    MONGO_COLLECTION_NAME: str = Field(default="users", env="MONGO_COLLECTION_NAME")
    MONGO_TIMEOUT_MS: int = Field(default=5000, env="MONGO_TIMEOUT_MS")
    
    # ===== Kafka Configuration =====
    KAFKA_BOOTSTRAP_SERVERS: str = Field(..., env="KAFKA_BOOTSTRAP_SERVERS")
    KAFKA_REGISTERATION_TOPIC: str = Field(..., env="KAFKA_REGISTERATION_TOPIC")
    KAFKA_NOTIFICATION_TOPIC: str = Field(..., env="KAFKA_NOTIFICATION_TOPIC")
    KAFKA_MAX_RETRIES: int = Field(default=3, env="KAFKA_MAX_RETRIES")
    KAFKA_RETRY_BACKOFF_MS: int = Field(default=1000, env="KAFKA_RETRY_BACKOFF_MS")
    KAFKA_CLIENT_ID: str="test"
    KAFKA_SECURITY_PROTOCOL:bool =False
    # Kafka Queues Configuration
    KAFKA_CODE_SUBMISSION_TOPIC : str = "verification_results"
    KAFKA_VERIFICATION_REQUEST_TOPIC : str = "verification_requests"
    KAFKA_STATUS_UPDATE_TOPIC: str = "verification_status_update"
    # ===== Verification Settings =====
    MAX_VERIFICATION_ATTEMPTS: int = Field(default=3, env="MAX_VERIFICATION_ATTEMPTS")
    LOCK_DURATION_HOURS: int = Field(default=24, env="LOCK_DURATION_HOURS")
    VERIFICATION_CODE_LENGTH: int = Field(default=6, env="VERIFICATION_CODE_LENGTH")
    VERIFICATION_CODE_TTL_MINUTES: int = Field(default=15, env="VERIFICATION_CODE_TTL_MINUTES")
    
    # ===== Twilio Configuration =====
    TWILIO_ACCOUNT_SID: str = Field(..., env="TWILIO_ACCOUNT_SID")
    TWILIO_AUTH_TOKEN: str = Field(..., env="TWILIO_AUTH_TOKEN")
    TWILIO_PHONE_NUMBER: str = Field(..., env="TWILIO_PHONE_NUMBER")
    SMS_VERIFICATION_ENABLED: bool = Field(default=True, env="SMS_VERIFICATION_ENABLED")
    SMS_VERIFICATION_TEMPLATE: str = Field(
        default="Your verification code: {code}", 
        env="SMS_VERIFICATION_TEMPLATE"
    )
    ID_VERIFICATION_ENABLED: bool = Field(
        default=True,
        env="ID_VERIFICATION_ENABLED",
        description="Enable/disable ID verification feature"
    )
    # ===== Email Configuration =====
    SMTP_SERVER: str = Field(..., env="SMTP_SERVER")
    SMTP_PORT: int = Field(default=587, env="SMTP_PORT")
    SMTP_USERNAME: str = Field(..., env="SMTP_USERNAME")
    SMTP_PASSWORD: str = Field(..., env="SMTP_PASSWORD")
    EMAIL_VERIFICATION_ENABLED: bool = Field(default=True, env="EMAIL_VERIFICATION_ENABLED")
    EMAIL_VERIFICATION_SUBJECT: str = Field(
        default="Account Verification", 
        env="EMAIL_VERIFICATION_SUBJECT"
    )
    EMAIL_VERIFICATION_TEMPLATE: str = Field(
        default="Your code is: {code}", 
        env="EMAIL_VERIFICATION_TEMPLATE"
    )
    
    # ===== Security Configuration =====
    PASSWORD_HASH_ROUNDS: int = Field(default=12, env="PASSWORD_HASH_ROUNDS")
    ALLOWED_HOSTS: List[str] = Field(default=["localhost"], env="ALLOWED_HOSTS")
    CORS_ALLOWED_ORIGINS: List[str] = Field(default=["*"], env="CORS_ALLOWED_ORIGINS")
    JWT_SECRET: str = Field(..., env="JWT_SECRET")
    JWT_EXPIRE_MINUTES: int = Field(default=30, env="JWT_EXPIRE_MINUTES")
    
    # ===== Rate Limiting =====
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = Field(
        default=100,
        env="RATE_LIMIT_REQUESTS_PER_MINUTE"
    )
    RATE_LIMIT_VERIFICATION_ATTEMPTS: int = Field(
        default=3,
        env="RATE_LIMIT_VERIFICATION_ATTEMPTS"
    )
    RATE_LIMIT_LOCK_DURATION: int = Field(
        default=1440,
        env="RATE_LIMIT_LOCK_DURATION"
    )
    
    # ===== Logging Configuration =====
    LOG_LEVEL: str = Field(default="INFO", env="LOG_LEVEL")
    LOG_FORMAT: str = Field(default="JSON", env="LOG_FORMAT")
    LOG_FILE_PATH: Path = Field(
        default=Path("/var/log/registration_service.log"), 
        env="LOG_FILE_PATH"
    )
    LOG_MAX_SIZE_MB: int = Field(default=10, env="LOG_MAX_SIZE_MB")
    LOG_BACKUP_COUNT: int = Field(default=5, env="LOG_BACKUP_COUNT")
    
    # ===== Audit Configuration =====
    AUDIT_ENABLED: bool = Field(default=True, env="AUDIT_ENABLED")
    AUDIT_DB_NAME: str = Field(default="audit_logs", env="AUDIT_DB_NAME")
    AUDIT_COLLECTION_NAME: str = Field(
        default="security_events", 
        env="AUDIT_COLLECTION_NAME"
    )
    # In your settings.py
    CORS_ALLOWED_ORIGINS: List[str] = ["*"]
    ALLOWED_HOSTS: List[str] = []
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 100
    # ===== Retry Configuration =====
    DB_RETRY_ATTEMPTS: int = Field(default=3, env="DB_RETRY_ATTEMPTS")
    API_RETRY_ATTEMPTS: int = Field(default=3, env="API_RETRY_ATTEMPTS")
    EXTERNAL_SERVICE_TIMEOUT: int = Field(default=5, env="EXTERNAL_SERVICE_TIMEOUT")
    
    # ===== Path Configuration =====
    DEFAULT_INDUSTRY_SCHEMA_DIR: Path = Field(
        default=Path(__file__).parent / "industries",
        env="DEFAULT_INDUSTRY_SCHEMA_DIR"
    )
    REDIS_HOST: str = Field("localhost", env="REDIS_HOST")
    REDIS_PORT: int = Field(6379, env="REDIS_PORT") 
    REDIS_PASSWORD: Optional[str] = Field(
        None,
        env="REDIS_PASSWORD",
        description="Optional password for Redis authentication"
    )
    REDIS_DB: int = Field(0, env="REDIS_DB")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"

    # ===== Validators =====
    @field_validator("ALLOWED_HOSTS", "CORS_ALLOWED_ORIGINS", mode="before")
    def parse_comma_separated(cls, v):
        if isinstance(v, str):
            return [item.strip() for item in v.split(",")]
        return v

    @field_validator("LOG_LEVEL", mode="before")
    def validate_log_level(cls, v):
        return v.upper()

    @field_validator('DEFAULT_INDUSTRY_SCHEMA_DIR')
    def validate_industry_dir(cls, v: Path) -> Path:
        v.mkdir(parents=True, exist_ok=True)
        if not v.is_dir():
            raise ValueError(f"Path {v} is not a directory")
        return v

    @field_validator("RATE_LIMIT_LOCK_DURATION", mode="after")
    def validate_lock_duration(cls, v):
        if v < 1 or v > 10080:  # Between 1 min and 1 week
            raise ValueError("Lock duration must be between 1 and 10080 minutes")
        return v

    @property
    def rate_limit_lock_duration_timedelta(self) -> timedelta:
        return timedelta(minutes=self.RATE_LIMIT_LOCK_DURATION)

settings = Settings()

def configure_logging():
    """Initialize logging based on settings"""
    logging.basicConfig(
        level=settings.LOG_LEVEL,
        format=settings.LOG_FORMAT,
        handlers=[
            logging.handlers.RotatingFileHandler(
                settings.LOG_FILE_PATH,
                maxBytes=settings.LOG_MAX_SIZE_MB * 1024 * 1024,
                backupCount=settings.LOG_BACKUP_COUNT
            ),
            logging.StreamHandler()
        ]
    )
    logging.getLogger("uvicorn").setLevel(settings.LOG_LEVEL)