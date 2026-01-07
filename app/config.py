from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    # FINAM API settings
    finam_api_base_url: str = "https://trade-api.finam.ru"
    finam_secret_key: str = "demo_secret_key"  # Default for testing
    finam_account_id: str = "demo_account_id"  # Default for testing
    
    # Application settings
    app_title: str = "FINAM Trade Analytics API"
    app_version: str = "1.0.0"
    debug: bool = False
    
    # Cache settings
    cache_ttl_seconds: int = 300  # 5 minutes
    
    # Rate limiting
    max_requests_per_minute: int = 180  # Slightly below FINAM's 200 limit
    
    # JWT settings
    jwt_refresh_threshold_seconds: int = 120  # Refresh 2 minutes before expiry
    
    # Maintenance window (Moscow time)
    maintenance_start_hour: int = 5
    maintenance_end_hour: int = 6
    maintenance_end_minute: int = 15
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()