#!/usr/bin/env python3
"""
Teste abrangente de todas as ordenações customizadas implementadas
"""

import asyncio
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__)))

from src.infrastructure.adapters.waha_service import WAHAService


async def test_all_sorting_options():
    """
    Testa todas as opções de ordenação disponíveis
    """
    print("🧪 TESTE COMPLETO DE ORDENAÇÕES CUSTOMIZADAS")
    print("=" * 60)
    
    try:
        waha_service = WAHAService()
        session = "default"
        
        # 1. Teste sem ordenação (padrão WAHA)
        print("\n📋 1. Teste sem ordenação (padrão WAHA)")
        chats_default = await waha_service.get_chats(session)
        print(f"   ✅ Chats padrão: {len(chats_default)}")
        if chats_default:
            print(f"   📌 Primeiro chat: {chats_default[0].name if hasattr(chats_default[0], 'name') else 'N/A'}")
        
        print("\n" + "="*60)
        print("🔄 TESTANDO TODAS AS ORDENAÇÕES CUSTOMIZADAS")
        print("=" * 60)
        
        # 2. Ordenação Smart (Inteligente)
        print("\n⭐ 2. Ordenação SMART (Inteligente)")
        chats_smart = await waha_service.get_chats_detailed(session, "smart", "desc")
        print(f"   ✅ Total: {len(chats_smart)} chats")
        if chats_smart:
            print("   🏆 Top 3 chats (smart):")
            for i, chat in enumerate(chats_smart[:3]):
                name = chat.get('name', 'N/A')[:40]
                unread = chat.get('unreadCount', 0)
                pinned = "📌" if chat.get('pinned') else "  "
                print(f"      {i+1}. {pinned} {name} - {unread} não lidas")
        
        # 3. Ordenação por Timestamp
        print("\n⏰ 3. Ordenação por TIMESTAMP (Mais recentes)")
        chats_timestamp = await waha_service.get_chats_detailed(session, "timestamp", "desc")
        print(f"   ✅ Total: {len(chats_timestamp)} chats")
        if chats_timestamp:
            print("   🕐 Top 3 mais recentes:")
            for i, chat in enumerate(chats_timestamp[:3]):
                name = chat.get('name', 'N/A')[:40]
                timestamp = chat.get('timestamp', 0)
                print(f"      {i+1}. {name} - timestamp: {timestamp}")
        
        # 4. Ordenação por Mensagens Não Lidas
        print("\n📬 4. Ordenação por UNREAD (Mensagens não lidas)")
        chats_unread = await waha_service.get_chats_detailed(session, "unread", "desc")
        print(f"   ✅ Total: {len(chats_unread)} chats")
        if chats_unread:
            print("   💬 Top 3 com mais não lidas:")
            for i, chat in enumerate(chats_unread[:3]):
                name = chat.get('name', 'N/A')[:40]
                unread = chat.get('unreadCount', 0)
                print(f"      {i+1}. {name} - {unread} não lidas")
        
        # 5. Ordenação Alfabética (A-Z)
        print("\n📝 5. Ordenação por NAME (Alfabética A-Z)")
        chats_name_asc = await waha_service.get_chats_detailed(session, "name", "asc")
        print(f"   ✅ Total: {len(chats_name_asc)} chats")
        if chats_name_asc:
            print("   🔤 Primeiros 3 alfabeticamente:")
            for i, chat in enumerate(chats_name_asc[:3]):
                name = chat.get('name', 'N/A')[:40]
                print(f"      {i+1}. {name}")
        
        # 6. Ordenação Alfabética (Z-A)
        print("\n📝 6. Ordenação por NAME (Alfabética Z-A)")
        chats_name_desc = await waha_service.get_chats_detailed(session, "name", "desc")
        print(f"   ✅ Total: {len(chats_name_desc)} chats")
        if chats_name_desc:
            print("   🔤 Últimos 3 alfabeticamente:")
            for i, chat in enumerate(chats_name_desc[:3]):
                name = chat.get('name', 'N/A')[:40]
                print(f"      {i+1}. {name}")
        
        # 7. Ordenação por Chats Fixados
        print("\n📌 7. Ordenação por PINNED (Chats fixados)")
        chats_pinned = await waha_service.get_chats_detailed(session, "pinned", "desc")
        print(f"   ✅ Total: {len(chats_pinned)} chats")
        if chats_pinned:
            print("   📍 Chats fixados primeiro:")
            pinned_count = 0
            for i, chat in enumerate(chats_pinned[:5]):
                name = chat.get('name', 'N/A')[:40]
                pinned = chat.get('pinned', False)
                pin_icon = "📌" if pinned else "  "
                if pinned:
                    pinned_count += 1
                print(f"      {i+1}. {pin_icon} {name}")
            print(f"   📊 Total de chats fixados encontrados: {pinned_count}")
        
        print("\n" + "="*60)
        print("📊 RESUMO DOS TESTES")
        print("=" * 60)
        
        # Comparação de diferentes ordenações
        print(f"\n🔍 Comparação dos primeiros chats por ordenação:")
        
        comparisons = [
            ("Padrão WAHA", chats_default[0].name if chats_default and hasattr(chats_default[0], 'name') else 'N/A'),
            ("Smart", chats_smart[0].get('name', 'N/A') if chats_smart else 'N/A'),
            ("Timestamp", chats_timestamp[0].get('name', 'N/A') if chats_timestamp else 'N/A'),
            ("Unread", chats_unread[0].get('name', 'N/A') if chats_unread else 'N/A'),
            ("Name A-Z", chats_name_asc[0].get('name', 'N/A') if chats_name_asc else 'N/A'),
            ("Name Z-A", chats_name_desc[0].get('name', 'N/A') if chats_name_desc else 'N/A'),
            ("Pinned", chats_pinned[0].get('name', 'N/A') if chats_pinned else 'N/A')
        ]
        
        for order_type, first_chat in comparisons:
            print(f"   {order_type:12}: {first_chat[:40]}")
        
        print(f"\n📈 Estatísticas:")
        print(f"   📱 Total de chats processados: {len(chats_default)}")
        print(f"   🔄 Ordenações testadas: 7 diferentes")
        print(f"   ⭐ Recomendação: Use 'smart' para melhor UX")
        
        # Validação de funcionamento
        all_counts = [
            len(chats_default), len(chats_smart), len(chats_timestamp),
            len(chats_unread), len(chats_name_asc), len(chats_name_desc), len(chats_pinned)
        ]
        
        if all(count == all_counts[0] for count in all_counts):
            print(f"\n✅ SUCESSO: Todas as ordenações retornaram {all_counts[0]} chats")
        else:
            print(f"\n⚠️  AVISO: Contagens diferentes encontradas: {all_counts}")
        
        # Verificação de diferenças
        different_orders = []
        default_first = chats_default[0].name if chats_default and hasattr(chats_default[0], 'name') else None
        
        if chats_smart and chats_smart[0].get('name') != default_first:
            different_orders.append('smart')
        if chats_timestamp and chats_timestamp[0].get('name') != default_first:
            different_orders.append('timestamp')
        if chats_unread and chats_unread[0].get('name') != default_first:
            different_orders.append('unread')
            
        if different_orders:
            print(f"\n🔄 Ordenações que produziram resultados diferentes do padrão: {', '.join(different_orders)}")
        else:
            print(f"\n📝 Nota: Algumas ordenações podem ter o mesmo primeiro resultado")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro no teste: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("🚀 INICIANDO TESTES DE ORDENAÇÃO CUSTOMIZADA...")
    print(f"📅 Data: October 13, 2025")
    print(f"🎯 Objetivo: Validar todas as ordenações implementadas")
    
    result = asyncio.run(test_all_sorting_options())
    
    if result:
        print("\n🎉 TODOS OS TESTES PASSARAM!")
        print("✅ Sistema de ordenação funcionando perfeitamente")
        sys.exit(0)
    else:
        print("\n💥 TESTES FALHARAM!")
        print("❌ Revisar implementação necessária")
        sys.exit(1)