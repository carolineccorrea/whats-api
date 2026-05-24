import logging
import os
from typing import Any, Dict

from dotenv import load_dotenv

load_dotenv()


class Settings:
    # WAHA_BASE_URL com fallback para desenvolvimento local
    _waha_base_url = os.getenv("WAHA_BASE_URL", "").strip()
    WAHA_BASE_URL: str = (
        _waha_base_url
        if _waha_base_url and _waha_base_url.startswith(("http://", "https://"))
        else "http://localhost:3000"  # Fallback seguro para desenvolvimento local
    )
    # WAHA API Key — deve ser definida via variável de ambiente
    _waha_api_key = os.getenv("WAHA_API_KEY", "").strip()
    WAHA_API_KEY: str = _waha_api_key  # String vazia se não configurada
    BROKER_PORT: int = int(os.getenv("BROKER_PORT", "8000"))
    BROKER_HOST: str = os.getenv("BROKER_HOST", "127.0.0.1")  # dev seguro; produção via env
    CORS_ORIGINS: list = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
    CORS_ALLOW_CREDENTIALS: bool = os.getenv("CORS_ALLOW_CREDENTIALS", "false").lower() in (
        "true",
        "1",
        "yes",
        "on",
    )
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    WAHA_AUTO_START: bool = os.getenv("WAHA_AUTO_START", "true").lower() in (
        "true",
        "1",
        "yes",
        "on",
    )
    WAHA_AUTO_START_SESSION: str = os.getenv("WAHA_AUTO_START_SESSION", "default")
    # WEBHOOK_URL: prioriza env, depois fallback para desenvolvimento local
    # IMPORTANTE: rota do webhook é /api/webhook (router montado com prefix="/api")
    _webhook_url_env = os.getenv("WEBHOOK_URL")
    WEBHOOK_URL: str = (
        _webhook_url_env
        if _webhook_url_env
        else "http://localhost:8000/api/webhook"  # Fallback seguro para desenvolvimento local
    )
    WEBHOOK_SECRET: str = os.getenv("WEBHOOK_SECRET", "")  # Opcional: para autenticação de webhook

    # MongoDB settings
    MONGODB_URI: str = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    MONGODB_DATABASE: str = os.getenv("MONGODB_DATABASE", "database_chatbot")

    # Redis settings
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")
    REDIS_MESSAGES_URL: str = os.getenv("REDIS_MESSAGES_URL", "redis://localhost:6380")

    # Upstash Redis REST API (prioridade sobre Redis tradicional)
    UPSTASH_REDIS_REST_URL: str = os.getenv("UPSTASH_REDIS_REST_URL", "")
    UPSTASH_REDIS_REST_TOKEN: str = os.getenv("UPSTASH_REDIS_REST_TOKEN", "")

    # JWT settings
    # AVISO DE SEGURANÇA: defina JWT_SECRET_KEY como segredo forte (≥32 chars) via variável
    # de ambiente. O valor padrão NÃO é seguro para produção.
    _JWT_SECRET_DEFAULT = "your-secret-key-change-in-production"
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", _JWT_SECRET_DEFAULT)
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

    def __init__(self):
        self.LOG_LEVEL = getattr(logging, self.LOG_LEVEL.upper(), logging.INFO)
        if self.JWT_SECRET_KEY == self._JWT_SECRET_DEFAULT:
            logging.getLogger(__name__).warning(
                "⚠️  SEGURANÇA: JWT_SECRET_KEY está usando o valor padrão inseguro. "
                "Defina JWT_SECRET_KEY como variável de ambiente em produção."
            )

    def dict(self) -> Dict[str, Any]:
        return {
            "WAHA_BASE_URL": self.WAHA_BASE_URL,
            "WAHA_API_KEY": self.WAHA_API_KEY,
            "BROKER_PORT": self.BROKER_PORT,
            "BROKER_HOST": self.BROKER_HOST,
            "CORS_ORIGINS": self.CORS_ORIGINS,
            "CORS_ALLOW_CREDENTIALS": self.CORS_ALLOW_CREDENTIALS,
            "LOG_LEVEL": self.LOG_LEVEL,
            "LOG_FORMAT": self.LOG_FORMAT,
            "WAHA_AUTO_START": self.WAHA_AUTO_START,
            "WAHA_AUTO_START_SESSION": self.WAHA_AUTO_START_SESSION,
            "MONGODB_URI": self.MONGODB_URI,
            "MONGODB_DATABASE": self.MONGODB_DATABASE,
            "REDIS_URL": self.REDIS_URL,
            "REDIS_MESSAGES_URL": self.REDIS_MESSAGES_URL,
            "JWT_SECRET_KEY": self.JWT_SECRET_KEY,
            "JWT_ALGORITHM": self.JWT_ALGORITHM,
            "JWT_ACCESS_TOKEN_EXPIRE_MINUTES": self.JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
        }


settings = Settings()
