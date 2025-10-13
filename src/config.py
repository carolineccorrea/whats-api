import os
import logging
from dotenv import load_dotenv
from typing import Dict, Any

load_dotenv()

class Settings:
    # Configurações para WAHA (WhatsApp HTTP API)
    WAHA_BASE_URL: str = os.getenv("WAHA_BASE_URL", "http://localhost:3000")
    WAHA_API_KEY: str = os.getenv("WAHA_API_KEY", "")

    # Configurações do broker
    BROKER_PORT: int = int(os.getenv("BROKER_PORT", "8000"))
    BROKER_HOST: str = os.getenv("BROKER_HOST", "0.0.0.0")

    # CORS settings
    CORS_ORIGINS: list = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
    
    # Logging settings
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # WAHA Auto-start settings
    WAHA_AUTO_START: bool = os.getenv("WAHA_AUTO_START", "true").lower() in ("true", "1", "yes", "on")
    WAHA_AUTO_START_SESSION: str = os.getenv("WAHA_AUTO_START_SESSION", "default")

    def __init__(self):
        # Convert string log level to logging constant
        self.LOG_LEVEL = getattr(logging, self.LOG_LEVEL.upper(), logging.INFO)

    def dict(self) -> Dict[str, Any]:
        return {
            "WAHA_BASE_URL": self.WAHA_BASE_URL,
            "WAHA_API_KEY": self.WAHA_API_KEY,
            "BROKER_PORT": self.BROKER_PORT,
            "BROKER_HOST": self.BROKER_HOST,
            "CORS_ORIGINS": self.CORS_ORIGINS,
            "LOG_LEVEL": self.LOG_LEVEL,
            "LOG_FORMAT": self.LOG_FORMAT,
            "WAHA_AUTO_START": self.WAHA_AUTO_START,
            "WAHA_AUTO_START_SESSION": self.WAHA_AUTO_START_SESSION,
        }

settings = Settings()
