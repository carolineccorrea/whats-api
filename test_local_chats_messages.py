#!/usr/bin/env python3
"""
Teste direto da rota GET /api/chats/with-messages
Simula requisições para validar o endpoint
"""

import asyncio
import json
from src.infrastructure.adapters.waha_service import WAHAService

async def test_chats_with_messages():
    service = WAHAService()
    
    print("\n" + "="*70)
    print("🧪 TESTE: GET /api/chats/with-messages")
    print("="*70)
    
    # Teste 1: Padrão
    print("\n[TEST 1] Default (page=0, page_size=20, message_count=5, sort=smart)")
    try:
        result = await service.get_chats_with_messages(
            session="default",
            page=0,
            page_size=20,
            sort_by="smart",
            order="desc",
            message_count=5
        )
        print(f"✅ Status: {result.get('status')}")
        print(f"📊 Chats retornados: {len(result.get('data', []))}")
        pagination = result.get('pagination', {})
        print(f"📄 Paginação: página {pagination.get('page')}, total {pagination.get('total_chats')} chats")
        
        if result.get('data'):
            first = result['data'][0]
            print(f"\n📱 Primeiro Chat:")
            print(f"   Nome: {first['chat'].get('name', 'Unknown')}")
            print(f"   Não lidos: {first['chat'].get('unreadCount', 0)}")
            print(f"   Mensagens: {len(first.get('lastMessages', []))}")
            
            if first.get('lastMessages'):
                msg = first['lastMessages'][0]
                print(f"\n💬 Primeira Mensagem:")
                print(f"   Corpo: {msg.get('body', '')[:60]}...")
                print(f"   De mim: {msg.get('fromMe', False)}")
    except Exception as e:
        print(f"❌ Erro: {str(e)}")
    
    # Teste 2: Com message_count customizado
    print("\n[TEST 2] Custom message_count=10")
    try:
        result = await service.get_chats_with_messages(
            session="default",
            page=0,
            page_size=5,
            message_count=10
        )
        print(f"✅ Status: {result.get('status')}")
        if result.get('data'):
            first = result['data'][0]
            print(f"📊 Chats: {len(result.get('data'))}")
            print(f"💬 Mensagens no primeiro chat: {len(first.get('lastMessages', []))}")
    except Exception as e:
        print(f"❌ Erro: {str(e)}")
    
    # Teste 3: Ordenação por não lidos
    print("\n[TEST 3] Sort by UNREAD (mais urgentes)")
    try:
        result = await service.get_chats_with_messages(
            session="default",
            page=0,
            page_size=10,
            sort_by="unread",
            order="desc",
            message_count=3
        )
        print(f"✅ Status: {result.get('status')}")
        if result.get('data'):
            first = result['data'][0]
            print(f"📱 Chat mais urgente: {first['chat'].get('name')}")
            print(f"🔔 Mensagens não lidas: {first['chat'].get('unreadCount', 0)}")
    except Exception as e:
        print(f"❌ Erro: {str(e)}")
    
    # Teste 4: Paginação
    print("\n[TEST 4] Pagination (page=1, page_size=10)")
    try:
        result = await service.get_chats_with_messages(
            session="default",
            page=1,
            page_size=10,
            message_count=5
        )
        print(f"✅ Status: {result.get('status')}")
        pagination = result.get('pagination', {})
        print(f"📄 Página: {pagination.get('page')}")
        print(f"📊 Chats nesta página: {len(result.get('data', []))}")
        print(f"➡️  Tem próxima página: {pagination.get('has_next')}")
        print(f"⬅️  Tem página anterior: {pagination.get('has_previous')}")
    except Exception as e:
        print(f"❌ Erro: {str(e)}")
    
    print("\n" + "="*70)
    print("✅ TESTES COMPLETOS")
    print("="*70 + "\n")

if __name__ == "__main__":
    asyncio.run(test_chats_with_messages())
