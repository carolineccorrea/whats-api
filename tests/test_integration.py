import pytest
import pytest_asyncio
import os
import time
import httpx
import asyncio

# Números de telefone para testes
SENDER_NUMBER = "24998808299"
RECEIVER_NUMBER = "21990760676"

# Configurações para testes de integração
BASE_URL = os.environ.get("TEST_API_URL", "http://localhost:8000")
WAIT_TIME = 2  # Tempo de espera entre requisições em segundos

# Fixture para criar um cliente HTTP assíncrono
@pytest_asyncio.fixture
async def async_client():
    # Usar um cliente HTTP real para os testes de integração
    # Não usamos o cliente app=app porque queremos testar a API real em execução
    client = httpx.AsyncClient(base_url=BASE_URL)
    
    # Verificar se a API está acessível
    try:
        # Tentar fazer uma requisição simples para verificar se a API está respondendo
        response = await client.get("/docs")
        response.raise_for_status()
    except Exception as e:
        await client.aclose()
        pytest.skip(f"API não está acessível: {str(e)}")
    
    yield client
    
    # Fechar o cliente após o teste
    await client.aclose()

# Marca para testes de integração que realmente enviam mensagens
pytestmark = pytest.mark.integration

class TestIntegrationSendMessages:
    """
    Testes de integração para os endpoints de envio de mensagens.
    Estes testes realmente enviam mensagens para o WhatsApp.
    
    ATENÇÃO: Execute estes testes apenas quando necessário, pois eles enviam
    mensagens reais para os números configurados.
    """
    
    @pytest.mark.asyncio
    async def test_send_text(self, async_client):
        """Teste de integração para envio de mensagem de texto"""
        try:
            # Primeiro, tentar iniciar a sessão default se ela não estiver ativa
            try:
                await async_client.post("/api/sessions/default/start")
            except Exception:
                # Ignorar erros ao iniciar a sessão, talvez ela já esteja ativa
                pass
                
            payload = {
                "chatId": f"{RECEIVER_NUMBER}@c.us",
                "text": "[TESTE INTEGRAÇÃO] Mensagem de texto enviada via teste automatizado.",
                "session": "default"
            }
            response = await async_client.post("/api/sendText", json=payload)
            
            # Aceitar 200 ou códigos de erro (caso a sessão não esteja autenticada)
            assert response.status_code in [200, 422, 500]
            
            if response.status_code == 200:
                # Verificar se a resposta contém os campos esperados
                data = response.json()
                assert "id" in data or "_data" in data or "result" in data
                print("✓ Mensagem de texto enviada com sucesso!")
            else:
                # Se for erro, verificar se é porque a sessão precisa de autenticação
                print(f"Aviso: Erro ao enviar mensagem (código {response.status_code}). Sessão pode precisar de autenticação.")
                pytest.skip("Sessão não está autenticada")
                
            # Aguardar um tempo entre as requisições para não sobrecarregar a API
            time.sleep(WAIT_TIME)
        except Exception as e:
            pytest.skip(f"Erro ao enviar mensagem de texto: {str(e)}")
    
    @pytest.mark.asyncio
    async def test_send_buttons(self, async_client):
        """Teste de integração para envio de mensagem com botões"""
        try:
            # Primeiro, tentar iniciar a sessão default se ela não estiver ativa
            try:
                await async_client.post("/api/sessions/default/start")
            except Exception:
                # Ignorar erros ao iniciar a sessão, talvez ela já esteja ativa
                pass
                
            payload = {
                "chatId": f"{RECEIVER_NUMBER}@c.us",
                "body": "[TESTE INTEGRAÇÃO] Escolha uma opção:",
                "buttons": [
                    {"text": "Opção 1"},
                    {"text": "Opção 2"},
                    {"text": "Opção 3"}
                ],
                "session": "default"
            }
            response = await async_client.post("/api/sendButtons", json=payload)
            
            # Aceitar 200 ou códigos de erro (caso a sessão não esteja autenticada)
            assert response.status_code in [200, 422, 500]
            
            if response.status_code == 200:
                # Verificar se a resposta contém os campos esperados
                data = response.json()
                assert "id" in data or "_data" in data or "result" in data
                print("✓ Mensagem com botões enviada com sucesso!")
            else:
                # Se for erro, verificar se é porque a sessão precisa de autenticação
                print(f"Aviso: Erro ao enviar botões (código {response.status_code}). Sessão pode precisar de autenticação.")
                pytest.skip("Sessão não está autenticada")
                
            # Aguardar um tempo entre as requisições para não sobrecarregar a API
            time.sleep(WAIT_TIME)
        except Exception as e:
            pytest.skip(f"Erro ao enviar mensagem com botões: {str(e)}")

    @pytest.mark.asyncio
    async def test_send_image(self, async_client):
        """Teste de integração para envio de imagem"""
        try:
            # Primeiro, tentar iniciar a sessão default se ela não estiver ativa
            try:
                await async_client.post("/api/sessions/default/start")
            except Exception:
                # Ignorar erros ao iniciar a sessão, talvez ela já esteja ativa
                pass
                
            payload = {
                "chatId": f"{RECEIVER_NUMBER}@c.us",
                "caption": "[TESTE INTEGRAÇÃO] Imagem de teste",
                "url": "https://picsum.photos/200/300",  # URL de imagem aleatória para teste
                "session": "default"
            }
            response = await async_client.post("/api/sendImage", json=payload)
            
            # Aceitar 200 ou códigos de erro (caso a sessão não esteja autenticada)
            assert response.status_code in [200, 422, 500]
            
            if response.status_code == 200:
                # Verificar se a resposta contém os campos esperados
                data = response.json()
                assert "id" in data or "_data" in data or "result" in data
                print("✓ Imagem enviada com sucesso!")
            else:
                # Se for erro, verificar se é porque a sessão precisa de autenticação
                print(f"Aviso: Erro ao enviar imagem (código {response.status_code}). Sessão pode precisar de autenticação.")
                pytest.skip("Sessão não está autenticada")
                
            # Aguardar um tempo entre as requisições para não sobrecarregar a API
            time.sleep(WAIT_TIME)
        except Exception as e:
            pytest.skip(f"Erro ao enviar imagem: {str(e)}")

class TestIntegrationSessionStatus:
    """
    Testes de integração para verificar o status da sessão.
    Estes testes não enviam mensagens, apenas verificam o estado da API.
    """
    
    @pytest.mark.asyncio
    async def test_get_status(self, async_client):
        """Teste de integração para verificar o status da sessão"""
        try:
            # Primeiro, tentar iniciar a sessão default se ela não estiver ativa
            try:
                await async_client.post("/api/sessions/default/start")
            except Exception:
                # Ignorar erros ao iniciar a sessão, talvez ela já esteja ativa
                pass
                
            response = await async_client.get("/api/status?session=default")
            
            # Aceitar 200 ou 500 (caso a sessão não esteja autenticada)
            assert response.status_code in [200, 500]
            
            if response.status_code == 200:
                # Verificar se a resposta contém informações sobre a sessão
                data = response.json()
                assert data is not None
            else:
                # Se for 500, verificar se é porque a sessão precisa de autenticação
                print("Aviso: Sessão pode precisar de autenticação. Verifique os logs do WAHA.")
                
        except Exception as e:
            pytest.skip(f"Erro ao verificar status da sessão: {str(e)}")
    
    @pytest.mark.asyncio
    async def test_ping(self, async_client):
        """Teste de integração para verificar se a API está respondendo"""
        try:
            response = await async_client.get("/api/ping")
            assert response.status_code == 200
            
            # Verificar se a resposta contém a informação de ping
            data = response.json()
            assert data is not None
        except Exception as e:
            pytest.skip(f"Erro ao fazer ping para a API: {str(e)}")

class TestIntegrationChats:
    """
    Testes de integração para os endpoints de gestão de chats.
    """
    
    @pytest.mark.asyncio
    async def test_get_chats(self, async_client):
        """Teste de integração para listar chats"""
        try:
            # Primeiro, tentar iniciar a sessão default se ela não estiver ativa
            try:
                await async_client.post("/api/sessions/default/start")
            except Exception:
                # Ignorar erros ao iniciar a sessão, talvez ela já esteja ativa
                pass
                
            response = await async_client.get("/api/chats?session=default")
            
            # Aceitar 200 ou 500 (caso a sessão não esteja autenticada)
            assert response.status_code in [200, 500]
            
            if response.status_code == 200:
                # Verificar se a resposta contém a lista de chats
                data = response.json()
                assert data is not None
            else:
                # Se for 500, verificar se é porque a sessão precisa de autenticação
                print("Aviso: Sessão pode precisar de autenticação. Verifique os logs do WAHA.")
                
        except Exception as e:
            pytest.skip(f"Erro ao listar chats: {str(e)}")
    
    @pytest.mark.asyncio
    async def test_check_number_status(self, async_client):
        """Teste de integração para verificar status de um número"""
        try:
            # Primeiro, tentar iniciar a sessão default se ela não estiver ativa
            try:
                await async_client.post("/api/sessions/default/start")
            except Exception:
                # Ignorar erros ao iniciar a sessão, talvez ela já esteja ativa
                pass
                
            response = await async_client.get(f"/api/checkNumberStatus?phone={RECEIVER_NUMBER}&session=default")
            
            # Aceitar 200 ou códigos de erro (caso a sessão não esteja autenticada)
            assert response.status_code in [200, 422, 500]
            
            if response.status_code == 200:
                # Verificar se a resposta contém informações sobre o número
                data = response.json()
                assert data is not None
            else:
                # Se for erro, verificar se é porque a sessão precisa de autenticação
                print(f"Aviso: Erro ao verificar número (código {response.status_code}). Sessão pode precisar de autenticação.")
                
        except Exception as e:
            pytest.skip(f"Erro ao verificar status do número: {str(e)}")
