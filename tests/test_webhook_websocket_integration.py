"""
Teste de integração completa: Webhook -> WebSocket
"""
import asyncio
import websockets
import json
import httpx


async def test_webhook_broadcast():
    """Testa se eventos do webhook são transmitidos via WebSocket"""
    ws_uri = "ws://localhost:8000/ws"
    webhook_url = "http://localhost:8000/webhook"
    
    print("=" * 70)
    print("🧪 TESTE DE INTEGRAÇÃO: WEBHOOK -> WEBSOCKET")
    print("=" * 70)
    
    # Conecta ao WebSocket
    print(f"\n1️⃣  Conectando ao WebSocket: {ws_uri}")
    
    try:
        async with websockets.connect(ws_uri) as websocket:
            print("✅ WebSocket conectado com sucesso!")
            
            # Envia evento para o webhook
            print(f"\n2️⃣  Enviando evento para o webhook: {webhook_url}")
            
            test_event = {
                "event": "message",
                "session": "default",
                "payload": {
                    "id": "test_message_123",
                    "from": "5511999999999@c.us",
                    "body": "Mensagem de teste do webhook",
                    "timestamp": 1697500000
                }
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(webhook_url, json=test_event)
                print(f"✅ Webhook respondeu: {response.status_code}")
                
            # Aguarda receber o evento via WebSocket
            print(f"\n3️⃣  Aguardando evento via WebSocket...")
            
            try:
                message = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                print(f"✅ Evento recebido via WebSocket!")
                print(f"\n📦 Dados recebidos:")
                data = json.loads(message)
                print(json.dumps(data, indent=2, ensure_ascii=False))
                
                # Verifica se é o evento enviado
                if data.get("event") == "message":
                    print("\n✅ SUCESSO! Evento foi transmitido corretamente via WebSocket!")
                    return True
                else:
                    print(f"\n⚠️  Evento recebido não corresponde ao enviado")
                    return False
                    
            except asyncio.TimeoutError:
                print("❌ Timeout: Nenhum evento recebido via WebSocket")
                print("\n💡 Possíveis causas:")
                print("   - O webhook não está configurado para transmitir via WebSocket")
                print("   - Há um erro no WebhookEventHandler")
                return False
                
    except Exception as e:
        print(f"❌ Erro: {type(e).__name__}: {e}")
        return False


if __name__ == "__main__":
    result = asyncio.run(test_webhook_broadcast())
    
    if result:
        print("\n" + "=" * 70)
        print("✅ TESTE CONCLUÍDO COM SUCESSO!")
        print("=" * 70)
    else:
        print("\n" + "=" * 70)
        print("❌ TESTE FALHOU - Verifique a configuração")
        print("=" * 70)
