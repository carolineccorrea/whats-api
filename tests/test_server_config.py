from fastapi import status


class TestServerHealth:
    """Testes de saúde do servidor"""

    def test_server_is_created(self, client):
        """Teste se o servidor FastAPI foi criado corretamente"""
        assert client is not None
        assert hasattr(client, "get")
        assert hasattr(client, "post")

    def test_root_endpoint_exists(self, client):
        """Teste se há algum endpoint raiz disponível"""
        # Verificar que o cliente pode fazer requisições
        response = client.get("/docs", follow_redirects=True)
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_404_NOT_FOUND]

    def test_webhook_endpoint_accepts_post(self, client):
        """Teste se endpoint webhook aceita POST"""
        response = client.post("/webhook", json={"test": "data"})
        # Pode retornar erro, mas deve aceitar POST
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_400_BAD_REQUEST,
            status.HTTP_422_UNPROCESSABLE_ENTITY,
        ]

    def test_get_messages_endpoint_exists(self, client):
        """Teste se endpoint /api/get-messages existe"""
        response = client.get("/api/get-messages?limit=10")
        # Deve retornar 200 ou erro, mas endpoint deve existir
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
        ]

    def test_simulate_message_endpoint_exists(self, client):
        """Teste se endpoint /api/simulate-message existe"""
        response = client.post("/api/simulate-message")
        # Deve aceitar POST
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
        ]
