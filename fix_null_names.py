#!/usr/bin/env python3
"""
Script para corrigir contatos com name: null no MongoDB
Substitui nomes null pelo ID do contato
"""
import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

# Carregar variáveis de ambiente
load_dotenv()

async def fix_null_names():
    """Corrige contatos com name: null usando ID como fallback"""

    # Conectar ao MongoDB
    mongo_url = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
    client = AsyncIOMotorClient(mongo_url)
    db = client["database_chatbot"]

    # Coleção de contatos
    contacts_collection = db["whatsapp_contacts"]

    print("🔍 Procurando contatos com name: null...")

    # Encontrar documentos com name: null
    cursor = contacts_collection.find({"contacts.name": None})

    updated_count = 0
    async for doc in cursor:
        company_id = doc.get("company_id")
        session = doc.get("session", "default")

        print(f"📝 Corrigindo empresa: {company_id}, sessão: {session}")

        # Atualizar cada contato com name: null
        contacts = doc.get("contacts", [])
        updated_contacts = []

        for contact in contacts:
            if contact.get("name") is None:
                # Usar ID como fallback
                contact["name"] = contact.get("id", "Unknown")
                updated_count += 1
                print(f"  ✅ Corrigido: {contact['id']} -> {contact['name']}")

            updated_contacts.append(contact)

        # Salvar documento atualizado
        await contacts_collection.update_one(
            {"_id": doc["_id"]},
            {"$set": {"contacts": updated_contacts}}
        )

    print(f"🎉 Correção concluída! {updated_count} contatos atualizados.")
    client.close()

if __name__ == "__main__":
    asyncio.run(fix_null_names())