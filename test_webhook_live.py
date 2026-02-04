#!/usr/bin/env python3
"""
Script para testar webhook em tempo real
Monitora o endpoint /get-messages enquanto você envia mensagens via WhatsApp
"""
import requests
import time
import json
from datetime import datetime

API_URL = "https://wpp-api-dev-904720679240.us-central1.run.app"
WAHA_URL = "https://waha-dev-5rg74alv5a-uc.a.run.app"
WAHA_API_KEY = "fdeed84e8b604aaa844878abd9983878"

def get_session_status():
    try:
        resp = requests.get(
            f"{WAHA_URL}/api/sessions/default",
            headers={"X-Api-Key": WAHA_API_KEY}
        )
        return resp.json().get("status")
    except Exception as e:
        return f"Error: {e}"

def get_messages():
    try:
        resp = requests.get(f"{API_URL}/get-messages?limit=5")
        return resp.json()
    except Exception as e:
        return {"error": str(e)}

def main():
    print("\n" + "="*70)
    print("🔔 TESTE DE WEBHOOK EM TEMPO REAL")
    print("="*70)
    print(f"\n⏰ Iniciado em: {datetime.now().strftime('%H:%M:%S')}")
    
    # Verificar status
    status = get_session_status()
    print(f"\n📱 Status da sessão: {status}")
    
    if status != "WORKING":
        print(f"❌ Sessão não está WORKING! Status: {status}")
        return
    
    print("\n✅ Sessão ativa! Aguardando mensagens...")
    print("💬 Envie uma mensagem para a conta linkada via WhatsApp\n")
    
    last_count = 0
    check_interval = 2
    timeout = 120  # 2 minutos
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        try:
            result = get_messages()
            current_count = result.get("count", 0)
            
            if current_count > last_count:
                print(f"\n🎉 Novas mensagens recebidas! ({current_count} total)")
                messages = result.get("messages", [])
                for msg in messages[-1:]:  # Última mensagem
                    print(f"   📨 De: {msg.get('from')}")
                    print(f"   💬 Texto: {msg.get('body', msg.get('text', ''))}")
                    print(f"   🕐 Hora: {msg.get('timestamp', 'N/A')}")
                last_count = current_count
            
            # Status do cache
            cache_status = result.get("_debug", {})
            print(f"\r⏳ {datetime.now().strftime('%H:%M:%S')} | " +
                  f"Mensagens: {current_count} | " +
                  f"Cache webhook: {cache_status.get('webhook_cache_size', 0)}", end="", flush=True)
            
            time.sleep(check_interval)
            
        except Exception as e:
            print(f"❌ Erro: {e}")
            time.sleep(check_interval)
    
    print(f"\n\n⏱️  Timeout de {timeout}s atingido")
    print("\nResultado final:")
    print(json.dumps(get_messages(), indent=2))

if __name__ == "__main__":
    main()
