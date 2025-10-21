"""
Simple Database Configuration for Supabase PostgreSQL
====================================================

Minimal configuration that works with asyncpg + Supavisor.
"""

import os
import ssl
from functools import lru_cache
from pydantic_settings import BaseSettings


class DatabaseSettings(BaseSettings):
    """Simple database configuration - just what you need."""
    
    # CONNECTION URLS (Required)
    DATABASE_URL: str
    DIRECT_DATABASE_URL: str
    
    # CONNECTION POOL SETTINGS
    POOL_SIZE: int = 10
    MAX_OVERFLOW: int = 20
    POOL_TIMEOUT: float = 30.0
    POOL_RECYCLE: int = 3600
    POOL_PRE_PING: bool = True
    
    # TIMEOUTS
    CONNECT_TIMEOUT: int = 10
    COMMAND_TIMEOUT: int = 30
    
    # LOGGING
    ECHO_SQL: bool = False
    ECHO_POOL: bool = False
    
    # ENVIRONMENT
    ENV: str = "development"
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # Ignore extra fields from .env
    
    def get_connection_url(self, use_direct: bool = False) -> str:
        """Get connection URL."""
        return self.DIRECT_DATABASE_URL if use_direct else self.DATABASE_URL
    
    def get_connect_args(self) -> dict:
        """
        Get asyncpg connection arguments with SSL.
        
        ✅ FIX: Create SSL context that doesn't verify certificates
        This is needed for Supabase which uses self-signed certs
        """
        import uuid
        
        # Create SSL context that doesn't verify certificates
        # This is equivalent to sslmode=require in psycopg2
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        
        return {
            # Prevent prepared statement conflicts with Supavisor
            "statement_cache_size": 0,
            "prepared_statement_cache_size": 0,
            "prepared_statement_name_func": lambda: f"__asyncpg_{uuid.uuid4().hex[:16]}__",
            
            # ✅ SSL with no verification (like sslmode=require)
            "ssl": ssl_context,
            
            # Timeouts
            "timeout": self.CONNECT_TIMEOUT,
            "command_timeout": self.COMMAND_TIMEOUT,
            
            # Server settings
            "server_settings": {
                "application_name": f"app_{self.ENV}",
                "statement_timeout": str(self.COMMAND_TIMEOUT * 1000),
            },
        }
    
    def mask_sensitive_data(self) -> dict:
        """Return config with masked passwords."""
        from urllib.parse import urlparse
        
        config = self.model_dump()
        
        for url_key in ["DATABASE_URL", "DIRECT_DATABASE_URL"]:
            if config.get(url_key):
                try:
                    parsed = urlparse(config[url_key])
                    if parsed.password:
                        config[url_key] = config[url_key].replace(
                            parsed.password, "***MASKED***"
                        )
                except:
                    config[url_key] = "***MASKED***"
        
        return config


@lru_cache()
def get_db_settings() -> DatabaseSettings:
    """Get cached database settings singleton."""
    return DatabaseSettings()
