#!/usr/bin/env python3
import asyncio
import websockets
import json
from datetime import datetime

WS_URL = "wss://wpp-api-dev-904720679240.us-central1.run.app/ws"
CLIENT_ID = "test-" + datetime.now().strftime("%H%M%S")

async def main():
    print("\n" + "="*70)
    print("🔌 TESTE DE WEBSOCKET EM TEMPO REAL")
    print("="*70)
    print(f"⏰ Iniciado: {datetime.now().strftime('%H:%M:%S')}")
    print(f"🆔 Client ID: {CLIENT_ID}")
    print(f"🔗 URL: {WS_URL}\n")
    
    try:
        print("🔌 Conectando...")
        async with websockets.connect(f"{WS_URL}?client_id={CLIENT_ID}") as ws:
            print("✅ Conectado ao WebSocket!\n")
            print("💬 Aguardando mensagens (3 minutos)...\n")
            
            count = 0
            start = datetime.now()
            
            while True:
                try:
                    msg = await asyncio.wait_for(ws.recv(), timeout=1)
                    count += 1
                    
                    print(f"\n{'='*70}")
                    print(f"📨 Mensagem #{count} recebida!")
                    print(f"{'='*70}")
                    
                    try:
                        data = json.loads(msg)
                        
                        if "event" in data:
                            print(f"📌 Evento: {data.get('event')}")
                            payload = data.get("payload", {})
                            print(f"👤 De: {payload.get('from', 'N/A')}")
                            text = payload.get('body', payload.get('text', 'N/A'))
                            print(f"💬 Texto: {str(text)[:150]}")
                            print(f"🕐 Hora: {payload.get('timestamp', 'N/A')}")
                            
                        print(f"\n📦 JSON completo:")
                        print(json.dumps(data, indent=2, ensure_ascii=False)[:300])
                        
                    except json.JSONDecodeError:
                        print(f"📄 Mensagem: {msg[:100]}")
                        
                except asyncio.TimeoutError:
                    elapsed = (datetime.now() - start).total_seconds()
                    if elapsed > 180:
                        print(f"\n⏱️  Timeout de 180s atingido")
                        print(f"📊 Total: {count} mensagens")
                        break
                    continue
                        
    except Exception as e:
        print(f"❌ Erro: {e}")

if __name__ == "__main__":
    asyncio.run(main())
