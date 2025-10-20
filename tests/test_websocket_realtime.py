"""
Script de teste para verificar conexão WebSocket em tempo real
"""
import asyncio
import websockets
import json
import sys


async def test_websocket_connection():
    """Testa conexão WebSocket com o servidor"""
    uri = "ws://localhost:8000/ws"
    
    print(f"🔌 Tentando conectar ao WebSocket: {uri}")
    
    try:
        async with websockets.connect(uri) as websocket:
            print("✅ Conexão WebSocket estabelecida com sucesso!")
            
            # Envia mensagem de teste
            test_message = {
                "type": "ping",
                "message": "Testing WebSocket connection",
                "timestamp": asyncio.get_event_loop().time()
            }
            
            await websocket.send(json.dumps(test_message))
            print(f"📤 Mensagem enviada: {test_message}")
            
            # Aguarda por 3 segundos para receber possíveis mensagens
            print("⏳ Aguardando mensagens do servidor (3 segundos)...")
            
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=3.0)
                print(f"📥 Resposta recebida: {response}")
            except asyncio.TimeoutError:
                print("ℹ️  Nenhuma resposta do servidor (esperado para este tipo de WebSocket)")
            
            print("✅ Teste de WebSocket concluído com sucesso!")
            return True
            
    except websockets.exceptions.InvalidURI:
        print(f"❌ URI inválida: {uri}")
        return False
    except websockets.exceptions.WebSocketException as e:
        print(f"❌ Erro de WebSocket: {e}")
        return False
    except ConnectionRefusedError:
        print(f"❌ Conexão recusada. Verifique se o servidor está rodando em {uri}")
        return False
    except Exception as e:
        print(f"❌ Erro inesperado: {type(e).__name__}: {e}")
        return False


async def test_webhook_to_websocket():
    """Testa se eventos de webhook são transmitidos via WebSocket"""
    uri = "ws://localhost:8000/ws"
    
    print("\n🔌 Testando integração Webhook -> WebSocket")
    print(f"Conectando ao WebSocket: {uri}")
    
    try:
        async with websockets.connect(uri) as websocket:
            print("✅ WebSocket conectado. Aguardando eventos...")
            print("💡 Dica: Envie um evento POST para http://localhost:8000/webhook")
            print("   para ver a transmissão em tempo real\n")
            
            # Aguarda por 10 segundos para receber eventos
            try:
                while True:
                    message = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                    print(f"📥 Evento recebido via WebSocket:")
                    print(f"   {message}\n")
            except asyncio.TimeoutError:
                print("⏱️  Tempo limite atingido. Nenhum evento recebido.")
                
    except Exception as e:
        print(f"❌ Erro: {type(e).__name__}: {e}")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("🧪 TESTE DE WEBSOCKET - WPP API")
    print("=" * 60)
    
    # Teste 1: Conexão básica
    result = asyncio.run(test_websocket_connection())
    
    if not result:
        print("\n⚠️  Conexão WebSocket falhou!")
        print("Verifique se o servidor está rodando:")
        print("  - Local: uvicorn src.main:app --reload")
        print("  - Docker: docker compose up -d")
        sys.exit(1)
    
    # Pergunta se quer testar webhook
    print("\n" + "=" * 60)
    response = input("Deseja testar integração Webhook->WebSocket? (s/n): ")
    
    if response.lower() in ['s', 'sim', 'y', 'yes']:
        asyncio.run(test_webhook_to_websocket())
    else:
        print("\n✅ Testes concluídos!")
