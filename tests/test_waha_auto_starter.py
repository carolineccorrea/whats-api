"""
Testes para o sistema de auto-start WAHA
"""
import pytest
from unittest.mock import patch, AsyncMock, MagicMock, PropertyMock
import asyncio
from src.services.waha_auto_starter import WAHASessionAutoStarter, start_waha_session_on_startup


class TestWAHAAutoStarter:
    """Testes para o auto-starter da sessão WAHA"""

    def setup_method(self):
        """Setup para cada teste"""
        self.auto_starter = WAHASessionAutoStarter()
        self.auto_starter.base_url = "http://localhost:3000"
        self.auto_starter.session_name = "test_session"
        self.auto_starter.auto_start_enabled = True

    @pytest.mark.asyncio
    @patch("httpx.AsyncClient.get")
    async def test_check_waha_health_success(self, mock_get):
        """Testa verificação de saúde do WAHA - sucesso"""
        # Mock resposta de sucesso
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_get.return_value = mock_response
        
        result = await self.auto_starter.check_waha_health()
        
        assert result is True
        mock_get.assert_called_once()

    @pytest.mark.asyncio
    @patch("httpx.AsyncClient.get")
    async def test_check_waha_health_failure(self, mock_get):
        """Testa verificação de saúde do WAHA - falha"""
        # Mock resposta de erro
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_get.return_value = mock_response
        
        result = await self.auto_starter.check_waha_health()
        
        assert result is False

    @pytest.mark.asyncio
    @patch("httpx.AsyncClient.get")
    async def test_check_waha_health_exception(self, mock_get):
        """Testa verificação de saúde com exceção de rede"""
        # Mock exceção
        mock_get.side_effect = Exception("Connection error")
        
        result = await self.auto_starter.check_waha_health()
        
        assert result is False

    @pytest.mark.asyncio  
    @patch("httpx.AsyncClient.get")
    async def test_get_session_status_exists(self, mock_get):
        """Testa obtenção de status de sessão existente"""
        # Mock resposta com sessão existente
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"status": "WORKING"}
        mock_get.return_value = mock_response
        
        result = await self.auto_starter.get_session_status()
        
        assert result == "WORKING"
        mock_get.assert_called_once()

    @pytest.mark.asyncio
    @patch("httpx.AsyncClient.get") 
    async def test_get_session_status_not_found(self, mock_get):
        """Testa obtenção de status de sessão inexistente"""
        # Mock resposta 404
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_get.return_value = mock_response
        
        result = await self.auto_starter.get_session_status()
        
        assert result is None

    @pytest.mark.asyncio
    @patch("httpx.AsyncClient.post")
    async def test_start_session_success(self, mock_post):
        """Testa inicio de sessão com sucesso"""
        # Mock resposta de sucesso
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_post.return_value = mock_response
        
        result = await self.auto_starter.start_session()
        
        assert result is True
        mock_post.assert_called_once()

    @pytest.mark.asyncio
    @patch("httpx.AsyncClient.post")
    async def test_start_session_failure(self, mock_post):
        """Testa falha no inicio de sessão"""
        # Mock resposta de erro
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.text = "Bad request"
        mock_post.return_value = mock_response
        
        result = await self.auto_starter.start_session()
        
        assert result is False

    @pytest.mark.asyncio
    async def test_wait_for_waha_availability_success(self):
        """Testa espera por disponibilidade do WAHA - sucesso"""
        with patch.object(self.auto_starter, 'check_waha_health', return_value=True):
            result = await self.auto_starter.wait_for_waha_availability(max_attempts=2, delay=0.1)
            assert result is True

    @pytest.mark.asyncio
    async def test_wait_for_waha_availability_timeout(self):
        """Testa espera por disponibilidade com timeout"""
        with patch.object(self.auto_starter, 'check_waha_health', return_value=False):
            result = await self.auto_starter.wait_for_waha_availability(max_attempts=2, delay=0.1)
            assert result is False

    @pytest.mark.asyncio
    async def test_auto_start_session_new_session(self):
        """Testa auto-start com sessão nova"""
        # Mock: WAHA disponível, sessão não existe
        with patch.object(self.auto_starter, 'wait_for_waha_availability', return_value=True), \
             patch.object(self.auto_starter, 'get_session_status', return_value=None), \
             patch.object(self.auto_starter, 'start_session', return_value=True):
            
            result = await self.auto_starter.auto_start_session()
            assert result is True

    @pytest.mark.asyncio
    async def test_auto_start_session_stopped_session(self):
        """Testa auto-start com sessão parada"""
        # Mock: WAHA disponível, sessão parada
        with patch.object(self.auto_starter, 'wait_for_waha_availability', return_value=True), \
             patch.object(self.auto_starter, 'get_session_status', return_value="STOPPED"), \
             patch.object(self.auto_starter, 'start_session', return_value=True):
            
            result = await self.auto_starter.auto_start_session()
            assert result is True

    @pytest.mark.asyncio
    async def test_auto_start_session_already_working(self):
        """Testa auto-start com sessão já funcionando"""
        # Mock: WAHA disponível, sessão funcionando
        with patch.object(self.auto_starter, 'wait_for_waha_availability', return_value=True), \
             patch.object(self.auto_starter, 'get_session_status', return_value="WORKING"):
            
            result = await self.auto_starter.auto_start_session()
            assert result is True

    @pytest.mark.asyncio
    async def test_auto_start_session_waha_unavailable(self):
        """Testa auto-start com WAHA indisponível"""
        # Mock: WAHA indisponível
        with patch.object(self.auto_starter, 'wait_for_waha_availability', return_value=False):
            result = await self.auto_starter.auto_start_session()
            assert result is False

    def test_get_headers_with_api_key(self):
        """Testa headers com API key"""
        self.auto_starter.api_key = "test_key"
        headers = self.auto_starter._get_headers()
        assert headers == {"X-Api-Key": "test_key"}

    def test_get_headers_without_api_key(self):
        """Testa headers sem API key"""
        self.auto_starter.api_key = ""
        headers = self.auto_starter._get_headers()
        assert headers == {}

    @pytest.mark.asyncio
    async def test_startup_function_disabled(self):
        """Testa função de startup com auto-start desabilitado"""
        with patch("src.services.waha_auto_starter.waha_auto_starter") as mock_starter:
            mock_starter.auto_start_enabled = False
            
            await start_waha_session_on_startup()
            
            # Não deve tentar iniciar se desabilitado
            mock_starter.auto_start_session.assert_not_called()

    @pytest.mark.asyncio
    async def test_startup_function_enabled(self):
        """Testa função de startup com auto-start habilitado"""
        with patch("src.services.waha_auto_starter.waha_auto_starter") as mock_starter, \
             patch("asyncio.create_task") as mock_create_task:
            
            mock_starter.auto_start_enabled = True
            mock_starter.session_name = "test"
            
            await start_waha_session_on_startup()
            
            # Deve criar task em background
            mock_create_task.assert_called_once()

    @pytest.mark.asyncio
    async def test_startup_function_exception(self):
        """Testa função de startup com exceção"""
        with patch("src.services.waha_auto_starter.waha_auto_starter") as mock_starter:
            mock_starter.auto_start_enabled = True
            mock_starter.session_name = "test"
            # Simula exceção ao acessar propriedades
            type(mock_starter).session_name = PropertyMock(side_effect=Exception("Test error"))
            
            # Não deve lançar exceção, apenas logar
            await start_waha_session_on_startup()


class TestAutoStarterConfiguration:
    """Testes para configuração do auto-starter"""
    
    def test_auto_starter_initialization(self):
        """Testa inicialização do auto-starter"""
        starter = WAHASessionAutoStarter()
        
        assert starter.timeout == 30.0
        assert hasattr(starter, 'base_url')
        assert hasattr(starter, 'session_name') 
        assert hasattr(starter, 'auto_start_enabled')

    def test_auto_starter_with_custom_config(self):
        """Testa auto-starter com configuração customizada"""
        with patch("src.services.waha_auto_starter.settings") as mock_settings:
            mock_settings.WAHA_BASE_URL = "http://custom:3000"
            mock_settings.WAHA_API_KEY = "custom_key"
            mock_settings.WAHA_AUTO_START_SESSION = "custom_session"
            mock_settings.WAHA_AUTO_START = True
            
            starter = WAHASessionAutoStarter()
            
            assert starter.base_url == "http://custom:3000"
            assert starter.api_key == "custom_key"
            assert starter.session_name == "custom_session"
            assert starter.auto_start_enabled is True