from pymongo import  errors
from ..core.setting import settings
from ..core.exceptions import DatabaseError
from ..core import logger
import time
import socket
from motor.motor_asyncio import AsyncIOMotorClient
import asyncio
import socket
from typing import Optional
from urllib.parse import urlparse
class MongoDB:
    def __init__(self):
        self.client =None
        self.db = None


    async def initialize(self):
        """Explicit initialization with loop binding"""
        await self._connect_with_retry()
    
    async def _connect_with_retry(self, max_retries=5, retry_delay=3):  # Increased retries
        """Enhanced connection with network verification"""
        for attempt in range(max_retries):
            try:
                # First verify basic network connectivity
                #await self._verify_network()
                #await self._verify_dns_resolution()
                await self._establish_connection()
                logger.info("✅ MongoDB connection established")
                return
            except (errors.PyMongoError, socket.gaierror, ConnectionError) as e:
                if attempt == max_retries - 1:
                    logger.critical(f"🚨 Final connection attempt failed: {str(e)}")
                    raise DatabaseError("Database unavailable") from e
                logger.warning(f"⚠️ Connection attempt {attempt + 1}/{max_retries} failed, retrying in {retry_delay}s...")
                await asyncio.sleep(retry_delay)

    async def _verify_dns_resolution(self):
        """Enhanced DNS resolution with better error handling"""
        try:
            from urllib.parse import urlparse
            
            # Convert AnyUrl to string explicitly
            mongo_uri = str(settings.MONGODB_URI)
            parsed = urlparse(mongo_uri)
            host = parsed.hostname

            if not host:
                raise ValueError("Invalid MongoDB URI - no host specified")

            logger.debug(f"Resolving MongoDB host: {host}")

            # IPv4 resolution
            try:
                socket.getaddrinfo(host, None, socket.AF_INET)
                logger.debug(f"Resolved {host} via IPv4")
                return
            except socket.gaierror:
                pass

            # IPv6 fallback
            try:
                socket.getaddrinfo(host, None, socket.AF_INET6)
                logger.debug(f"Resolved {host} via IPv6")
            except socket.gaierror as e:
                logger.error(f"DNS resolution failed for {host}: {str(e)}")
                raise ConnectionError(f"Could not resolve MongoDB host: {host}")

        except Exception as e:
                logger.error(f"DNS verification failed: {str(e)}")
                raise


    async def _verify_network(self):
        """Verify basic network connectivity"""
        try:
            # Test if we can create a socket
            test_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            test_socket.settimeout(2)
            test_socket.close()
        except socket.error as e:
            logger.error(f"🔴 Basic network connectivity test failed: {str(e)}")
            raise ConnectionError("Network connectivity issues detected") from e

    async def _establish_connection(self):
        """Core connection logic"""
        self.client = AsyncIOMotorClient(
            str(settings.MONGODB_URI),
            serverSelectionTimeoutMS=settings.MONGO_TIMEOUT_MS,
            socketTimeoutMS=settings.MONGO_TIMEOUT_MS,
            connectTimeoutMS=settings.MONGO_TIMEOUT_MS,
            retryWrites=True,
            retryReads=True,
            appname="user-registeration-service"  # Identify connections in MongoDB logs
        )
        # Verify connection immediately
        await self.client.admin.command('ping')
        self.db = self.client.get_database(settings.MONGO_DB_NAME)

    async def get_collection(self, name=settings.MONGO_COLLECTION_NAME):
        """Get collection with automatic reconnection"""
        try:
            if self.db is None:
                await self._connect_with_retry()
            return self.db[name]
        except errors.PyMongoError as e:
            logger.error(f"Collection access failed: {str(e)}")
            raise DatabaseError("Database operation failed") from e

    async def insert_one(self, document):
        collection = await self.get_collection()
        return await collection.insert_one(document)

    async def close(self):
        """Clean up connections"""
        if self.client:
            self.client.close()
            logger.info("🔌 MongoDB connection closed")

    async def get_user(self, user_id: str) -> dict:
        """Get user document by ID"""
        try:
            collection =await self.get_collection()
            return await collection.find_one({"_id": user_id})
        except Exception as e:
            logger.error(f"Failed to get user {user_id}: {str(e)}")
            raise DatabaseError("User lookup failed")

    async def update_user(self, user_id: str, update_data: dict) -> bool:
        """Update user document"""
        try:
            collection =await self.get_collection()
            result = await collection.update_one(
                {"_id": user_id},
                {"$set": update_data}
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Failed to update user {user_id}: {str(e)}")
            raise DatabaseError("User update failed")