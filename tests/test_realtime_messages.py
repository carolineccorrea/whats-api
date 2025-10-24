#!/usr/bin/env python3
"""
Script para testar envio e recebimento de mensagens em tempo real via WebSocket
"""

import asyncio
import json
import websockets
from datetime import datetime

async def test_websocket_messages():
    """Testa conexão WebSocket e recebimento de eventos em tempo real"""
    
    print("="*60)
    print("🧪 TESTE DE MENSAGENS EM TEMPO REAL VIA WEBSOCKET")
    print("="*60)
    
    uri = "ws://localhost:8000/ws"
    
    try:
        print(f"\n📡 Conectando ao WebSocket: {uri}")
        async with websockets.connect(uri) as websocket:
            print("✅ Conectado com sucesso!")
            print("\n👂 Aguardando eventos do WAHA...")
            print("   (Envie uma mensagem pelo WhatsApp para testar)")
            print("\nPressione Ctrl+C para sair\n")
            
            message_count = 0
            
            # Aguarda mensagens do servidor
            async for message in websocket:
                message_count += 1
                data = json.loads(message)
                
                timestamp = datetime.now().strftime("%H:%M:%S")
                print(f"\n[{timestamp}] 📩 Evento #{message_count} recebido:")
                print(f"   Tipo: {data.get('event', 'unknown')}")
                
                if data.get('event') == 'message':
                    print(f"   De: {data.get('from', 'N/A')}")
                    print(f"   Chat: {data.get('chatId', 'N/A')}")
                    print(f"   Mensagem: {data.get('body', 'N/A')}")
                elif data.get('event') == 'session.status':
                    print(f"   Sessão: {data.get('session', 'N/A')}")
                    print(f"   Status: {data.get('status', 'N/A')}")
                
                print(f"   Payload completo: {json.dumps(data, indent=2)}")
                
    except websockets.exceptions.ConnectionClosed:
        print("\n⚠️ Conexão WebSocket fechada")
    except KeyboardInterrupt:
        print("\n\n👋 Teste finalizado pelo usuário")
    except Exception as e:
        print(f"\n❌ Erro: {e}")

if __name__ == "__main__":
    print("\n🚀 Iniciando teste de WebSocket...")
    print("   Certifique-se de que:")
    print("   1. A API está rodando (http://localhost:8000)")
    print("   2. WAHA está configurado e conectado")
    print("   3. Webhook está registrado no WAHA\n")
    
    try:
        asyncio.run(test_websocket_messages())
    except KeyboardInterrupt:
        print("\n\n✅ Teste encerrado")
