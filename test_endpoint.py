#!/usr/bin/env python3
"""
Teste simples do endpoint GET /api/chats/with-messages
"""
import requests
import time

API = "https://wpp-api-dev-904720679240.us-central1.run.app"
TIMEOUT = 20  # Aumentado para 20 segundos

print("🧪 TESTE: GET /api/chats/with-messages\n")
print("="*70)

tests = [
    ("Default", "/api/chats/with-messages"),
    ("Com message_count=7", "/api/chats/with-messages?message_count=7"),
    ("Sort by unread", "/api/chats/with-messages?sort_by=unread&message_count=3"),
    ("Sort by timestamp", "/api/chats/with-messages?sort_by=timestamp"),
    ("Page 0, size 5", "/api/chats/with-messages?page=0&page_size=5"),
]

for name, endpoint in tests:
    print(f"\n[TEST] {name}")
    print(f"URL: {API}{endpoint}")
    
    start = time.time()
    try:
        resp = requests.get(f"{API}{endpoint}", timeout=TIMEOUT)
        duration = time.time() - start
        
        data = resp.json()
        
        print(f"✅ Status: {resp.status_code} | Tempo: {duration:.2f}s")
        print(f"   Response keys: {list(data.keys())}")
        
        if "pagination" in data:
            p = data["pagination"]
            print(f"   Paginação: page={p.get('page')}, total={p.get('total_chats')}, next={p.get('has_next')}")
        
        if "sort_by" in data:
            print(f"   Sort by: {data['sort_by']}")
        
        if "data" in data:
            print(f"   Chats retornados: {len(data['data'])}")
            
        if data.get("error"):
            print(f"   ⚠️  Error: {data['error']}")
            
    except requests.Timeout:
        duration = time.time() - start
        print(f"⏱️  TIMEOUT ({duration:.2f}s)")
    except Exception as e:
        duration = time.time() - start
        print(f"❌ Erro ({duration:.2f}s): {str(e)[:80]}")

print("\n" + "="*70)
print("✅ TESTES CONCLUÍDOS")

