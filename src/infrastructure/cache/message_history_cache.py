"""
Message History Cache - Redis Sorted Sets para histórico de mensagens por contato.

Estratégia:
- Sorted Set (ZSET) por contato: key = messages:{company_id}:{chat_id}
- Score = timestamp da mensagem (ordenação natural)
- Valor = JSON serializado da mensagem limpa
- Trim automático: mantém apenas as últimas MAX_MESSAGES mensagens
- TTL de 24h: auto-limpeza de conversas inativas (renova a cada interação)

Vantagens sobre MongoDB para mensagens:
- Leitura O(log(N)) vs query + sort no MongoDB
- Trim atômico (ZREMRANGEBYRANK) sem precisar de aggregation
- TTL nativo sem precisar de índice TTL
- Sem custo de I/O em disco para dados temporários
"""
import json
import time
from typing import Any, Dict, List, Optional
from src.logger import get_logger

logger = get_logger("message_history_cache")

# Configurações
MAX_MESSAGES_PER_CONTACT = 30
DEFAULT_TTL_SECONDS = 86400  # 24 horas
KEY_PREFIX = "msg_history"


class MessageHistoryCache:
    """Cache de histórico de mensagens por contato usando Redis Sorted Sets."""

    def __init__(self, redis_url: str = "redis://localhost:6380"):
        self.redis_url = redis_url
        self._redis = None
        self._stats = {
            "messages_saved": 0,
            "messages_read": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "trims": 0,
        }

    async def _get_redis(self):
        """Lazy init da conexão Redis."""
        if self._redis is None:
            try:
                import redis.asyncio as aioredis

                self._redis = aioredis.from_url(
                    self.redis_url,
                    encoding="utf-8",
                    decode_responses=True,
                    socket_timeout=5,
                    socket_connect_timeout=5,
                    retry_on_timeout=True,
                )
                await self._redis.ping()
                logger.info(f"✅ MessageHistoryCache conectado ao Redis: {self.redis_url}")
            except Exception as e:
                logger.error(f"❌ Erro ao conectar Redis para histórico: {e}")
                self._redis = None
                raise
        return self._redis

    def _make_key(self, company_id: str, chat_id: str) -> str:
        """Gera chave Redis: msg_history:{company_id}:{chat_id}"""
        return f"{KEY_PREFIX}:{company_id}:{chat_id}"

    def _clean_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Limpa mensagem mantendo apenas campos essenciais.
        Reduz uso de memória no Redis (~70% menor que mensagem bruta).
        """
        clean = {
            "id": message.get("id") or message.get("messageId"),
            "timestamp": message.get("timestamp") or int(time.time()),
            "from": message.get("from") or message.get("chatId"),
            "fromMe": message.get("fromMe", False),
            "body": message.get("body", ""),
            "hasMedia": message.get("hasMedia", False),
            "type": message.get("type", "chat"),
        }

        # Incluir info de mídia se existir
        media = message.get("media")
        if media and isinstance(media, dict) and "error" not in media:
            clean["media"] = {
                "mimetype": media.get("mimetype"),
                "filename": media.get("filename"),
            }

        # Ack status se disponível
        if message.get("ack") is not None:
            clean["ack"] = message.get("ack")
            clean["ackName"] = message.get("ackName", "UNKNOWN")

        return clean

    # ========================================================================
    # WRITE OPERATIONS
    # ========================================================================

    async def save_message(
        self,
        company_id: str,
        chat_id: str,
        message: Dict[str, Any],
    ) -> bool:
        """
        Salva uma mensagem no histórico do contato.

        Operação atômica:
        1. ZADD - adiciona mensagem com score = timestamp
        2. ZREMRANGEBYRANK - mantém apenas as últimas MAX_MESSAGES
        3. EXPIRE - renova TTL de 24h

        Args:
            company_id: ID da empresa (multi-tenant)
            chat_id: ID do contato/grupo
            message: Dados da mensagem (bruto do webhook ou WAHA)

        Returns:
            True se salvou com sucesso
        """
        try:
            redis = await self._get_redis()
            key = self._make_key(company_id, chat_id)

            # Limpar e serializar mensagem
            clean_msg = self._clean_message(message)
            timestamp = clean_msg.get("timestamp", int(time.time()))
            msg_json = json.dumps(clean_msg, ensure_ascii=False)

            # Pipeline atômico: ZADD + TRIM + EXPIRE
            pipe = redis.pipeline()
            pipe.zadd(key, {msg_json: timestamp})
            pipe.zremrangebyrank(key, 0, -(MAX_MESSAGES_PER_CONTACT + 1))  # Mantém últimas N
            pipe.expire(key, DEFAULT_TTL_SECONDS)
            results = await pipe.execute()

            added = results[0]  # ZADD retorna qtd adicionada
            trimmed = results[1]  # ZREMRANGEBYRANK retorna qtd removida

            self._stats["messages_saved"] += 1
            if trimmed > 0:
                self._stats["trims"] += 1

            logger.debug(
                f"💾 Mensagem salva em {key} "
                f"(added={added}, trimmed={trimmed})"
            )
            return True

        except Exception as e:
            logger.error(f"❌ Erro ao salvar mensagem no Redis: {e}")
            return False

    async def save_messages_bulk(
        self,
        company_id: str,
        chat_id: str,
        messages: List[Dict[str, Any]],
    ) -> int:
        """
        Salva múltiplas mensagens de uma vez (usado no lazy load do WAHA).

        Args:
            company_id: ID da empresa
            chat_id: ID do contato
            messages: Lista de mensagens

        Returns:
            Quantidade de mensagens salvas
        """
        if not messages:
            return 0

        try:
            redis = await self._get_redis()
            key = self._make_key(company_id, chat_id)

            # Preparar mapping {json: score} para ZADD
            mapping = {}
            for msg in messages:
                clean_msg = self._clean_message(msg)
                timestamp = clean_msg.get("timestamp", int(time.time()))
                msg_json = json.dumps(clean_msg, ensure_ascii=False)
                mapping[msg_json] = timestamp

            if not mapping:
                return 0

            # Pipeline: ZADD bulk + TRIM + EXPIRE
            pipe = redis.pipeline()
            pipe.zadd(key, mapping)
            pipe.zremrangebyrank(key, 0, -(MAX_MESSAGES_PER_CONTACT + 1))
            pipe.expire(key, DEFAULT_TTL_SECONDS)
            results = await pipe.execute()

            saved = results[0]
            self._stats["messages_saved"] += saved

            logger.info(
                f"💾 {saved} mensagens salvas em bulk para {chat_id} "
                f"(total enviado: {len(messages)})"
            )
            return saved

        except Exception as e:
            logger.error(f"❌ Erro ao salvar mensagens em bulk: {e}")
            return 0

    # ========================================================================
    # READ OPERATIONS
    # ========================================================================

    async def get_history(
        self,
        company_id: str,
        chat_id: str,
        limit: int = MAX_MESSAGES_PER_CONTACT,
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Busca histórico de mensagens de um contato do Redis.

        Args:
            company_id: ID da empresa
            chat_id: ID do contato
            limit: Máximo de mensagens (padrão: 30)

        Returns:
            Lista de mensagens ordenadas por timestamp (mais antiga → mais recente)
            None se não existe no cache (cache miss)
        """
        try:
            redis = await self._get_redis()
            key = self._make_key(company_id, chat_id)

            # Verificar se existe
            exists = await redis.exists(key)
            if not exists:
                self._stats["cache_misses"] += 1
                logger.debug(f"📭 Cache MISS para {chat_id}")
                return None

            # ZRANGE com scores em ordem crescente (mais antiga primeiro)
            raw_messages = await redis.zrange(key, -limit, -1)

            if not raw_messages:
                self._stats["cache_misses"] += 1
                return None

            # Renovar TTL a cada leitura
            await redis.expire(key, DEFAULT_TTL_SECONDS)

            # Deserializar
            messages = []
            for raw in raw_messages:
                try:
                    messages.append(json.loads(raw))
                except json.JSONDecodeError:
                    logger.warning(f"⚠️ Mensagem inválida no cache: {raw[:50]}")

            self._stats["cache_hits"] += 1
            self._stats["messages_read"] += len(messages)

            logger.debug(
                f"📬 Cache HIT para {chat_id}: {len(messages)} mensagens"
            )
            return messages

        except Exception as e:
            logger.error(f"❌ Erro ao buscar histórico do Redis: {e}")
            return None

    async def get_message_count(
        self, company_id: str, chat_id: str
    ) -> int:
        """Retorna quantidade de mensagens no cache para um contato."""
        try:
            redis = await self._get_redis()
            key = self._make_key(company_id, chat_id)
            return await redis.zcard(key)
        except Exception:
            return 0

    # ========================================================================
    # MANAGEMENT OPERATIONS
    # ========================================================================

    async def clear_contact_history(
        self, company_id: str, chat_id: str
    ) -> bool:
        """Remove histórico de um contato específico."""
        try:
            redis = await self._get_redis()
            key = self._make_key(company_id, chat_id)
            await redis.delete(key)
            logger.info(f"🗑️ Histórico removido para {chat_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Erro ao limpar histórico: {e}")
            return False

    async def clear_company_history(self, company_id: str) -> int:
        """Remove todo histórico de uma empresa."""
        try:
            redis = await self._get_redis()
            pattern = f"{KEY_PREFIX}:{company_id}:*"
            keys = []
            async for key in redis.scan_iter(match=pattern, count=100):
                keys.append(key)
            if keys:
                await redis.delete(*keys)
            logger.info(f"🗑️ {len(keys)} históricos removidos para empresa {company_id}")
            return len(keys)
        except Exception as e:
            logger.error(f"❌ Erro ao limpar históricos da empresa: {e}")
            return 0

    async def get_stats(self, company_id: Optional[str] = None) -> Dict[str, Any]:
        """Retorna estatísticas do cache de histórico."""
        try:
            redis = await self._get_redis()

            pattern = (
                f"{KEY_PREFIX}:{company_id}:*"
                if company_id
                else f"{KEY_PREFIX}:*"
            )

            contact_count = 0
            total_messages = 0
            async for key in redis.scan_iter(match=pattern, count=100):
                contact_count += 1
                total_messages += await redis.zcard(key)

            info = await redis.info("memory")

            return {
                "contacts_cached": contact_count,
                "total_messages_cached": total_messages,
                "max_messages_per_contact": MAX_MESSAGES_PER_CONTACT,
                "ttl_seconds": DEFAULT_TTL_SECONDS,
                "redis_memory": info.get("used_memory_human", "N/A"),
                "operations": self._stats.copy(),
            }
        except Exception as e:
            logger.error(f"❌ Erro ao obter stats: {e}")
            return {"error": str(e), "operations": self._stats.copy()}

    async def close(self):
        """Fecha conexão Redis."""
        if self._redis:
            await self._redis.close()
            self._redis = None
            logger.info("🔌 MessageHistoryCache desconectado")


# Singleton
_instance: Optional[MessageHistoryCache] = None


def get_message_history_cache(redis_url: str = None) -> MessageHistoryCache:
    """Obtém instância singleton do MessageHistoryCache."""
    global _instance
    if _instance is None:
        from src.config import settings
        url = redis_url or settings.REDIS_MESSAGES_URL
        _instance = MessageHistoryCache(redis_url=url)
        logger.info(f"📦 MessageHistoryCache singleton criado: {url}")
    return _instance
