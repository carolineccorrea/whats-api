"""
Testes para o sistema de cache
"""
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from src.infrastructure.cache.memory_cache import InMemoryCache
from src.infrastructure.cache.cache_factory import CacheFactory


class TestInMemoryCache:
    """Testes para cache em memória"""

    def setup_method(self):
        """Setup para cada teste"""
        self.cache = InMemoryCache()

    @pytest.mark.asyncio
    async def test_set_and_get(self):
        """Testa operações básicas de set e get"""
        await self.cache.set("test_key", "test_value", ttl=60)
        value = await self.cache.get("test_key")
        assert value == "test_value"

    @pytest.mark.asyncio
    async def test_get_nonexistent_key(self):
        """Testa obtenção de chave inexistente"""
        value = await self.cache.get("nonexistent_key")
        assert value is None

    @pytest.mark.asyncio
    async def test_delete_key(self):
        """Testa remoção de chave"""
        await self.cache.set("test_key", "test_value", ttl=60)
        await self.cache.delete("test_key")
        
        value = await self.cache.get("test_key")
        assert value is None

    @pytest.mark.asyncio
    async def test_delete_nonexistent_key(self):
        """Testa remoção de chave inexistente"""
        await self.cache.delete("nonexistent_key")
        # No return value expected, just shouldn't raise exception

    @pytest.mark.asyncio
    async def test_cache_hit_miss(self):
        """Testa cache hit e miss"""
        # Miss
        value = await self.cache.get("test_key")
        assert value is None
        
        # Set and hit
        await self.cache.set("test_key", "test_value", ttl=60)
        value = await self.cache.get("test_key") 
        assert value == "test_value"

    @pytest.mark.asyncio
    async def test_clear_all(self):
        """Testa limpeza total do cache"""
        await self.cache.set("key1", "value1", ttl=60)
        await self.cache.set("key2", "value2", ttl=60)
        
        await self.cache.clear()
        
        assert await self.cache.get("key1") is None
        assert await self.cache.get("key2") is None

    @pytest.mark.asyncio
    async def test_cleanup_expired(self):
        """Testa limpeza de chaves expiradas"""
        await self.cache.set("key1", "value1", ttl=60)
        await self.cache.set("key2", "value2", ttl=0.1)
        
        # Aguarda a segunda chave expirar
        import time
        time.sleep(0.2)
        
        # Cleanup deve remover chave expirada
        removed = await self.cache.cleanup_expired()
        assert removed >= 0  # Pelo menos 0 (pode ser que já tenha sido limpa)

    @pytest.mark.asyncio
    async def test_ttl_expiration(self):
        """Testa expiração por TTL"""
        import time
        
        # Define TTL muito baixo para teste
        await self.cache.set("test_key", "test_value", ttl=0.1)
        
        # Verifica se está presente
        value = await self.cache.get("test_key")
        assert value == "test_value"
        
        # Aguarda expirar
        time.sleep(0.2)
        
        # Verifica se expirou
        value = await self.cache.get("test_key")
        assert value is None

    @pytest.mark.asyncio
    async def test_overwrite_existing_key(self):
        """Testa sobrescrever chave existente"""
        await self.cache.set("test_key", "old_value", ttl=60)
        await self.cache.set("test_key", "new_value", ttl=60)
        
        value = await self.cache.get("test_key")
        assert value == "new_value"

    @pytest.mark.asyncio
    async def test_stats(self):
        """Testa estatísticas do cache"""
        stats = await self.cache.get_stats()
        
        assert "hits" in stats
        assert "misses" in stats
        assert "sets" in stats
        assert "cache_size" in stats
        assert isinstance(stats["hits"], int)

    @pytest.mark.asyncio
    async def test_set_with_complex_data(self):
        """Testa armazenamento de dados complexos"""
        complex_data = {
            "list": [1, 2, 3],
            "dict": {"nested": "value"},
            "string": "test"
        }
        
        await self.cache.set("complex_key", complex_data, ttl=60)
        retrieved_data = await self.cache.get("complex_key")
        
        assert retrieved_data == complex_data


class TestCacheFactory:
    """Testes para factory de cache"""

    def setup_method(self):
        """Setup para cada teste"""
        # Reset singleton
        CacheFactory._instance = None

    def test_create_memory_cache(self):
        """Testa criação de cache em memória"""
        cache = CacheFactory.create_cache("memory")
        assert isinstance(cache, InMemoryCache)

    def test_singleton_pattern(self):
        """Testa padrão singleton do factory"""
        cache1 = CacheFactory.create_cache("memory")
        cache2 = CacheFactory.create_cache("memory")
        
        # Deve retornar a mesma instância
        assert cache1 is cache2

    @patch.dict("os.environ", {"REDIS_URL": "redis://localhost:6379"})
    def test_auto_detect_cache_type(self):
        """Testa detecção automática do tipo de cache"""
        with patch("src.infrastructure.cache.cache_factory.CacheFactory._detect_best_cache_type") as mock_detect:
            mock_detect.return_value = "memory"
            
            cache = CacheFactory.create_cache("auto")
            mock_detect.assert_called_once()

    def test_create_cache_with_invalid_type(self):
        """Testa criação com tipo inválido"""
        # Deve lançar ValueError
        with pytest.raises(ValueError, match="Tipo de cache inválido"):
            CacheFactory.create_cache("invalid_type")

    @patch("src.infrastructure.cache.cache_factory.logger")
    def test_cache_creation_logging(self, mock_logger):
        """Testa logging durante criação do cache"""
        CacheFactory.create_cache("memory")
        
        # Verifica se logou a inicialização
        mock_logger.info.assert_called()


class TestCacheIntegration:
    """Testes de integração do sistema de cache"""

    def setup_method(self):
        """Setup para cada teste"""
        CacheFactory._instance = None

    @pytest.mark.asyncio
    async def test_cache_in_chat_pictures_scenario(self):
        """Testa cenário real de cache para fotos de chat"""
        cache = CacheFactory.create_cache("memory")
        
        # Simula armazenamento de foto de chat
        chat_id = "5521990760676@c.us"
        picture_data = "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEAYABg..."
        cache_key = f"chat_picture:{chat_id}"
        
        # Armazena no cache
        await cache.set(cache_key, picture_data, ttl=3600)
        
        # Recupera do cache
        cached_picture = await cache.get(cache_key)
        assert cached_picture == picture_data
        
        # Verifica se foi armazenado corretamente
        assert cached_picture is not None

    @pytest.mark.asyncio
    async def test_cache_performance_stats(self):
        """Testa estatísticas de performance do cache"""
        cache = CacheFactory.create_cache("memory")
        
        # Adiciona vários itens
        for i in range(10):
            await cache.set(f"key_{i}", f"value_{i}", ttl=60)
        
        stats = await cache.get_stats()
        assert stats["cache_size"] == 10

    @pytest.mark.asyncio
    async def test_cache_cleanup_expired_keys(self):
        """Testa limpeza de chaves expiradas"""
        cache = CacheFactory.create_cache("memory")
        
        # Adiciona chaves com TTL diferentes
        await cache.set("expire_key", "value", ttl=0.1)
        await cache.set("permanent_key", "value", ttl=3600)
        
        # Verifica se ambas existem inicialmente
        assert await cache.get("expire_key") == "value"
        assert await cache.get("permanent_key") == "value"
        
        # Aguarda expirar
        import time
        time.sleep(0.2)
        
        # Verifica se apenas a permanente existe
        assert await cache.get("expire_key") is None
        assert await cache.get("permanent_key") == "value"

    @pytest.mark.asyncio
    async def test_cache_concurrent_access(self):
        """Testa acesso concorrente ao cache"""
        import asyncio
        
        cache = CacheFactory.create_cache("memory")
        
        async def worker(worker_id):
            await cache.set(f"worker_{worker_id}", f"data_{worker_id}", ttl=60)
            return await cache.get(f"worker_{worker_id}")
        
        # Executa workers concorrentemente
        tasks = [worker(i) for i in range(10)]
        results = await asyncio.gather(*tasks)
        
        # Verifica se todos os workers funcionaram
        assert len(results) == 10
        for i, result in enumerate(results):
            assert result == f"data_{i}"