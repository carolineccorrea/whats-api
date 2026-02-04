#!/usr/bin/env python3
"""
Script para forçar a reconfiguração do webhook e habilitar o store NOWEB
"""
import asyncio
import os
from src.services.waha_webhook_config import WAHAWebhookConfig
from src.config import settings
from src.logger import get_logger

logger = get_logger("force_webhook_config")

async def main():
    """Força a reconfiguração do webhook com store habilitado"""
    config = WAHAWebhookConfig()
    
    webhook_url = settings.WEBHOOK_URL or "https://wpp-api-dev-904720679240.us-central1.run.app/webhook"
    session_name = "default"
    
    logger.info(f"🔧 Forçando reconfiguration de webhook para sessão '{session_name}'")
    logger.info(f"   Webhook URL: {webhook_url}")
    logger.info(f"   NOWEB Store será habilitado")
    
    try:
        result = await config.configure_webhook_for_session(
            session_name=session_name,
            webhook_url=webhook_url,
            events=["message"],
            hmac_key=None
        )
        
        logger.info(f"✅ Sucesso! Resposta: {result}")
        print(f"\n✅ Webhook reconfigurado com sucesso!")
        print(f"   Sessão: {session_name}")
        print(f"   Webhook URL: {webhook_url}")
        print(f"   NOWEB Store: habilitado")
        
    except Exception as e:
        logger.error(f"❌ Erro ao reconfigurar: {e}", exc_info=True)
        print(f"\n❌ Erro: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())
