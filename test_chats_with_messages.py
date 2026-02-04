#!/usr/bin/env python3
"""
Script de teste para a rota GET /api/chats/with-messages
Testa paginação, ordenação e customização de mensagens
"""

import requests
import json
import time
from typing import Dict, Any

# Configuração
BASE_URL = "https://seu-api.com"  # Alterar para sua URL
TIMEOUT = 30

class ChatAPITester:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.session = requests.Session()
    
    def test_default(self) -> Dict[str, Any]:
        """Teste padrão - 20 chats + 5 mensagens, ordenação smart"""
        print("\n" + "="*60)
        print("TEST 1: Default (20 chats, 5 msgs, smart sort)")
        print("="*60)
        
        url = f"{self.base_url}/api/chats/with-messages"
        start = time.time()
        resp = self.session.get(url, timeout=TIMEOUT)
        duration = time.time() - start
        
        data = resp.json()
        self._print_results(data, duration)
        return data
    
    def test_custom_message_count(self, count: int = 10) -> Dict[str, Any]:
        """Teste com número customizável de mensagens"""
        print("\n" + "="*60)
        print(f"TEST 2: Custom message_count={count}")
        print("="*60)
        
        url = f"{self.base_url}/api/chats/with-messages?message_count={count}"
        start = time.time()
        resp = self.session.get(url, timeout=TIMEOUT)
        duration = time.time() - start
        
        data = resp.json()
        self._print_results(data, duration)
        return data
    
    def test_pagination(self, page: int = 1, page_size: int = 10) -> Dict[str, Any]:
        """Teste de paginação"""
        print("\n" + "="*60)
        print(f"TEST 3: Pagination (page={page}, page_size={page_size})")
        print("="*60)
        
        url = f"{self.base_url}/api/chats/with-messages?page={page}&page_size={page_size}"
        start = time.time()
        resp = self.session.get(url, timeout=TIMEOUT)
        duration = time.time() - start
        
        data = resp.json()
        self._print_results(data, duration)
        return data
    
    def test_sort_unread(self) -> Dict[str, Any]:
        """Teste ordenação por mensagens não lidas"""
        print("\n" + "="*60)
        print("TEST 4: Sort by UNREAD (mais urgentes)")
        print("="*60)
        
        url = f"{self.base_url}/api/chats/with-messages?sort_by=unread&order=desc&message_count=7"
        start = time.time()
        resp = self.session.get(url, timeout=TIMEOUT)
        duration = time.time() - start
        
        data = resp.json()
        self._print_results(data, duration)
        return data
    
    def test_sort_timestamp(self) -> Dict[str, Any]:
        """Teste ordenação por timestamp (mais recentes)"""
        print("\n" + "="*60)
        print("TEST 5: Sort by TIMESTAMP (mais recentes)")
        print("="*60)
        
        url = f"{self.base_url}/api/chats/with-messages?sort_by=timestamp&order=desc&message_count=3"
        start = time.time()
        resp = self.session.get(url, timeout=TIMEOUT)
        duration = time.time() - start
        
        data = resp.json()
        self._print_results(data, duration)
        return data
    
    def test_sort_name(self) -> Dict[str, Any]:
        """Teste ordenação alfabética"""
        print("\n" + "="*60)
        print("TEST 6: Sort by NAME (A-Z)")
        print("="*60)
        
        url = f"{self.base_url}/api/chats/with-messages?sort_by=name&order=asc&page_size=15"
        start = time.time()
        resp = self.session.get(url, timeout=TIMEOUT)
        duration = time.time() - start
        
        data = resp.json()
        self._print_results(data, duration)
        return data
    
    def test_performance_large_page(self) -> Dict[str, Any]:
        """Teste de performance com página grande"""
        print("\n" + "="*60)
        print("TEST 7: Performance (50 chats, 10 msgs)")
        print("="*60)
        
        url = f"{self.base_url}/api/chats/with-messages?page_size=50&message_count=10"
        start = time.time()
        resp = self.session.get(url, timeout=TIMEOUT)
        duration = time.time() - start
        
        data = resp.json()
        print(f"\n⏱️  Tempo total: {duration:.2f}s")
        print(f"📊 Chats retornados: {len(data.get('data', []))}")
        print(f"💬 Total de mensagens: {len(data.get('data', [])) * data.get('pagination', {}).get('message_count_per_chat', 0)}")
        
        return data
    
    def _print_results(self, data: Dict[str, Any], duration: float):
        """Formatar e imprimir resultados"""
        try:
            status = data.get("status", "unknown")
            chats = data.get("data", [])
            pagination = data.get("pagination", {})
            
            print(f"\n✅ Status: {status}")
            print(f"⏱️  Tempo: {duration:.2f}s")
            print(f"\n📊 Dados Retornados:")
            print(f"   - Chats: {len(chats)}")
            print(f"   - Msgs por chat: {pagination.get('message_count_per_chat', 'N/A')}")
            
            if chats:
                print(f"\n📱 Primeiro Chat:")
                first_chat = chats[0]
                chat_info = first_chat.get("chat", {})
                msgs = first_chat.get("lastMessages", [])
                
                print(f"   Nome: {chat_info.get('name', 'Unknown')}")
                print(f"   Não lidos: {chat_info.get('unreadCount', 0)}")
                print(f"   Tipo: {'Grupo' if chat_info.get('isGroup') else 'Contato'}")
                print(f"   Mensagens carregadas: {len(msgs)}")
                
                if msgs:
                    print(f"\n💬 Última Mensagem:")
                    last_msg = msgs[-1]
                    print(f"   Corpo: {last_msg.get('body', '')[:50]}...")
                    print(f"   De mim: {last_msg.get('fromMe', False)}")
            
            print(f"\n📄 Paginação:")
            print(f"   Página: {pagination.get('page', 'N/A')}")
            print(f"   Total de chats: {pagination.get('total_chats', 'N/A')}")
            print(f"   Total de páginas: {pagination.get('total_pages', 'N/A')}")
            print(f"   Tem próxima: {pagination.get('has_next', False)}")
            
        except Exception as e:
            print(f"\n❌ Erro ao processar resposta: {e}")
            print(f"Data: {json.dumps(data, indent=2)}")

def main():
    """Executar todos os testes"""
    print("\n" + "🚀 "*30)
    print("TESTES DA API: /api/chats/with-messages")
    print("🚀 "*30)
    
    tester = ChatAPITester(BASE_URL)
    
    try:
        # Executar testes
        tester.test_default()
        tester.test_custom_message_count(10)
        tester.test_pagination(page=1, page_size=10)
        tester.test_sort_unread()
        tester.test_sort_timestamp()
        tester.test_sort_name()
        tester.test_performance_large_page()
        
        print("\n" + "="*60)
        print("✅ TODOS OS TESTES CONCLUÍDOS")
        print("="*60 + "\n")
        
    except requests.exceptions.ConnectionError:
        print(f"❌ Erro: Não foi possível conectar a {BASE_URL}")
        print("Verifique se a URL está correta e o servidor está rodando")
    except requests.exceptions.Timeout:
        print(f"❌ Erro: Timeout ao conectar a {BASE_URL}")
        print("O servidor demorou muito para responder")
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")

if __name__ == "__main__":
    main()
