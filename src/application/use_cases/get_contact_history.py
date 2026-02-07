"""
Use Case: Buscar Histórico de Mensagens de um Contato
Responsabilidade: Orquestrar busca com cache Redis (fast path) e fallback WAHA (slow path)

Fluxo:
1. Tenta buscar do Redis (cache hit → retorno imediato, ~1ms)
2. Se cache miss → busca do WAHA API (slow path, ~500ms-2s)
3. Salva resultado no Redis para próximas consultas
4. Retorna mensagens limpas e ordenadas

Benefícios:
- Reduz chamadas ao WAHA em ~90% (maioria são cache hits)
- Não onera MongoDB (mensagens são transientes por natureza)
- TTL de 24h garante auto-limpeza sem manutenção
"""
from typing import Dict, Any, List
from src.domain.interfaces.whatsapp_service import IWhatsAppService
from src.domain.interfaces.cache_repository import IMessageCacheRepository
from src.logger import get_logger

logger = get_logger("get_contact_history_usecase")


class GetContactHistoryUseCase:
    """Busca histórico de mensagens de um contato com cache Redis."""

    def __init__(
        self,
        whatsapp_service: IWhatsAppService,
        message_cache: IMessageCacheRepository,
    ):
        self.whatsapp_service = whatsapp_service
        self.message_cache = message_cache

    async def execute(
        self,
        company_id: str,
        chat_id: str,
        session: str = "default",
        limit: int = 30,
        force_refresh: bool = False,
    ) -> Dict[str, Any]:
        """
        Busca histórico de mensagens de um contato.

        Args:
            company_id: ID da empresa (multi-tenant)
            chat_id: ID do contato (ex: 5521999999999@s.whatsapp.net)
            session: Sessão WAHA (padrão: "default")
            limit: Máximo de mensagens (padrão: 30, máx: 50)
            force_refresh: Ignorar cache e buscar do WAHA

        Returns:
            Dict com messages, source (cache/waha), stats
        """
        logger.info(
            f"🔍 GetContactHistory: chat={chat_id}, "
            f"company={company_id}, limit={limit}, force={force_refresh}"
        )

        limit = min(limit, 50)  # Limitar a 50 mensagens máximo

        # ====================================================================
        # 1. FAST PATH: Tentar Redis primeiro (se não for force_refresh)
        # ====================================================================
        if not force_refresh:
            cached_messages = await self.message_cache.get_history(
                company_id=company_id,
                chat_id=chat_id,
                limit=limit,
            )

            if cached_messages:
                logger.info(
                    f"⚡ Cache HIT: {len(cached_messages)} mensagens "
                    f"para {chat_id}"
                )
                return self._build_response(
                    messages=cached_messages,
                    chat_id=chat_id,
                    source="cache",
                    limit=limit,
                )

        # ====================================================================
        # 2. SLOW PATH: Buscar do WAHA e cachear
        # ====================================================================
        logger.info(f"🌐 Cache MISS - buscando do WAHA para {chat_id}")

        try:
            raw_messages = await self.whatsapp_service.get_messages(
                session=session,
                chat_id=chat_id,
                limit=limit,
            )

            if not raw_messages:
                logger.info(f"📭 Nenhuma mensagem encontrada para {chat_id}")
                return self._build_response(
                    messages=[],
                    chat_id=chat_id,
                    source="waha",
                    limit=limit,
                )

            # 3. Salvar no Redis para próximas consultas
            saved = await self.message_cache.save_messages_bulk(
                company_id=company_id,
                chat_id=chat_id,
                messages=raw_messages,
            )

            logger.info(
                f"💾 {saved} mensagens cacheadas no Redis para {chat_id}"
            )

            # 4. Buscar do Redis (já limpo e ordenado pelo cache)
            cached = await self.message_cache.get_history(
                company_id=company_id,
                chat_id=chat_id,
                limit=limit,
            )

            messages = cached if cached else self._clean_messages(raw_messages)

            return self._build_response(
                messages=messages,
                chat_id=chat_id,
                source="waha",
                limit=limit,
                cached_count=saved,
            )

        except Exception as e:
            logger.error(
                f"❌ Erro ao buscar mensagens do WAHA: {e}", exc_info=True
            )
            return {
                "status": "error",
                "error": str(e)[:200],
                "chat_id": chat_id,
                "messages": [],
                "source": "error",
            }

    def _clean_messages(
        self, messages: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Limpa mensagens brutas removendo campos desnecessários."""
        cleaned = []
        for msg in messages:
            cleaned.append({
                "id": msg.get("id"),
                "timestamp": msg.get("timestamp"),
                "from": msg.get("from"),
                "fromMe": msg.get("fromMe", False),
                "body": msg.get("body", ""),
                "hasMedia": msg.get("hasMedia", False),
                "type": msg.get("type", "chat"),
            })
        return cleaned

    def _build_response(
        self,
        messages: List[Dict[str, Any]],
        chat_id: str,
        source: str,
        limit: int,
        cached_count: int = 0,
    ) -> Dict[str, Any]:
        """Monta resposta padronizada."""
        received = [m for m in messages if not m.get("fromMe", False)]
        sent = [m for m in messages if m.get("fromMe", False)]

        return {
            "status": "success",
            "chat_id": chat_id,
            "messages": messages,
            "source": source,
            "stats": {
                "total": len(messages),
                "received": len(received),
                "sent": len(sent),
                "limit_requested": limit,
                "cached_count": cached_count,
            },
            "last_message": messages[0] if messages else None,  # messages[0] pois estão ordenadas desc
        }
