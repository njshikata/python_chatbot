# chatbot/config.py
import os
from dotenv import load_dotenv
from typing import List

load_dotenv()

class Settings:
    # Application
    APP_NAME: str = os.getenv("APP_NAME", "AI Food Chatbot")
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    # Spring Boot API
    SPRING_BASE_URL: str = os.getenv("SPRING_BASE_URL", "http://103.149.252.56:8080")
    SPRING_TIMEOUT_SECONDS: int = int(os.getenv("SPRING_TIMEOUT_SECONDS", "10"))
    
    # Chatbot Settings
    MAX_HISTORY_TURNS: int = int(os.getenv("MAX_HISTORY_TURNS", "20"))
    DEFAULT_RECOMMEND_COUNT: int = int(os.getenv("DEFAULT_RECOMMEND_COUNT", "5"))
    SESSION_TIMEOUT_MINUTES: int = int(os.getenv("SESSION_TIMEOUT_MINUTES", "30"))
    
    # Response Settings
    ENABLE_EMOJIS: bool = os.getenv("ENABLE_EMOJIS", "True").lower() == "true"
    RESPONSE_MAX_LENGTH: int = int(os.getenv("RESPONSE_MAX_LENGTH", "500"))
    
    # Cache Settings
    MENU_CACHE_TTL_SECONDS: int = int(os.getenv("MENU_CACHE_TTL_SECONDS", "300"))
    
    # Business Rules
    OPEN_HOURS: str = os.getenv("OPEN_HOURS", "8:00 - 22:00")
    CLOSED_DAYS: str = os.getenv("CLOSED_DAYS", "Không nghỉ")
    MIN_ORDER_AMOUNT: int = int(os.getenv("MIN_ORDER_AMOUNT", "0"))
    SERVICE_CHARGE_PERCENT: float = float(os.getenv("SERVICE_CHARGE_PERCENT", "0"))
    
    # Security
    ALLOWED_ORIGINS: List[str] = os.getenv("ALLOWED_ORIGINS", "*").split(",")

settings = Settings()