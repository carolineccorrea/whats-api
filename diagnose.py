#!/usr/bin/env python3
"""
Script de diagnóstico rápido - verifica status de todos os componentes
Saída visual em tempo real com statusses claros.
"""

import asyncio
import sys
import os
from datetime import datetime
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

# ============================================================================
# DIAGNOSTICS
# ============================================================================

class Diagnostics:
    """Executa diagnósticos rápidos do sistema"""
    
    def __init__(self):
        self.results = {}
        self.spinner_idx = 0
        self.spinner = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
    
    def spinner(self):
        """Retorna caractere spinner"""
        char = self.spinner[self.spinner_idx % len(self.spinner)]
        self.spinner_idx += 1
        return char
    
    async def run_all(self):
        """Executa todos os diagnósticos"""
        print("\n" + "="*80)
        print("🔍 DIAGNÓSTICO RÁPIDO DO SISTEMA - WPP API".center(80))
        print("="*80 + "\n")
        
        # Diagnósticos
        await self.check_env_vars()
        await self.check_dependencies()
        await self.check_upstash()
        await self.check_redis_local()
        await self.check_server()
        await self.check_configs()
        
        # Resultado
        self.print_summary()
    
    def print_status(self, name: str, status: bool, details: str = ""):
        """Imprime status com formatação"""
        status_str = "✅ OK" if status else "❌ ERRO"
        details_str = f" - {details}" if details else ""
        print(f"  {status_str} {name}{details_str}")
        self.results[name] = status
    
    async def check_env_vars(self):
        """Verifica variáveis de ambiente"""
        print("\n📋 Variáveis de Ambiente")
        print("-" * 80)
        
        from src.config import settings
        
        checks = {
            "UPSTASH_REDIS_REST_URL": bool(settings.UPSTASH_REDIS_REST_URL),
            "UPSTASH_REDIS_REST_TOKEN": bool(settings.UPSTASH_REDIS_REST_TOKEN),
            "REDIS_URL": bool(settings.REDIS_URL),
            "WEBHOOK_URL": bool(settings.WEBHOOK_URL),
            "WAHA_BASE_URL": bool(settings.WAHA_BASE_URL),
            "MONGODB_URI": bool(settings.MONGODB_URI),
        }
        
        for var_name, is_set in checks.items():
            status = "✅" if is_set else "❌"
            print(f"  {status} {var_name}")
        
        all_set = all(checks.values())
        self.results["Variáveis de Ambiente"] = all_set
    
    async def check_dependencies(self):
        """Verifica dependências instaladas"""
        print("\n📦 Dependências")
        print("-" * 80)
        
        dependencies = [
            ("fastapi", "FastAPI"),
            ("uvicorn", "Uvicorn"),
            ("redis", "Redis-py"),
            ("upstash_redis", "Upstash-Redis"),
            ("httpx", "HTTPX"),
            ("pydantic", "Pydantic"),
            ("motor", "Motor (Async MongoDB)"),
        ]
        
        all_ok = True
        for module_name, display_name in dependencies:
            try:
                __import__(module_name)
                print(f"  ✅ {display_name}")
            except ImportError:
                print(f"  ❌ {display_name} (faltando)")
                all_ok = False
        
        self.results["Dependências"] = all_ok
    
    async def check_upstash(self):
        """Verifica conectividade Upstash"""
        print("\n🔗 Upstash Redis")
        print("-" * 80)
        
        try:
            from src.config import settings
            from src.infrastructure.cache.message_history_cache import MessageHistoryCache
            
            if not settings.UPSTASH_REDIS_REST_URL:
                print("  ❌ URL não configurada")
                self.results["Upstash Redis"] = False
                return
            
            cache = MessageHistoryCache(
                rest_url=settings.UPSTASH_REDIS_REST_URL,
                rest_token=settings.UPSTASH_REDIS_REST_TOKEN
            )
            
            if cache._initialized:
                try:
                    cache._redis.ping()
                    print("  ✅ Conectado")
                    print(f"  ℹ️  URL: {settings.UPSTASH_REDIS_REST_URL[:40]}...")
                    
                    # Tentar obter stats
                    stats = await cache.get_stats()
                    contacts = stats.get("contacts_cached", 0)
                    messages = stats.get("total_messages_cached", 0)
                    print(f"  ℹ️  Contatos em cache: {contacts}")
                    print(f"  ℹ️  Mensagens em cache: {messages}")
                    
                    self.results["Upstash Redis"] = True
                except Exception as e:
                    print(f"  ⚠️  Falha no ping: {str(e)[:50]}")
                    self.results["Upstash Redis"] = False
            else:
                print("  ❌ Não inicializado")
                self.results["Upstash Redis"] = False
                
        except Exception as e:
            print(f"  ❌ Erro: {str(e)[:60]}")
            self.results["Upstash Redis"] = False
    
    async def check_redis_local(self):
        """Verifica Redis local"""
        print("\n🗄️  Redis Local")
        print("-" * 80)
        
        try:
            from src.config import settings
            from src.infrastructure.cache.redis_cache import RedisCache
            
            cache = RedisCache(redis_url=settings.REDIS_URL)
            redis = await cache._get_redis()
            result = await redis.ping()
            
            if result:
                print("  ✅ Conectado")
                print(f"  ℹ️  URL: {settings.REDIS_URL}")
                
                # Stats
                stats = await cache.get_stats()
                print(f"  ℹ️  Hit ratio: {stats.get('hit_ratio', 0)}%")
                print(f"  ℹ️  Total requests: {stats.get('total_requests', 0)}")
                
                self.results["Redis Local"] = True
            else:
                print("  ❌ Não respondendo")
                self.results["Redis Local"] = False
                
        except Exception as e:
            print(f"  ⚠️  Indisponível: {str(e)[:50]}")
            print(f"     (Hybrid cache usará apenas memória)")
            self.results["Redis Local"] = False
    
    async def check_server(self):
        """Verifica server status"""
        print("\n🚀 Servidor")
        print("-" * 80)
        
        try:
            import httpx
            
            try:
                with httpx.Client(timeout=2) as client:
                    response = client.get("http://localhost:8000/docs")
                    if response.status_code == 200:
                        print("  ✅ Servidor rodando (FastAPI)")
                        print("  ℹ️  URL: http://localhost:8000")
                        print("  ℹ️  Docs: http://localhost:8000/docs")
                        self.results["Servidor"] = True
                    else:
                        print(f"  ⚠️  Status: {response.status_code}")
                        self.results["Servidor"] = False
            except httpx.ConnectError:
                print("  ❌ Não está rodando")
                print("     Inicie com: python -m uvicorn src.main:app --reload")
                self.results["Servidor"] = False
                
        except Exception as e:
            print(f"  ❌ Erro: {str(e)[:50]}")
            self.results["Servidor"] = False
    
    async def check_configs(self):
        """Verifica configurações críticas"""
        print("\n⚙️  Configurações")
        print("-" * 80)
        
        try:
            from src.config import settings
            from src.infrastructure.websocket.websocket_manager import manager
            
            print(f"  ℹ️  LOG_LEVEL: {settings.LOG_LEVEL}")
            print(f"  ℹ️  WebSocket connections: {manager.get_connection_count()}")
            print(f"  ℹ️  CORS origins: {len(settings.CORS_ORIGINS)} configurados")
            print(f"  ℹ️  Auto-start WAHA: {'Sim' if settings.WAHA_AUTO_START else 'Não'}")
            
            self.results["Configurações"] = True
            
        except Exception as e:
            print(f"  ❌ Erro: {str(e)[:50]}")
            self.results["Configurações"] = False
    
    def print_summary(self):
        """Imprime sumário final"""
        print("\n" + "="*80)
        print("📊 SUMÁRIO".center(80))
        print("="*80 + "\n")
        
        total = len(self.results)
        passed = sum(1 for v in self.results.values() if v)
        failed = total - passed
        
        # Listar resultados
        for name, status in self.results.items():
            status_str = "✅" if status else "❌"
            print(f"  {status_str} {name}")
        
        # Percentual
        percentage = (passed / total * 100) if total > 0 else 0
        print(f"\n📈 Score: {passed}/{total} ({percentage:.0f}%)")
        
        # Recomendações
        print("\n💡 Recomendações:")
        
        issues = {
            "Variáveis de Ambiente": "Configure .env com UPSTASH_REDIS_REST_URL e token",
            "Dependências": "Execute: pip install -r requirements.txt",
            "Upstash Redis": "Verifique credenciais em console.upstash.com",
            "Redis Local": "Execute: redis-server",
            "Servidor": "Execute: python -m uvicorn src.main:app --reload",
        }
        
        for name, issue in issues.items():
            if name in self.results and not self.results[name]:
                print(f"  • {issue}")
        
        if passed == total:
            print("  🎉 Tudo está OK! Sistema pronto para testes.")
        elif passed >= total * 0.8:
            print("  ⚠️  Sistema parcialmente funcional. Verifique os itens acima.")
        else:
            print("  ❌ Sistema não está pronto. Corrija os erros acima.")
        
        print("\n" + "="*80 + "\n")
        
        # Próximos passos
        if passed == total:
            print("🚀 Próximos Passos:")
            print("  1. Execute testes: python test_redis_integration.py")
            print("  2. Inicie monitoramento: python monitor_logs.py")
            print("  3. Veja guia completo: TESTE_REDIS_GUIDE.md")


async def main():
    """Função principal"""
    try:
        diag = Diagnostics()
        await diag.run_all()
    except KeyboardInterrupt:
        print("\n\n⏹️  Diagnóstico interrompido pelo usuário\n")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Erro fatal: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
