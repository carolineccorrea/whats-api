# 🗄️ NOWEB Store - Configuração para Endpoint /api/chats

## 📋 Problema Identificado

O endpoint `/api/chats` retornava erro 422 com a mensagem:
```
"Enable NOWEB store 'config.noweb.store.enabled=True' and 'config.noweb.store.full_sync=True'"
```

### Causa Raiz
Por padrão, o NOWEB engine do WAHA **não armazena** chats, contatos ou mensagens. Esses dados precisam ser explicitamente habilitados através da configuração de store.

## ✅ Solução Implementada

### 1. Configuração Automática do Store
**Arquivo modificado:** `src/services/waha_webhook_config.py`

O código agora **automaticamente habilita o NOWEB store** quando configura o webhook:

```python
payload = {
    "name": session_name,
    "config": {
        "webhooks": [webhook_config],
        "noweb": {
            "store": {
                "enabled": True,
                "fullSync": False  # 3 meses de histórico
            }
        }
    }
}
```

### 2. Configurações do Store

- **`enabled: True`** - Habilita o armazenamento de chats, contatos e mensagens
- **`fullSync: False`** - Armazena ~3 meses de histórico (suficiente para maioria dos casos)
  - `fullSync: True` armazenaria ~1 ano (max 100K mensagens por chat)

### 3. Endpoints que Dependem do Store

Com o store habilitado, estes endpoints funcionam:
- ✅ `GET /api/{session}/chats` - Lista todos os chats
- ✅ `GET /api/contacts/all` - Lista todos os contatos  
- ✅ `GET /api/{session}/chats/{chatId}/messages` - Lista mensagens do chat

## 🔄 Como Aplicar em Nova Sessão

### Opção 1: Criar Sessão com Store (Recomendado)
```bash
curl -X POST \
  -H "X-Api-Key: YOUR_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "default",
    "start": true,
    "config": {
      "noweb": {
        "store": {
          "enabled": true,
          "fullSync": false
        }
      },
      "webhooks": [{
        "url": "https://your-api.com/webhook",
        "events": ["message"]
      }]
    }
  }' \
  https://waha-dev-YOUR-PROJECT.run.app/api/sessions
```

### Opção 2: Usar Script Python
```bash
python3 force_webhook_config.py
```

## ⚠️ Importante

1. **Store deve ser habilitado ANTES de escanear QR code**
   - Não é possível habilitar store em sessão existente
   - É necessário deletar e recriar a sessão

2. **Sincronização Inicial**
   - Após escanear QR, a store leva alguns minutos para sincronizar
   - Durante sincronização, `/api/chats` pode retornar lista vazia

3. **Armazenamento**
   - Store usa SQLite (File storage) ou MongoDB
   - Localização: `.sessions/noweb/{sessionName}/store.sqlite3`

## 🧪 Validação

Testar se o endpoint está funcionando:

```bash
# Sem ordenação
curl https://your-api.com/api/chats

# Com ordenação smart
curl https://your-api.com/api/chats?sort_by=smart

# Resposta esperada:
{
  "success": true,
  "chats": [
    {
      "id": "5521990760676@s.whatsapp.net",
      "name": "Nome do Contato",
      "isGroup": false,
      "unreadCount": 0,
      ...
    }
  ]
}
```

## 📚 Documentação WAHA

- [NOWEB Store](https://waha.devlike.pro/docs/engines/noweb/#store)
- [Chats API](https://waha.devlike.pro/docs/how-to/chats/)

## 🎯 Resultado Final

✅ Endpoint `/api/chats` funcionando  
✅ Store habilitado automaticamente em novas sessões  
✅ Sincronização de 3 meses de histórico  
✅ Suporte a ordenação (smart, timestamp, unread, name, pinned)  
✅ Fallback gracioso com lista vazia em caso de erro
