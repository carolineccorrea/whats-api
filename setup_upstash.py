#!/usr/bin/env python3
"""
Setup Upstash Redis - Guia interativo de configuração
Ajuda a configurar as variáveis de ambiente corretamente
"""

import os
import sys
from pathlib import Path

def print_header(text):
    """Imprime cabeçalho"""
    print(f"\n{'='*80}")
    print(f"{text.center(80)}")
    print(f"{'='*80}\n")

def print_step(num, text):
    """Imprime passo numerado"""
    print(f"\n{num}. {text}")
    print("-" * 80)

def setup_upstash():
    """Setup interativo do Upstash"""
    print_header("⚙️ SETUP UPSTASH REDIS - WPP API")
    
    print("""
📋 O que você precisa:
  1. Uma conta no Upstash (https://upstash.com)
  2. Uma instância Redis criada
  3. Credenciais REST API
  4. Arquivo .env no projeto
    """)
    
    # Passo 1
    print_step(1, "Criar conta no Upstash")
    print("""
  1.1 Acesse: https://upstash.com/
  1.2 Clique em "Sign Up"
  1.3 Use Google, GitHub ou email
  1.4 Confirme email
  1.5 Complete onboarding
  """)
    
    input("▶️  Pressione Enter quando conta criada...")
    
    # Passo 2
    print_step(2, "Criar banco Redis")
    print("""
  2.1 No console: https://console.upstash.com
  2.2 Clique em "+ Create Database"
  2.3 Configure:
      - Name: wpp-api-redis
      - Region: São Paulo (sa-east-1)
      - Database Type: Redis
      - Eviction Policy: No eviction
  2.4 Clique em "Create"
  2.5 Aguarde ~30 segundos para criar
    """)
    
    input("▶️  Pressione Enter quando banco criado...")
    
    # Passo 3
    print_step(3, "Obter credenciais REST API")
    print("""
  3.1 No console Upstash, banco criado aparecerá
  3.2 Clique no banco "wpp-api-redis"
  3.3 Abra aba "REST API"
  3.4 Veja campos:
      - UPSTASH_REDIS_REST_URL: https://your-instance.upstash.io
      - UPSTASH_REDIS_REST_TOKEN: <seu_token>
  3.5 Copie os dois valores
    """)
    
    # Coletar credenciais
    print("\n📝 Insira as credenciais (cole do Upstash Console):")
    
    url = input("\n▶️  UPSTASH_REDIS_REST_URL: ").strip()
    if not url.startswith("https://"):
        print("❌ URL deve começar com https://")
        return False
    
    token = input("▶️  UPSTASH_REDIS_REST_TOKEN: ").strip()
    if len(token) < 10:
        print("❌ Token parece inválido (muito curto)")
        return False
    
    # Passo 4
    print_step(4, "Configurar .env")
    
    env_file = Path(__file__).parent / ".env"
    
    print(f"\n📁 Arquivo: {env_file}")
    
    # Ler .env existente
    env_content = ""
    if env_file.exists():
        with open(env_file, "r") as f:
            env_content = f.read()
    
    # Adicionar/atualizar variáveis Upstash
    lines = env_content.split("\n") if env_content else []
    
    # Remover linhas existentes de Upstash
    lines = [l for l in lines if not l.startswith("UPSTASH_REDIS_REST_")]
    
    # Adicionar novas linhas
    lines.append(f"UPSTASH_REDIS_REST_URL={url}")
    lines.append(f"UPSTASH_REDIS_REST_TOKEN={token}")
    
    # Escrever arquivo
    new_content = "\n".join(lines).strip() + "\n"
    
    with open(env_file, "w") as f:
        f.write(new_content)
    
    print(f"✅ .env atualizado com credenciais Upstash")
    
    # Passo 5
    print_step(5, "Instalar dependência")
    print("""
  5.1 Execute no terminal:
      pip install upstash-redis
  
  5.2 Ou adicione a requirements.txt:
      upstash-redis>=0.15.0
    """)
    
    response = input("\n▶️  Dependência já instalada? (s/n): ").strip().lower()
    
    if response != "s":
        print("\n❌ Por favor, instale a dependência e volte")
        return False
    
    # Passo 6
    print_step(6, "Testar conexão")
    print("\n🧪 Testando conexão com Upstash...")
    
    try:
        from src.infrastructure.cache.message_history_cache import MessageHistoryCache
        
        cache = MessageHistoryCache(rest_url=url, rest_token=token)
        
        if cache._initialized:
            print("✅ Conexão com Upstash estabelecida!")
            
            # Testar ping
            try:
                cache._redis.ping()
                print("✅ Redis respondendo (ping OK)")
            except Exception as e:
                print(f"⚠️  Ping falhou: {e}")
                return False
            
            # Stats
            try:
                stats = await cache.get_stats()
                print(f"✅ Stats obtidas: {stats}")
            except Exception as e:
                print(f"⚠️  Erro ao obter stats: {e}")
            
            return True
        else:
            print("❌ Não conseguiu inicializar")
            return False
            
    except ImportError:
        print("❌ upstash-redis não está instalado")
        print("   Execute: pip install upstash-redis")
        return False
    except Exception as e:
        print(f"❌ Erro na conexão: {e}")
        return False

def main():
    """Função principal"""
    try:
        # Verificar se já tem credenciais
        from src.config import settings
        
        if settings.UPSTASH_REDIS_REST_URL and settings.UPSTASH_REDIS_REST_TOKEN:
            print_header("✅ UPSTASH JÁ CONFIGURADO")
            print(f"""
  URL: {settings.UPSTASH_REDIS_REST_URL[:50]}...
  Token: ***{settings.UPSTASH_REDIS_REST_TOKEN[-10:]}
            """)
            
            response = input("\n▶️  Reconfigurá credenciais? (s/n): ").strip().lower()
            if response != "s":
                print("\n✅ Setup já completo!")
                return True
        
        # Executar setup
        success = setup_upstash()
        
        if success:
            print_header("✅ SETUP COMPLETO!")
            print("""
  Próximas etapas:
  1. Execute diagnóstico: python diagnose.py
  2. Execute testes: python test_redis_integration.py
  3. Inicie app: python -m uvicorn src.main:app --reload
            """)
        else:
            print_header("❌ SETUP NÃO CONCLUÍDO")
            print("Verifique as informações e tente novamente")
        
        return success
        
    except KeyboardInterrupt:
        print("\n\n⏹️  Setup cancelado pelo usuário\n")
        return False
    except Exception as e:
        print(f"\n❌ Erro: {e}\n")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    import asyncio
    
    success = main()
    sys.exit(0 if success else 1)
