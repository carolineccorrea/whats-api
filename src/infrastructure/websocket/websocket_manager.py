import asyncio
import json
import logging
import os
from datetime import datetime
from typing import Any, Awaitable, Callable, Dict, List, Optional, Set

from fastapi import WebSocket
from starlette.websockets import WebSocketState

from src.domain.interfaces.websocket_manager import IWebSocketManager

logger = logging.getLogger(__name__)

_REDIS_CHANNEL = "ws:events"


class WebSocketManager(IWebSocketManager):
    """
    WebSocket manager com suporte a broadcast distribuído via Redis Pub/Sub.

    Quando Redis está disponível:
      - broadcast_json() publica no canal Redis → todas as instâncias recebem
        via subscriber e entregam às suas conexões locais.
    Quando Redis não está disponível:
      - broadcast_json() faz broadcast direto nas conexões locais (single-instance).

    O envio para cada cliente é concorrente (asyncio.gather) com timeout de 2s,
    eliminando o gargalo anterior de N × 5s em série.
    """

    def __init__(self) -> None:
        self.active_connections: Set[WebSocket] = set()
        self.event_handlers: Dict[str, List[Callable[[Dict[str, Any]], Awaitable[None]]]] = {}
        self._connection_times: Dict[WebSocket, datetime] = {}
        self._redis_pub = None          # cliente Redis para publicar
        self._redis_sub = None          # cliente Redis dedicado ao Pub/Sub
        self._subscriber_task: Optional[asyncio.Task] = None

    # ------------------------------------------------------------------
    # Redis Pub/Sub lifecycle
    # ------------------------------------------------------------------

    async def _get_redis_publisher(self):
        """Lazy-init do cliente Redis para publicação. Retorna None se indisponível."""
        if self._redis_pub is not None:
            return self._redis_pub
        redis_url = os.getenv("REDIS_URL", "")
        if not redis_url:
            return None
        try:
            import redis.asyncio as aioredis
            self._redis_pub = aioredis.from_url(
                redis_url, encoding="utf-8", decode_responses=True,
                socket_connect_timeout=3, socket_timeout=3,
            )
            await self._redis_pub.ping()
            logger.info(f"WebSocketManager: publisher Redis conectado em {redis_url}")
        except Exception as exc:
            logger.warning(f"WebSocketManager: Redis indisponível para publisher ({exc}) — usando broadcast local")
            self._redis_pub = None
        return self._redis_pub

    async def start_subscriber(self) -> None:
        """
        Inicia o subscriber Redis Pub/Sub como background task.
        Deve ser chamado UMA VEZ no startup da aplicação.
        Cada instância subscreve o canal e entrega eventos às suas conexões locais.
        """
        redis_url = os.getenv("REDIS_URL", "")
        if not redis_url:
            logger.warning("WebSocketManager: REDIS_URL não configurado — subscriber distribuído desabilitado")
            return
        try:
            import redis.asyncio as aioredis
            self._redis_sub = aioredis.from_url(
                redis_url, encoding="utf-8", decode_responses=True,
                socket_connect_timeout=3,
            )
            self._subscriber_task = asyncio.create_task(self._run_subscriber())
            logger.info(f"WebSocketManager: subscriber Redis iniciado no canal '{_REDIS_CHANNEL}'")
        except Exception as exc:
            logger.warning(f"WebSocketManager: falha ao iniciar subscriber Redis: {exc}")

    async def _run_subscriber(self) -> None:
        """Loop interno: escuta o canal Redis e distribui para conexões locais."""
        pubsub = self._redis_sub.pubsub()
        await pubsub.subscribe(_REDIS_CHANNEL)
        try:
            async for message in pubsub.listen():
                if message["type"] == "message":
                    try:
                        data = json.loads(message["data"])
                        await self._local_broadcast(data)
                    except Exception as exc:
                        logger.error(f"WebSocketManager: erro ao processar mensagem Redis: {exc}")
        except asyncio.CancelledError:
            pass
        except Exception as exc:
            logger.error(f"WebSocketManager: subscriber encerrado inesperadamente: {exc}")
        finally:
            try:
                await pubsub.unsubscribe(_REDIS_CHANNEL)
            except Exception:
                pass

    async def stop_subscriber(self) -> None:
        """Cancela o subscriber task no shutdown da aplicação."""
        if self._subscriber_task and not self._subscriber_task.done():
            self._subscriber_task.cancel()
            try:
                await self._subscriber_task
            except asyncio.CancelledError:
                pass
        if self._redis_sub:
            try:
                await self._redis_sub.aclose()
            except Exception:
                pass
        if self._redis_pub:
            try:
                await self._redis_pub.aclose()
            except Exception:
                pass

    # ------------------------------------------------------------------
    # IWebSocketManager interface
    # ------------------------------------------------------------------

    async def connect(self, websocket: WebSocket) -> None:
        try:
            await websocket.accept()
            self.active_connections.add(websocket)
            self._connection_times[websocket] = datetime.utcnow()
            logger.info(f"✅ WebSocket connected. Total: {len(self.active_connections)}")
        except Exception as exc:
            logger.error(f"❌ Error accepting WebSocket: {exc}")
            raise

    def disconnect(self, websocket: WebSocket) -> None:
        self.active_connections.discard(websocket)
        self._connection_times.pop(websocket, None)
        logger.info(f"🔌 WebSocket disconnected. Remaining: {len(self.active_connections)}")

    async def broadcast_json(self, data: Dict[str, Any]) -> None:
        """
        Publica evento no Redis para que TODAS as instâncias distribuam às suas
        conexões locais. Cai para broadcast local se Redis não estiver disponível.
        """
        redis = await self._get_redis_publisher()
        if redis is not None:
            try:
                await redis.publish(_REDIS_CHANNEL, json.dumps(data))
                logger.debug(f"📡 Publicado no Redis canal '{_REDIS_CHANNEL}': {data.get('event')}")
                return
            except Exception as exc:
                logger.warning(f"WebSocketManager: falha ao publicar no Redis ({exc}) — broadcast local")
        # Fallback: broadcast direto (dev / Redis offline)
        await self._local_broadcast(data)

    def register_event_handler(
        self, event_type: str, handler: Callable[[Dict[str, Any]], Awaitable[None]]
    ) -> None:
        self.event_handlers.setdefault(event_type, []).append(handler)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _local_broadcast(self, data: Dict[str, Any]) -> None:
        """
        Envia dados para todas as conexões WebSocket DESTA instância.
        Cada envio é concorrente (asyncio.gather) com timeout individual de 2s,
        eliminando o gargalo de N × timeout em série.
        """
        if not self.active_connections:
            return

        event_type = data.get("event", "unknown")

        # Executar handlers de evento registrados
        for handler in self.event_handlers.get(event_type, []):
            try:
                await handler(data)
            except Exception as exc:
                logger.error(f"Erro no event handler '{event_type}': {exc}")

        connections_snapshot = list(self.active_connections)
        logger.info(f"📡 Broadcasting '{event_type}' para {len(connections_snapshot)} clientes locais")

        disconnected: Set[WebSocket] = set()
        tasks = [
            self._send_to_client(conn, data, disconnected)
            for conn in connections_snapshot
            if conn.client_state == WebSocketState.CONNECTED
            or disconnected.add(conn) is None  # marca inválidas imediatamente
        ]
        # Filtra nulos (add retorna None, então a expressão acima nunca adiciona None à lista)
        tasks = [t for t in tasks if t is not None]

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

        for conn in disconnected:
            self.active_connections.discard(conn)
            self._connection_times.pop(conn, None)

    async def _send_to_client(
        self,
        connection: WebSocket,
        data: Dict[str, Any],
        disconnected: Set[WebSocket],
    ) -> None:
        """Envia para um único cliente com timeout curto. Marca como desconectado em falha."""
        try:
            await asyncio.wait_for(connection.send_json(data), timeout=2.0)
        except asyncio.TimeoutError:
            logger.warning("⏰ Timeout sending to WebSocket client (2s)")
            disconnected.add(connection)
        except Exception as exc:
            logger.debug(f"WebSocket client send failed: {exc}")
            disconnected.add(connection)

    def get_connection_count(self) -> int:
        return len(self.active_connections)

    def get_stats(self) -> Dict[str, Any]:
        return {
            "active_connections": len(self.active_connections),
            "event_handler_types": list(self.event_handlers.keys()),
            "redis_enabled": self._redis_pub is not None,
        }


# Instância global — subscriber Redis é iniciado no startup da aplicação
manager = WebSocketManager()
