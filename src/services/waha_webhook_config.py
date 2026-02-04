"""
WAHA Webhook Configuration Service
Configura a sessão WAHA para enviar eventos via webhook em tempo real.
Documentação: https://waha.devlike.pro/docs/how-to/events/
"""

import logging
import httpx
import os
from typing import Optional, Dict, Any
from src.infrastructure.adapters.waha_client import WAHAClient

logger = logging.getLogger(__name__)

# Carregar variáveis de ambiente
NGROK_PUBLIC_URL = os.getenv("NGROK_PUBLIC_URL", "http://localhost:8000")
WEBHOOK_PATH = os.getenv("WEBHOOK_PATH", "/webhook")
WEBHOOK_URL = os.getenv("WEBHOOK_URL", f"{NGROK_PUBLIC_URL}{WEBHOOK_PATH}")


class WAHAWebhookConfig:
    """
    Gerencia a configuração de webhooks para sessões WAHA.
    
    Configura uma sessão WAHA para enviar eventos (message, session.status, etc)
    para um endpoint webhook local em tempo real.
    
    Exemplo:
        config = WAHAWebhookConfig()
        await config.configure_webhook_for_session(
            session_name="default",
            webhook_url="http://localhost:8000/webhook",
            events=["message"]
        )
    """
    
    def __init__(self, waha_url: str = None, api_key: str = None):
        """
        Inicializa o configurador de webhooks.
        
        Args:
            waha_url: URL base do WAHA (padrão: http://localhost:3000)
            api_key: Chave API do WAHA (padrão: variável de ambiente WAHA_API_KEY)
        """
        self.waha_url = waha_url or "http://localhost:3000"
        self.api_key = api_key or os.getenv("WAHA_API_KEY", "")
        self.client = WAHAClient()
    
    async def configure_webhook_for_session(
        self,
        session_name: str,
        webhook_url: str,
        events: Optional[list] = None,
        retries: Optional[Dict[str, Any]] = None,
        hmac_key: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Configura webhook para uma sessão WAHA existente ou a cria com webhook.
        
        De acordo com a documentação WAHA, há duas formas:
        1. Criar uma nova sessão COM webhook configurado (recomendado)
        2. Atualizar uma sessão existente com webhook
        
        A forma mais confiável é recriar a sessão com webhook.
        
        Args:
            session_name: Nome da sessão (ex: "default")
            webhook_url: URL do webhook local (ex: "http://localhost:8000/webhook")
            events: Lista de eventos para subscrever (padrão: ["message"])
            retries: Configuração de retries para webhooks
            hmac_key: Chave HMAC opcional para autenticação
        
        Returns:
            Dicionário com resposta da API WAHA
        
        Documentação:
            https://waha.devlike.pro/docs/how-to/events/#session-webhooks
        """
        
        if events is None:
            events = ["message"]
        
        if retries is None:
            retries = {
                "policy": "exponential",
                "delaySeconds": 2,
                "attempts": 15
            }
        
        # Construir configuração de webhook
        webhook_config = {
            "url": webhook_url,
            "events": events
        }
        
        # Adicionar retries
        if retries:
            webhook_config["retries"] = retries
        
        # Adicionar HMAC se fornecido
        if hmac_key:
            webhook_config["hmac"] = {"key": hmac_key}
        
        # Payload para criar/atualizar a sessão
        payload = {
            "name": session_name,
            "config": {
                "webhooks": [webhook_config],
                "noweb": {
                    "store": {
                        "enabled": True,
                        "fullSync": False
                    }
                }
            }
        }
        
        try:
            logger.info(f"Configurando webhook para sessão '{session_name}' -> {webhook_url}")
            logger.debug(f"Payload: {payload}")
            
            # Tentar POST primeiro (criar nova sessão)
            try:
                response = await self.client.request(
                    method="POST",
                    endpoint=f"/api/sessions/",
                    data=payload
                )
                logger.info(f"✅ Nova sessão criada com webhook!")
            except Exception as e:
                # Se sessão já existe (422), usar PUT para atualizar
                if "422" in str(e) or "already exists" in str(e):
                    logger.info(f"Sessão já existe, atualizando com PUT...")
                    response = await self.client.request(
                        method="PUT",
                        endpoint=f"/api/sessions/{session_name}",
                        data=payload
                    )
                    logger.info(f"✅ Sessão atualizada com webhook!")
                else:
                    raise
            
            logger.info(f"✅ Webhook configurado com sucesso para sessão '{session_name}'")
            logger.info(f"   Eventos subscritos: {events}")
            logger.info(f"   Webhook URL: {webhook_url}")
            
            return {
                "status": "success",
                "message": f"Webhook configurado para sessão '{session_name}'",
                "session_response": response
            }
        
        except Exception as e:
            logger.error(f"❌ Erro ao configurar webhook: {str(e)}", exc_info=True)
            raise
    
    async def get_session_webhooks(self, session_name: str) -> Dict[str, Any]:
        """
        Obtém a configuração de webhooks de uma sessão.
        
        Args:
            session_name: Nome da sessão
        
        Returns:
            Dicionário com configuração de webhooks
        """
        try:
            response = await self.client.request(
                method="GET",
                endpoint=f"/api/sessions/",
                session=None
            )
            
            # Procurar a sessão no resultado
            for session in response.get("data", []):
                if session.get("name") == session_name:
                    config = session.get("config", {})
                    webhooks = config.get("webhooks", [])
                    return {
                        "session": session_name,
                        "webhooks": webhooks,
                        "full_config": config
                    }
            
            logger.warning(f"Sessão '{session_name}' não encontrada")
            return {"session": session_name, "webhooks": []}
        
        except Exception as e:
            logger.error(f"Erro ao obter webhooks da sessão: {str(e)}")
            raise
    
    @staticmethod
    def get_webhook_events() -> Dict[str, str]:
        """
        Retorna descrição dos eventos disponíveis no WAHA.
        
        Documentação:
            https://waha.devlike.pro/docs/how-to/events/#events
        """
        return {
            "message": "Mensagem recebida (texto, áudio, arquivos)",
            "message.any": "Qualquer criação de mensagem (incluindo suas próprias)",
            "message.reaction": "Reação em mensagem",
            "message.ack": "Status de entrega/leitura de mensagem",
            "message.waiting": "Aguardando mensagem",
            "message.edited": "Mensagem editada",
            "message.revoked": "Mensagem revogada",
            "session.status": "Mudança no status da sessão",
            "chat.archive": "Chat arquivado/desarquivado",
            "group.v2.join": "Entrou em um grupo",
            "group.v2.leave": "Saiu de um grupo",
            "group.v2.participants": "Mudança em participantes do grupo",
            "group.v2.update": "Grupo atualizado",
            "presence.update": "Atualização de presença",
            "poll.vote": "Voto em enquete",
            "call.received": "Chamada recebida",
            "call.accepted": "Chamada aceita",
            "call.rejected": "Chamada rejeitada",
        }
    
    @staticmethod
    def print_webhook_documentation():
        """Imprime documentação sobre webhooks no WAHA."""
        docs = """
        ═══════════════════════════════════════════════════════════════════════
        🔄 WAHA WEBHOOK CONFIGURATION - DOCUMENTAÇÃO
        ═══════════════════════════════════════════════════════════════════════
        
        📌 CONCEITO:
        Webhooks são URLs para as quais o WAHA envia eventos em tempo real.
        Quando algo acontece no WhatsApp (mensagem chega, status muda), o WAHA
        faz um POST HTTP para seu webhook com os dados do evento.
        
        📡 ESTRUTURA DO EVENTO WEBHOOK:
        {
            "id": "evt_1111111111111111111111111111",
            "timestamp": 1741249702485,
            "event": "message",           # Tipo de evento
            "session": "default",         # Nome da sessão
            "payload": {
                "id": "true_11111111111@c.us_AAAAA",
                "from": "11111111111@c.us",
                "body": "Oi!",
                "timestamp": 1667561485,
                "hasMedia": false
                ...
            },
            "engine": "WEBJS",
            "environment": {"version": "2025.10.4"}
        }
        
        ✅ EVENTOS PRINCIPAIS:
        - message: Nova mensagem recebida
        - message.any: Qualquer mensagem (incluindo as suas)
        - session.status: Mudança de status (WORKING, SCAN_QR_CODE, STOPPED, FAILED)
        - message.ack: Status de entrega (enviado, lido, etc)
        
        🛠️ CONFIGURAÇÃO RECOMENDADA:
        POST /api/sessions/
        {
            "name": "default",
            "config": {
                "webhooks": [
                    {
                        "url": "http://localhost:8000/webhook",
                        "events": ["message"],
                        "retries": {
                            "policy": "exponential",
                            "delaySeconds": 2,
                            "attempts": 15
                        }
                    }
                ]
            }
        }
        
        🔐 AUTENTICAÇÃO HMAC (OPCIONAL):
        Adicione ao webhook config:
        "hmac": {
            "key": "seu-secret-key"
        }
        
        Receberá headers:
        - X-Webhook-Hmac: assinatura HMAC-SHA512 do body
        - X-Webhook-Hmac-Algorithm: sha512
        
        Valide a assinatura no seu backend:
        import hmac
        import hashlib
        
        key = b"seu-secret-key"
        body = request.body  # raw bytes
        signature = hmac.new(key, body, hashlib.sha512).hexdigest()
        assert signature == request.headers["X-Webhook-Hmac"]
        
        📊 OBSERVANDO EVENTOS:
        1. Dashboard WAHA: http://localhost:3000 → Event Monitor
        2. webhook.site: Cole a URL de webhook.site como seu webhook para ver eventos
        3. Logs da aplicação: Logger imprime eventos recebidos
        
        ⚠️ TROUBLESHOOTING:
        
        Q: Não recebo eventos no webhook?
        A: - Verifique se a sessão está WORKING (não SCAN_QR_CODE ou STOPPED)
           - Verifique connectivity entre WAHA e sua aplicação
           - Monitore logs do WAHA: docker logs waha
           - Teste webhook.site para ver se há requests chegando
        
        Q: Webhook recebe mas evento está vazio?
        A: - Evento pode ser message.ack ou outro tipo, verifique "event" field
           - Filter pelo tipo de evento que interessa
        
        Q: Como faço retry manual se webhook falhar?
        A: WAHA faz retry automático com exponential backoff
           - Primeira tentativa: imediato
           - 2ª tentativa: 2 segundos depois
           - 3ª tentativa: ~4.1 segundos depois (com jitter)
           - Até 15 tentativas (configurável)
        
        📚 DOCUMENTAÇÃO OFICIAL:
        https://waha.devlike.pro/docs/how-to/events/
        https://waha.devlike.pro/docs/how-to/receive-messages/
        """
        print(docs)
