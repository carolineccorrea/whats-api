"""
Script para testar a resposta de erro da API
"""
import requests
import json

BASE_URL = "http://localhost:8000"

# Tentar registrar um usuário de teste
print("📝 Registrando usuário de teste...")
register_data = {
    "name": "Test User",
    "email": "test@example.com",
    "password": "test123456"
}
register_response = requests.post(f"{BASE_URL}/api/auth/register", json=register_data)
if register_response.status_code == 201:
    print("✅ Usuário criado com sucesso!")
else:
    print(f"ℹ️ Usuário já existe ou erro: {register_response.status_code}")

# Fazer login para obter o token
print("\n🔐 Fazendo login...")
login_data = {
    "email": "test@example.com",
    "password": "test123456"
}
login_response = requests.post(f"{BASE_URL}/api/auth/login", json=login_data)

if login_response.status_code == 200:
    token = login_response.json()["access_token"]
    print(f"✅ Login bem-sucedido! Token obtido.\n")
    
    # Testar endpoint que gera erro (usando número do grupo que não existe)
    print("🔍 Testando resposta de erro no endpoint de mensagens:")
    print("URL:", f"{BASE_URL}/api/default/messages/551196497494461618156637?limit=1")
    
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(
        f"{BASE_URL}/api/default/messages/551196497494461618156637?limit=1",
        headers=headers
    )
    
    print(f"\n📊 Status Code: {response.status_code}")
    print(f"\n📄 Response Body (O QUE O CLIENTE VÊ):")
    print("=" * 60)
    print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    print("=" * 60)
    
    # Verificar se tem detalhes internos expostos
    response_text = response.text.lower()
    if "puppeteer" in response_text or "executioncontext" in response_text or "stack" in response_text:
        print("\n❌ PROBLEMA: Detalhes internos estão expostos!")
    else:
        print("\n✅ SUCESSO: Resposta limpa, sem detalhes internos!")
        
else:
    print(f"❌ Erro no login: {login_response.status_code}")
    print(login_response.text)
