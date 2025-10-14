#!/usr/bin/env python3

import asyncio
import websockets
import json
from datetime import datetime

async def websocket_listener():
    """Cliente WebSocket que fica escutando mensagens em tempo real"""
    uri = "ws://localhost:8000/ws"
    
    try:
        print(f"🔌 Conectando ao WebSocket: {uri}")
        async with websockets.connect(uri) as websocket:
            print("✅ Conectado ao WebSocket!")
            print("🎧 Aguardando mensagens em tempo real...")
            print("=" * 50)
            
            async for message in websocket:
                try:
                    data = json.loads(message)
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    
                    print(f"[{timestamp}] 📨 Nova mensagem:")
                    
                    if data.get("event") == "message":
                        chat_id = data.get("chatId", "Desconhecido")
                        sender = data.get("from", "Desconhecido")
                        body = data.get("body", "")
                        
                        print(f"   💬 Chat: {chat_id}")
                        print(f"   👤 De: {sender}")
                        print(f"   📝 Mensagem: {body}")
                    else:
                        print(f"   🔔 Evento: {data.get('event', 'Desconhecido')}")
                        print(f"   📋 Dados: {json.dumps(data, indent=6)}")
                    
                    print("=" * 50)
                    
                except json.JSONDecodeError:
                    print(f"📨 Mensagem de texto: {message}")
                    
    except ConnectionRefusedError:
        print("❌ Erro: Não foi possível conectar ao WebSocket")
        print("   Verifique se o servidor está rodando em http://localhost:8000")
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(websocket_listener())
    except KeyboardInterrupt:
        print("\n👋 Desconectado pelo usuário")