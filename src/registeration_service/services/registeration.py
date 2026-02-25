from datetime import datetime, timedelta
from ..core.setting import settings
from ..schemas.industry_schemas import IndustryManager,IndustryConfig
from ..core import logger
from ..utils.validation import validate_industry_data
from .queue.producer import KafkaProducer
from ..db.mongodb import MongoDB  # Use the MongoDB class instead of direct connection
import logging
from ..services.queue.producer import AsyncKafkaProducer
logger = logging.getLogger(__name__)

class RegisterationService:
    def __init__(self):
        self.db = MongoDB()
        self.producer = AsyncKafkaProducer()
        self.industry_manager = IndustryManager(settings)
        self._producer_started = False
    async def start(self):
        if not self._producer_started:
            await self.producer.start()
            self._producer_started = True
        
    async  def register_user(self, industry: str, user_data: dict, contact_info: dict):
                # Ensure producer is started first
        if not self._producer_started:
            await self.start()
        # Validate against industry schema
        if industry not in self.industry_manager.industries:
            raise ValueError(f"Invalid industry: {industry}")
        
        industry_config = self.industry_manager.industries[industry]
        validate_industry_data(data={"user_data": user_data, "contact_info": contact_info},schema = {
            'mandatory_fields': industry_config.mandatory_fields,
            'optional_fields': industry_config.optional_fields
        })
        
        # Check existing user to do
        
        # Create user document
        user_doc = {
            "industry": industry,
            "user_data": user_data,
            "contact_info": contact_info,
            "verification_status": {method: False for method in industry_config.verification_methods},
            "status": "pending",
            "created_at": datetime.utcnow(),
            "verification_attempts": 0
        }
        collection = await self.db.get_collection()
        result =await collection.insert_one(user_doc)
        # Publish registration event
        user_id = str(result.inserted_id)
        return user_id

    def get_industry_config(self, industry: str):
            return self.industry_manager.industries.get(industry)

    def get_industry_verification_methods(self, industry: str) -> list:
            return self.industry_manager.industries[industry].verification_methods
    
    