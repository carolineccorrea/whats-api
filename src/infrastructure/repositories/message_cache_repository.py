"""Repository para cache de histórico de mensagens - Implementação Upstash Redis.

Estrutura de dados no Redis (por contato):
  ZSET  msg_history:{co}:{chat}    → member = msg_id,  score = timestamp
  HASH  msg_data:{co}:{chat}       → field  = msg_id,  value = JSON

Invariante: ZADD NX + HSETNX garantem que o PRIMEIRO save de um msg_id é
imutável — webhook que chega primeiro nunca será sobrescrito por um bulk-fetch
posterior do WAHA, eliminando duplicatas e regressões de dados.
"""

import json
import time
from typing import Any, Dict, List, Optional

from src.domain.interfaces.cache_repository import IMessageCacheRepository
from src.logger import get_logger

logger = get_logger("message_cache_repository")

MAX_MESSAGES_PER_CONTACT = 30
DEFAULT_TTL_SECONDS = 86400  # 24 horas
KEY_PREFIX = "msg_history"
DATA_PREFIX = "msg_data"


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
        """Chave do ZSET (ordenação por timestamp): msg_history:{co}:{chat}"""
        return f"{KEY_PREFIX}:{company_id}:{chat_id}"

    def _make_data_key(self, company_id: str, chat_id: str) -> str:
        """Chave do HASH (dados por msg_id): msg_data:{co}:{chat}"""
        return f"{DATA_PREFIX}:{company_id}:{chat_id}"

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

    async def save_message(self, company_id: str, chat_id: str, message: Dict[str, Any]) -> bool:
        """Salva uma mensagem no histórico do contato.

        Usa ZADD NX + HSETNX: se o msg_id já existir, nada é alterado.
        Isso garante que o primeiro dado salvo (geralmente via webhook) é
        preservado intacto, sem sobrescrita por fetches posteriores do WAHA.
        """
        if not self._initialized or not self._redis:
            logger.debug(f"⚠️ Upstash não disponível, skip save para {chat_id}")
            return False

        try:
            key = self._make_key(company_id, chat_id)
            data_key = self._make_data_key(company_id, chat_id)
            clean_msg = self._clean_message(message)
            msg_id = clean_msg.get("id")
            timestamp = clean_msg.get("timestamp", int(time.time()))

            if not msg_id:
                logger.warning(f"⚠️ Mensagem sem ID, ignorando para {chat_id}")
                return False

            msg_json = json.dumps(clean_msg, ensure_ascii=False)

            # ZADD NX: adiciona apenas se esse msg_id ainda não existe no ZSET
            await self._redis.zadd(key, {msg_id: timestamp}, nx=True)
            # HSETNX: armazena o JSON apenas se esse msg_id ainda não existe no HASH
            await self._redis.hsetnx(data_key, msg_id, msg_json)

            # Trim: mantém apenas os MAX_MESSAGES mais recentes por score
            count = await self._redis.zcard(key)
            if count > MAX_MESSAGES_PER_CONTACT:
                await self._redis.zremrangebyrank(key, 0, count - MAX_MESSAGES_PER_CONTACT - 1)
                self._stats["trims"] += 1

            await self._redis.expire(key, DEFAULT_TTL_SECONDS)
            await self._redis.expire(data_key, DEFAULT_TTL_SECONDS)

            self._stats["messages_saved"] += 1
            logger.debug(f"💾 Mensagem {msg_id} salva em {key} (ts={timestamp})")
            return True

        except Exception as e:
            logger.error(f"❌ Erro ao salvar mensagem no Upstash: {e}")
            return False

    async def save_messages_bulk(
        self, company_id: str, chat_id: str, messages: List[Dict[str, Any]]
    ) -> int:
        """Salva múltiplas mensagens de uma vez.

        Apenas msg_ids que ainda não existem no ZSET/HASH são gravados (NX).
        Mensagens já cacheadas (ex: via webhook) permanecem inalteradas.
        """
        if not messages or not self._initialized or not self._redis:
            return 0

        try:
            key = self._make_key(company_id, chat_id)
            data_key = self._make_data_key(company_id, chat_id)

            # Descobre quais IDs já estão no HASH para evitar chamadas desnecessárias
            all_ids = []
            id_to_clean: Dict[str, Dict[str, Any]] = {}
            for msg in messages:
                clean_msg = self._clean_message(msg)
                msg_id = clean_msg.get("id")
                if msg_id and msg_id not in id_to_clean:
                    id_to_clean[msg_id] = clean_msg
                    all_ids.append(msg_id)

            if not all_ids:
                return 0

            # Identifica quais IDs já existem no HASH (não devem ser sobrescritos)
            existing_vals = await self._redis.hmget(data_key, *all_ids)
            existing_ids = {
                msg_id for msg_id, val in zip(all_ids, existing_vals) if val is not None
            }
            new_ids = [mid for mid in all_ids if mid not in existing_ids]

            if not new_ids:
                logger.debug(f"💡 Todos os {len(all_ids)} msg_ids já estavam em cache para {chat_id}")
                return 0

            # ZADD NX em bloco para novos IDs
            zset_mapping = {
                mid: id_to_clean[mid].get("timestamp", int(time.time()))
                for mid in new_ids
            }
            await self._redis.zadd(key, zset_mapping, nx=True)

            # HSET em bloco para novos IDs (HSETNX não tem variante bulk, usamos HSET se key inexistente)
            hash_mapping = {
                mid: json.dumps(id_to_clean[mid], ensure_ascii=False)
                for mid in new_ids
            }
            await self._redis.hset(data_key, mapping=hash_mapping)

            # Trim ao máximo permitido
            count = await self._redis.zcard(key)
            if count > MAX_MESSAGES_PER_CONTACT:
                await self._redis.zremrangebyrank(key, 0, count - MAX_MESSAGES_PER_CONTACT - 1)
                self._stats["trims"] += 1

            await self._redis.expire(key, DEFAULT_TTL_SECONDS)
            await self._redis.expire(data_key, DEFAULT_TTL_SECONDS)

            saved = len(new_ids)
            self._stats["messages_saved"] += saved
            logger.info(
                f"💾 {saved} novas mensagens salvas para {chat_id} "
                f"({len(existing_ids)} já existiam — não sobrescritas)"
            )
            return saved

        except Exception as e:
            logger.error(f"❌ Erro ao salvar mensagens em bulk: {e}")
            return 0

    async def get_history(
        self, company_id: str, chat_id: str, limit: int = MAX_MESSAGES_PER_CONTACT
    ) -> Optional[List[Dict[str, Any]]]:
        """Busca histórico de mensagens de um contato.

        Fluxo:
        1. ZRANGE: obtém os `limit` msg_ids mais recentes (por score/timestamp)
        2. HMGET: busca o JSON de cada msg_id no HASH de dados
        3. Retorna lista limpa e ordenada por timestamp (asc → cronológico)
        """
        if not self._initialized or not self._redis:
            logger.debug(f"📭 Upstash não disponível para {chat_id}")
            return None

        try:
            key = self._make_key(company_id, chat_id)
            data_key = self._make_data_key(company_id, chat_id)

            count = await self._redis.zcard(key)
            if count == 0:
                self._stats["cache_misses"] += 1
                logger.debug(f"📭 Cache MISS para {chat_id}")
                return None

            # IDs mais recentes (ordem ascendente de timestamp → cronológica)
            msg_ids = await self._redis.zrange(key, -limit, -1)
            if not msg_ids:
                self._stats["cache_misses"] += 1
                return None

            # Renova TTL
            await self._redis.expire(key, DEFAULT_TTL_SECONDS)
            await self._redis.expire(data_key, DEFAULT_TTL_SECONDS)

            # Busca JSONs em uma única chamada Redis
            raw_jsons = await self._redis.hmget(data_key, *msg_ids)

            messages = []
            for msg_id, raw in zip(msg_ids, raw_jsons):
                if raw is None:
                    logger.warning(f"⚠️ msg_id {msg_id} no ZSET mas ausente no HASH para {chat_id}")
                    continue
                try:
                    messages.append(json.loads(raw) if isinstance(raw, str) else raw)
                except (json.JSONDecodeError, TypeError):
                    logger.warning(f"⚠️ JSON inválido para msg_id {msg_id}")

            if not messages:
                self._stats["cache_misses"] += 1
                return None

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

    async def clear_contact_history(self, company_id: str, chat_id: str) -> bool:
        """Remove histórico de um contato específico (ZSET + HASH)."""
        if not self._initialized or not self._redis:
            return False

        try:
            key = self._make_key(company_id, chat_id)
            data_key = self._make_data_key(company_id, chat_id)
            await self._redis.delete(key)
            await self._redis.delete(data_key)
            logger.info(f"🗑️ Histórico removido para {chat_id} (ZSET + HASH)")
            return True
        except Exception as e:
            logger.error(f"❌ Erro ao limpar histórico: {e}")
            return False

    async def clear_company_history(self, company_id: str) -> int:
        """Remove todo histórico de uma empresa (ZSET + HASH)."""
        if not self._initialized or not self._redis:
            return 0

        try:
            zset_keys = await self._redis.keys(f"{KEY_PREFIX}:{company_id}:*")
            data_keys = await self._redis.keys(f"{DATA_PREFIX}:{company_id}:*")
            all_keys = (zset_keys or []) + (data_keys or [])

            for key in all_keys:
                await self._redis.delete(key)

            count = len(zset_keys) if zset_keys else 0
            logger.info(f"🗑️ {count} históricos removidos para empresa {company_id} (ZSET + HASH)")
            return count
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
            pattern = f"{KEY_PREFIX}:{company_id}:*" if company_id else f"{KEY_PREFIX}:*"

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
            logger.error("❌ UPSTASH_REDIS_REST_URL ou UPSTASH_REDIS_REST_TOKEN não configuradas")
            return None
        else:
            _instance = UpstashMessageCacheRepository(
                rest_url=settings.UPSTASH_REDIS_REST_URL,
                rest_token=settings.UPSTASH_REDIS_REST_TOKEN,
            )
            logger.info("📦 MessageCacheRepository singleton criado (Upstash)")

    return _instance
