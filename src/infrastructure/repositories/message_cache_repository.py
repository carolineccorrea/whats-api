"""Repository para cache de histórico de mensagens - Implementação Upstash Redis."""

import json
import time
from typing import Any, Dict, List, Optional

from src.domain.interfaces.cache_repository import IMessageCacheRepository
from src.logger import get_logger

logger = get_logger("message_cache_repository")

MAX_MESSAGES_PER_CONTACT = 30
DEFAULT_TTL_SECONDS = 86400  # 24 horas
KEY_PREFIX = "msg_history"


class UpstashMessageCacheRepository(IMessageCacheRepository):
    """Repository para histórico de mensagens usando Upstash Redis REST API."""

    def __init__(self, rest_url: str, rest_token: str):
        """Inicializa repositório com credenciais Upstash."""
        self.rest_url = rest_url.rstrip("/")
        self.rest_token = rest_token
        self._stats = {
            "messages_saved": 0,
            "messages_read": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "trims": 0,
        }
        self._initialized = False

        try:
            from upstash_redis.asyncio import Redis

            self._redis = Redis(url=self.rest_url, token=self.rest_token)
            self._initialized = True
            logger.info(f"✅ MessageCacheRepository conectado ao Upstash (ASYNC): {self.rest_url}")
        except ImportError:
            logger.error("❌ upstash-redis não instalado. Instale com: pip install upstash-redis")
            self._redis = None
        except Exception as e:
            logger.error(f"❌ Erro ao conectar Upstash Redis: {e}")
            self._redis = None

    def _make_key(self, company_id: str, chat_id: str) -> str:
        """Gera chave Redis: msg_history:{company_id}:{chat_id}"""
        return f"{KEY_PREFIX}:{company_id}:{chat_id}"

    def _clean_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Limpa mensagem mantendo apenas campos essenciais."""
        clean = {
            "id": message.get("id") or message.get("messageId"),
            "timestamp": message.get("timestamp") or int(time.time()),
            "from": message.get("from") or message.get("chatId"),
            "fromMe": message.get("fromMe", False),
            "body": message.get("body", ""),
            "hasMedia": message.get("hasMedia", False),
            "type": message.get("type", "chat"),
        }

        media = message.get("media")
        if media and isinstance(media, dict) and "error" not in media:
            clean["media"] = {
                "mimetype": media.get("mimetype"),
                "filename": media.get("filename"),
            }

        if message.get("ack") is not None:
            clean["ack"] = message.get("ack")
            clean["ackName"] = message.get("ackName", "UNKNOWN")

        return clean

    async def save_message(
        self, company_id: str, chat_id: str, message: Dict[str, Any]
    ) -> bool:
        """Salva uma mensagem no histórico do contato."""
        if not self._initialized or not self._redis:
            logger.debug(f"⚠️ Upstash não disponível, skip save para {chat_id}")
            return False

        try:
            key = self._make_key(company_id, chat_id)
            clean_msg = self._clean_message(message)
            timestamp = clean_msg.get("timestamp", int(time.time()))
            msg_json = json.dumps(clean_msg, ensure_ascii=False)

            await self._redis.zadd(key, {msg_json: timestamp})
            await self._redis.zremrangebyrank(key, 0, -(MAX_MESSAGES_PER_CONTACT + 1))
            await self._redis.expire(key, DEFAULT_TTL_SECONDS)

            self._stats["messages_saved"] += 1
            logger.debug(f"💾 Mensagem salva em {key} (timestamp={timestamp})")
            return True

        except Exception as e:
            logger.error(f"❌ Erro ao salvar mensagem no Upstash: {e}")
            return False

    async def save_messages_bulk(
        self, company_id: str, chat_id: str, messages: List[Dict[str, Any]]
    ) -> int:
        """Salva múltiplas mensagens de uma vez."""
        if not messages or not self._initialized or not self._redis:
            return 0

        try:
            key = self._make_key(company_id, chat_id)
            mapping = {}

            for msg in messages:
                clean_msg = self._clean_message(msg)
                timestamp = clean_msg.get("timestamp", int(time.time()))
                msg_json = json.dumps(clean_msg, ensure_ascii=False)
                mapping[msg_json] = timestamp

            if not mapping:
                return 0

            await self._redis.zadd(key, mapping)
            await self._redis.zremrangebyrank(key, 0, -(MAX_MESSAGES_PER_CONTACT + 1))
            await self._redis.expire(key, DEFAULT_TTL_SECONDS)

            saved = len(mapping)
            self._stats["messages_saved"] += saved
            logger.info(f"💾 {saved} mensagens salvas em bulk para {chat_id}")
            return saved

        except Exception as e:
            logger.error(f"❌ Erro ao salvar mensagens em bulk: {e}")
            return 0

    async def get_history(
        self, company_id: str, chat_id: str, limit: int = MAX_MESSAGES_PER_CONTACT
    ) -> Optional[List[Dict[str, Any]]]:
        """Busca histórico de mensagens de um contato."""
        if not self._initialized or not self._redis:
            logger.debug(f"📭 Upstash não disponível para {chat_id}")
            return None

        try:
            key = self._make_key(company_id, chat_id)
            count = await self._redis.zcard(key)

            if count == 0:
                self._stats["cache_misses"] += 1
                logger.debug(f"📭 Cache MISS para {chat_id}")
                return None

            raw_messages = await self._redis.zrange(key, -limit, -1)

            if not raw_messages:
                self._stats["cache_misses"] += 1
                return None

            await self._redis.expire(key, DEFAULT_TTL_SECONDS)

            messages = []
            for raw in raw_messages:
                try:
                    messages.append(json.loads(raw))
                except json.JSONDecodeError:
                    logger.warning(f"⚠️ Mensagem inválida no cache: {raw[:50]}")

            self._stats["cache_hits"] += 1
            self._stats["messages_read"] += len(messages)
            logger.debug(f"📬 Cache HIT para {chat_id}: {len(messages)} mensagens")
            return messages

        except Exception as e:
            logger.error(f"❌ Erro ao buscar histórico do Upstash: {e}")
            return None

    async def get_message_count(self, company_id: str, chat_id: str) -> int:
        """Retorna quantidade de mensagens no cache para um contato."""
        if not self._initialized or not self._redis:
            return 0

        try:
            key = self._make_key(company_id, chat_id)
            return await self._redis.zcard(key)
        except Exception:
            return 0

    async def clear_contact_history(
        self, company_id: str, chat_id: str
    ) -> bool:
        """Remove histórico de um contato específico."""
        if not self._initialized or not self._redis:
            return False

        try:
            key = self._make_key(company_id, chat_id)
            await self._redis.delete(key)
            logger.info(f"🗑️ Histórico removido para {chat_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Erro ao limpar histórico: {e}")
            return False

    async def clear_company_history(self, company_id: str) -> int:
        """Remove todo histórico de uma empresa."""
        if not self._initialized or not self._redis:
            return 0

        try:
            pattern = f"{KEY_PREFIX}:{company_id}:*"
            keys = await self._redis.keys(pattern)

            if keys:
                for key in keys:
                    await self._redis.delete(key)

            logger.info(f"🗑️ {len(keys) if keys else 0} históricos removidos para empresa {company_id}")
            return len(keys) if keys else 0
        except Exception as e:
            logger.error(f"❌ Erro ao limpar históricos da empresa: {e}")
            return 0

    async def get_stats(self, company_id: Optional[str] = None) -> Dict[str, Any]:
        """Retorna estatísticas do cache de histórico."""
        if not self._initialized or not self._redis:
            return {
                "error": "Upstash not available",
                "operations": self._stats.copy(),
            }

        try:
            pattern = (
                f"{KEY_PREFIX}:{company_id}:*"
                if company_id
                else f"{KEY_PREFIX}:*"
            )

            contact_count = 0
            total_messages = 0
            keys = await self._redis.keys(pattern)

            if keys:
                for key in keys:
                    contact_count += 1
                    total_messages += await self._redis.zcard(key)

            return {
                "contacts_cached": contact_count,
                "total_messages_cached": total_messages,
                "max_messages_per_contact": MAX_MESSAGES_PER_CONTACT,
                "ttl_seconds": DEFAULT_TTL_SECONDS,
                "redis_provider": "Upstash (REST API)",
                "operations": self._stats.copy(),
            }
        except Exception as e:
            logger.error(f"❌ Erro ao obter stats: {e}")
            return {"error": str(e), "operations": self._stats.copy()}


# Singleton
_instance: Optional[UpstashMessageCacheRepository] = None


def get_message_cache_repository() -> Optional[UpstashMessageCacheRepository]:
    """Obtém instância singleton do repositório."""
    global _instance
    if _instance is None:
        from src.config import settings

        if not settings.UPSTASH_REDIS_REST_URL or not settings.UPSTASH_REDIS_REST_TOKEN:
            logger.error(
                "❌ UPSTASH_REDIS_REST_URL ou UPSTASH_REDIS_REST_TOKEN não configuradas"
            )
            return None
        else:
            _instance = UpstashMessageCacheRepository(
                rest_url=settings.UPSTASH_REDIS_REST_URL,
                rest_token=settings.UPSTASH_REDIS_REST_TOKEN
            )
            logger.info("📦 MessageCacheRepository singleton criado (Upstash)")

    return _instance
