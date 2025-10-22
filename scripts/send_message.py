#!/usr/bin/env python3
"""
Script para testar envio de mensagens via API.
Use este para testar junto com listen_messages.py
"""

import asyncio
import httpx
import json
from datetime import datetime

async def send_message(
    phone: str,
    message: str,
    base_url: str = "http://localhost:8000",
    token: str = None
):
    """Envia uma mensagem via API"""
    
    try:
        headers = {
            "Content-Type": "application/json"
        }
        
        if token:
            headers["Authorization"] = f"Bearer {token}"
        
        # Certificar que o número não tem @ ou formatação indevida
        if "@" in phone:
            phone = phone.split("@")[0]
        
        # Remover caracteres especiais
        phone = phone.replace("-", "").replace(" ", "")
        
        payload = {
            "phone": phone,
            "message": message
        }
        
        url = f"{base_url}/api/default/messages/send"
        
        print(f"\n📤 Enviando mensagem...")
        print(f"   Para: {phone}")
        print(f"   Mensagem: {message}")
        print(f"   URL: {url}")
        
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(url, json=payload, headers=headers)
            
            print(f"\n   Status: {response.status_code}")
            
            if response.status_code in [200, 201]:
                result = response.json()
                print(f"   ✅ Sucesso!")
                print(f"   Resposta: {json.dumps(result, indent=2, ensure_ascii=False)}")
                return True
            else:
                print(f"   ❌ Erro!")
                print(f"   Resposta: {response.text}")
                return False
                
    except Exception as e:
        print(f"   ❌ Erro: {str(e)}")
        return False

async def interactive_mode():
    """Modo interativo para enviar mensagens"""
    print("\n" + "="*60)
    print("💬 Enviador de Mensagens WhatsApp")
    print("="*60)
    
    print("\nDica: Execute listen_messages.py em outro terminal para")
    print("      monitorar as mensagens em tempo real!")
    print("\nExemplos de telefone:")
    print("  - 5511987654321 (número individual)")
    print("  - 120363456789-1234567890@g.us (grupo)")
    print("  - sair (para encerrar)")
    
    while True:
        try:
            print("\n" + "-"*60)
            phone = input("\n📞 Telefone/ID do chat: ").strip()
            
            if phone.lower() == "sair":
                print("👋 Até logo!")
                break
            
            if not phone:
                print("⚠️  Telefone inválido!")
                continue
            
            message = input("💬 Mensagem: ").strip()
            
            if not message:
                print("⚠️  Mensagem vazia!")
                continue
            
            success = await send_message(phone, message)
            
            if success:
                print(f"\n✅ Mensagem enviada com sucesso!")
                print(f"   Verifique a saída no listen_messages.py")
            else:
                print(f"\n❌ Falha ao enviar mensagem")
                
        except KeyboardInterrupt:
            print("\n\n👋 Até logo!")
            break
        except Exception as e:
            print(f"❌ Erro: {str(e)}")

async def batch_send_mode():
    """Modo para enviar múltiplas mensagens"""
    print("\n" + "="*60)
    print("📨 Envio em Lote")
    print("="*60)
    
    messages_to_send = [
        ("5511987654321", "Olá! Teste 1"),
        ("5511987654321", "Olá! Teste 2"),
        ("5511987654321", "Olá! Teste 3"),
    ]
    
    print(f"\n📤 Enviando {len(messages_to_send)} mensagens...\n")
    
    for i, (phone, message) in enumerate(messages_to_send, 1):
        print(f"[{i}/{len(messages_to_send)}] ", end="")
        await send_message(phone, message)
        await asyncio.sleep(1)  # Aguardar 1s entre mensagens
    
    print(f"\n✅ Todas as mensagens foram enviadas!")

async def main():
    """Menu principal"""
    print("\n" + "="*60)
    print("🚀 Testador de Mensagens")
    print("="*60)
    
    print("\nOpções:")
    print("1. Modo interativo (enviar mensagens manualmente)")
    print("2. Modo em lote (enviar exemplos de teste)")
    print("0. Sair")
    
    choice = input("\nEscolha uma opção: ").strip()
    
    if choice == "1":
        await interactive_mode()
    elif choice == "2":
        await batch_send_mode()
    elif choice == "0":
        print("👋 Até logo!")
    else:
        print("❌ Opção inválida!")

if __name__ == "__main__":
    print("\n💡 Dica: Use com listen_messages.py para monitorar mensagens em tempo real!")
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n👋 Até logo!")
    except Exception as e:
        print(f"❌ Erro: {str(e)}")
