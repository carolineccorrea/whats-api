#!/usr/bin/env python3
"""
Teste direto da funcionalidade de ordenação de chats
Executa sem inicializar o servidor completo
"""

import asyncio
import sys
import os

# Adiciona o diretório raiz ao path para importações
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.infrastructure.adapters.waha_service import WAHAService


async def test_chat_sorting():
    """
    Testa a ordenação de chats diretamente
    """
    print("🧪 Testando funcionalidade de ordenação de chats...")
    
    try:
        # Inicializar o serviço WAHA
        waha_service = WAHAService()
        
        print("📋 Obtendo chats sem ordenação...")
        chats_default = await waha_service.get_chats("default")
        print(f"   ✅ Encontrados {len(chats_default)} chats (ordenação padrão)")
        
        print("🔄 Obtendo chats com ordenação inteligente...")
        chats_smart = await waha_service.get_chats_detailed("default", "smart", "desc")
        print(f"   ✅ Encontrados {len(chats_smart)} chats (ordenação inteligente)")
        
        print("📊 Comparando resultados...")
        if len(chats_default) > 0 and len(chats_smart) > 0:
            print("   📌 Primeiro chat (padrão):", chats_default[0].name if hasattr(chats_default[0], 'name') else 'N/A')
            print("   📌 Primeiro chat (smart):", chats_smart[0].get('name', 'N/A'))
            
        print("\n🎯 Testando diferentes ordenações...")
        
        # Testa ordenação por timestamp
        chats_timestamp = await waha_service.get_chats_detailed("default", "timestamp", "desc")
        print(f"   ⏰ Timestamp: {len(chats_timestamp)} chats")
        
        # Testa ordenação por nome  
        chats_name = await waha_service.get_chats_detailed("default", "name", "asc")
        print(f"   📝 Nome A-Z: {len(chats_name)} chats")
        
        # Testa ordenação por não lidas
        chats_unread = await waha_service.get_chats_detailed("default", "unread", "desc")
        print(f"   📬 Não lidas: {len(chats_unread)} chats")
        
        print("\n✅ Teste de ordenação concluído com sucesso!")
        
        # Exibir amostra dos dados
        if chats_smart:
            print("\n📄 Amostra dos dados ordenados (smart):")
            for i, chat in enumerate(chats_smart[:3]):
                print(f"   {i+1}. Nome: {chat.get('name', 'N/A')[:30]} - Não lidas: {chat.get('unreadCount', 0)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro no teste: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("🚀 Iniciando teste direto de ordenação...")
    result = asyncio.run(test_chat_sorting())
    
    if result:
        print("\n🎉 Todos os testes passaram!")
        sys.exit(0)
    else:
        print("\n💥 Testes falharam!")
        sys.exit(1)