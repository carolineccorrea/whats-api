#!/usr/bin/env python3
"""
Cliente WebSocket para receber mensagens em tempo real do WhatsApp.
Execute este script para monitorar mensagens conforme chegam.
"""

import asyncio
import websockets
import json
from datetime import datetime
from typing import Optional
import sys

class WhatsAppRealtimeClient:
    """Cliente para receber mensagens em tempo real via WebSocket"""
    
    def __init__(self, ws_url: str = "ws://localhost:8000/ws"):
        self.ws_url = ws_url
        self.connected = False
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = 10
        
    async def connect_and_listen(self):
        """Conecta ao WebSocket e escuta mensagens"""
        try:
            print(f"🔌 Conectando a {self.ws_url}...")
            
            async with websockets.connect(self.ws_url) as websocket:
                self.connected = True
                self.reconnect_attempts = 0
                
                print(f"✅ Conectado com sucesso!")
                print(f"⏰ Hora: {datetime.now().strftime('%H:%M:%S')}")
                print("\n" + "="*60)
                print("📡 Aguardando mensagens em tempo real...")
                print("="*60 + "\n")
                
                try:
                    async for message in websocket:
                        await self._process_message(message)
                        
                except websockets.exceptions.ConnectionClosed:
                    print("\n❌ Conexão fechada pelo servidor")
                    self.connected = False
                    
        except ConnectionRefusedError:
            print(f"❌ Erro: Não conseguiu conectar a {self.ws_url}")
            print("   Verifique se o servidor está rodando.")
            await self._attempt_reconnect()
            
        except Exception as e:
            print(f"❌ Erro de conexão: {str(e)}")
            await self._attempt_reconnect()
    
    async def _process_message(self, raw_message: str):
        """Processa mensagem recebida"""
        try:
            data = json.loads(raw_message)
            event_type = data.get("event", "unknown")
            
            # Processar por tipo de evento
            if event_type == "message":
                await self._handle_message(data)
            elif event_type == "message.status":
                await self._handle_status(data)
            elif event_type == "session.status":
                await self._handle_session_status(data)
            else:
                self._print_event(event_type, data)
                
        except json.JSONDecodeError:
            print(f"⚠️  Mensagem inválida: {raw_message[:100]}")
    
    async def _handle_message(self, data: dict):
        """Processa evento de nova mensagem"""
        event_data = data.get("data", {})
        
        message_id = event_data.get("messageId", "unknown")
        chat_id = event_data.get("chatId", "unknown")
        from_user = event_data.get("from", "unknown")
        body = event_data.get("body", "")
        timestamp = event_data.get("timestamp", 0)
        from_me = event_data.get("fromMe", False)
        
        # Formatar timestamp
        time_str = datetime.fromtimestamp(timestamp).strftime("%H:%M:%S") if timestamp else "unknown"
        
        # Escolher emoji e cor
        if from_me:
            prefix = "📤"
            direction = "ENVIADA"
        else:
            prefix = "📨"
            direction = "RECEBIDA"
        
        # Limpar números de telefone para exibição
        user_display = from_user.replace("@c.us", "").replace("@g.us", "")[:15]
        
        print(f"\n{prefix} {direction}")
        print(f"   ├─ De: {user_display}")
        print(f"   ├─ Hora: {time_str}")
        print(f"   ├─ ID: {message_id[:20]}...")
        print(f"   └─ Mensagem: {body[:100]}{'...' if len(body) > 100 else ''}")
        print("-" * 60)
    
    async def _handle_status(self, data: dict):
        """Processa mudança de status de mensagem"""
        event_data = data.get("data", {})
        
        message_id = event_data.get("messageId", "unknown")
        status = event_data.get("status", "unknown")
        
        status_symbols = {
            "pending": "⏳",
            "sent": "📤",
            "received": "✓",
            "read": "✓✓",
            "play": "▶️",
            "error": "❌"
        }
        
        symbol = status_symbols.get(status, "❓")
        
        print(f"\n{symbol} STATUS")
        print(f"   ├─ Mensagem: {message_id[:20]}...")
        print(f"   └─ Status: {status}")
        print("-" * 60)
    
    async def _handle_session_status(self, data: dict):
        """Processa mudança de status da sessão"""
        event_data = data.get("data", {})
        
        session = event_data.get("session", "default")
        status = event_data.get("status", "unknown")
        
        status_symbols = {
            "STARTING": "🚀",
            "WORKING": "✅",
            "READY": "🟢",
            "FAILED": "❌",
            "STOPPED": "🛑"
        }
        
        symbol = status_symbols.get(status, "❓")
        
        print(f"\n{symbol} SESSÃO")
        print(f"   ├─ Nome: {session}")
        print(f"   └─ Status: {status}")
        print("-" * 60)
    
    def _print_event(self, event_type: str, data: dict):
        """Exibe evento genérico"""
        print(f"\n❓ EVENTO: {event_type}")
        print(f"   Dados: {json.dumps(data, indent=6)[:200]}...")
        print("-" * 60)
    
    async def _attempt_reconnect(self):
        """Tenta reconectar"""
        if self.reconnect_attempts < self.max_reconnect_attempts:
            self.reconnect_attempts += 1
            wait_time = min(2 ** self.reconnect_attempts, 60)  # Exponential backoff
            
            print(f"\n⏳ Reconectando em {wait_time}s (tentativa {self.reconnect_attempts}/{self.max_reconnect_attempts})...")
            await asyncio.sleep(wait_time)
            
            await self.connect_and_listen()
        else:
            print(f"\n❌ Limite de tentativas de reconexão atingido.")
            sys.exit(1)

async def main():
    """Função principal"""
    print("\n" + "="*60)
    print("🟢 WhatsApp Real-time Client")
    print("="*60)
    
    # Permitir customização da URL
    ws_url = "ws://localhost:8000/ws"
    if len(sys.argv) > 1:
        ws_url = sys.argv[1]
    
    print(f"WebSocket URL: {ws_url}\n")
    
    client = WhatsAppRealtimeClient(ws_url)
    
    try:
        await client.connect_and_listen()
    except KeyboardInterrupt:
        print("\n\n👋 Cliente desconectado.")
        sys.exit(0)

if __name__ == "__main__":
    print("\n💡 Dica: Você pode testar enviando mensagens via WhatsApp")
    print("   ou via API com o script test_send_message.py\n")
    
    asyncio.run(main())
