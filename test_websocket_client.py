#!/usr/bin/env python3
"""
Cliente WebSocket para testar conexão em tempo real com a API
"""
import asyncio
import websockets
import json
import sys

async def test_websocket():
    # URL do WebSocket
    ws_url = "wss://wpp-api-dev-904720679240.us-central1.run.app/ws?client_id=test-client"
    
    print(f"🔌 Conectando ao WebSocket: {ws_url}")
    
    try:
        async with websockets.connect(ws_url) as websocket:
            print("✅ Conectado ao WebSocket!")
            print("📨 Aguardando mensagens em tempo real...")
            print("💡 Envie mensagens pelo WhatsApp para recebê-las aqui\n")
            
            # Mantém conexão aberta
            while True:
                try:
                    message = await websocket.recv()
                    print(f"📩 Mensagem recebida: {message}\n")
                except asyncio.TimeoutError:
                    # Keep-alive ping
                    await websocket.send("ping")
                    
    except ConnectionRefusedError:
        print("❌ Erro: Não conseguiu conectar ao servidor WebSocket")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Erro: {e}")
        sys.exit(1)

if __name__ == "__main__":
    print("=== Teste WebSocket da WPP API ===\n")
    asyncio.run(test_websocket())
