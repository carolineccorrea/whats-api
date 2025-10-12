#!/usr/bin/env python3

import asyncio
import websockets
import json
from datetime import datetime

async def test_websocket_connection():
    """Testa a conexão WebSocket e recebe mensagens em tempo real"""
    uri = "ws://localhost:8000/ws"
    
    try:
        print(f"🔌 Tentando conectar ao WebSocket: {uri}")
        async with websockets.connect(uri) as websocket:
            print("✅ Conectado ao WebSocket com sucesso!")
            print("🎧 Aguardando mensagens... (Pressione Ctrl+C para sair)")
            
            # Enviar uma mensagem de teste para confirmar a conexão
            test_message = {
                "type": "test",
                "message": "Cliente conectado",
                "timestamp": datetime.now().isoformat()
            }
            
            await websocket.send(json.dumps(test_message))
            print(f"📤 Mensagem de teste enviada: {test_message}")
            
            # Aguardar mensagens
            async for message in websocket:
                try:
                    data = json.loads(message)
                    print(f"📨 Mensagem recebida: {json.dumps(data, indent=2)}")
                except json.JSONDecodeError:
                    print(f"📨 Mensagem de texto recebida: {message}")
                    
    except ConnectionRefusedError:
        print("❌ Erro: Não foi possível conectar ao WebSocket")
        print("   Verifique se o servidor está rodando em http://localhost:8000")
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(test_websocket_connection())
    except KeyboardInterrupt:
        print("\n👋 Desconectado pelo usuário")
    except Exception as e:
        print(f"❌ Erro: {e}")