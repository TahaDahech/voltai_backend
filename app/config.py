from pydantic_settings import BaseSettings
from typing import List
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings"""
    
    # App settings
    APP_NAME: str = "Voltai API"
    DEBUG: bool = True
    
    # Database settings
    DATABASE_URL: str = "sqlite:///./voltai.db"
    
    # CORS settings (temporary - allow all origins)
    ALLOWED_ORIGINS: List[str] = ["*"]
    
    # Security settings
    SECRET_KEY: str = "your-secret-key-change-this-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # fal.ai API settings
    FAL_KEY: str
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


settings = get_settings()

