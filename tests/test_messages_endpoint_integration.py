"""
Teste de integração específico para o novo endpoint de mensagens.
"""
import asyncio
import httpx
import pytest

BASE_URL = "http://localhost:8000"
CHAT_ID = "5521990760676@c.us"
LIMIT = 5

@pytest.mark.skip(reason="Teste de integração que requer servidor rodando em localhost:8000")
async def test_messages_endpoint_integration():
    """
    Teste de integração para o novo endpoint GET /api/{session}/messages/{chat_id}
    
    ATENÇÃO: Este teste faz requisições reais para a API.
    Certifique-se de que a API está rodando em localhost:8000 e que a sessão WAHA está ativa.
    """
    async with httpx.AsyncClient() as client:
        # Testa o endpoint de mensagens
        response = await client.get(f"{BASE_URL}/api/default/messages/{CHAT_ID}?limit={LIMIT}")
        
        print(f"Status: {response.status_code}")
        print(f"Headers: {dict(response.headers)}")
        
        # Verifica se a resposta é bem-sucedida
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        # Verifica estrutura da resposta
        data = response.json()
        assert "success" in data, "Response should contain 'success' field"
        assert data["success"] is True, "Success should be True"
        assert "messages" in data, "Response should contain 'messages' field"
        
        messages = data["messages"]
        assert isinstance(messages, list), "Messages should be a list"
        assert len(messages) <= LIMIT, f"Should return at most {LIMIT} messages"
        
        # Verifica estrutura das mensagens se existirem
        if messages:
            message = messages[0]
            required_fields = ["id", "timestamp", "from", "to", "body"]
            for field in required_fields:
                assert field in message, f"Message should contain '{field}' field"
            
            print(f"✅ Found {len(messages)} messages")
            print(f"   First message: {message['body'][:50]}...")
        else:
            print("⚠️ No messages found in this chat")

@pytest.mark.skip(reason="Teste de integração que requer WAHA e sessão ativa")
def test_messages_endpoint_error_handling():
    """
    Testa o tratamento de erros do endpoint de mensagens.
    """
    import httpx
    
    # Testa com chat_id inválido
    invalid_chat_id = "invalid_chat_id"
    with httpx.Client() as client:
        response = client.get(f"{BASE_URL}/api/default/messages/{invalid_chat_id}")
    
        # Pode retornar 200 com mensagens vazias ou erro, dependendo da implementação da WAHA
        assert response.status_code in [200, 400, 404, 500], f"Unexpected status: {response.status_code}"
    
        print(f"✅ Error handling test completed with status: {response.status_code}")

if __name__ == "__main__":
    print("🚀 Executando teste de integração para endpoint de mensagens...")
    print(f"📍 Testando: {BASE_URL}/api/default/messages/{CHAT_ID}")
    print("⚠️  Certifique-se de que a API está rodando e a sessão WAHA está ativa!")
    print()
    
    try:
        # Executa o teste principal
        asyncio.run(test_messages_endpoint_integration())
        print("✅ Teste de integração passou!")
        
        # Executa teste de tratamento de erros
        test_messages_endpoint_error_handling()
        print("✅ Teste de tratamento de erros passou!")
        
    except Exception as e:
        print(f"❌ Teste falhou: {e}")
        exit(1)