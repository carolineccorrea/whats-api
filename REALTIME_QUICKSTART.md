# 🚀 Guia Rápido: Receber Mensagens em Tempo Real

## ⚡ TL;DR (Resumo Executivo)

1. **Configure o webhook no WAHA:**
   ```bash
   python scripts/setup_webhook.py
   ```

2. **Em um terminal, escute as mensagens:**
   ```bash
   python scripts/listen_messages.py
   ```

3. **Em outro terminal, envie testes:**
   ```bash
   python scripts/send_message.py
   ```

4. **Ou conecte um cliente JavaScript:**
   ```javascript
   const ws = new WebSocket('ws://localhost:8000/ws');
   ws.onmessage = (e) => console.log(JSON.parse(e.data));
   ```

---

## 📊 Fluxo Completo

```
WhatsApp (WAHA)
    ↓
POST /webhook
    ↓
WebhookEventHandler
    ├─ Valida evento
    ├─ Processa dados
    └─ Transmite via WebSocket
    ↓
WebSocket /ws
    ↓
┌─────────────────────────────┐
│  Cliente 1 (JavaScript)     │
│  Cliente 2 (Python)         │
│  Cliente 3 (React App)      │
└─────────────────────────────┘
```

---

## 🎬 Passo a Passo Detalhado

### Passo 1: Iniciar Docker Compose
```bash
docker-compose up -d
```

Aguarde os serviços ficarem prontos (especialmente o WAHA que demora mais).

### Passo 2: Configurar Webhook
```bash
python scripts/setup_webhook.py
```

O script irá:
- ✅ Detectar se está em Docker
- ✅ Aguardar serviços ficarem prontos
- ✅ Configurar o webhook no WAHA
- ✅ Testar a conexão

**Output esperado:**
```
✅ Webhook configurado com sucesso!
✅ Webhook respondeu corretamente!
✨ Configuração Completa!
```

### Passo 3: Monitorar Mensagens em Tempo Real
```bash
python scripts/listen_messages.py
```

O script irá:
- 🔌 Conectar ao WebSocket
- 📡 Aguardar mensagens
- 📨 Exibir cada mensagem conforme chega

**Output esperado:**
```
📡 Aguardando mensagens em tempo real...
============================================================

📨 RECEBIDA
   ├─ De: 5511987654321
   ├─ Hora: 15:30:45
   ├─ ID: true_5511987654321_...
   └─ Mensagem: Olá, tudo bem?
------------------------------------------------------------
```

### Passo 4: Testar Enviando Mensagens
Em um novo terminal:
```bash
python scripts/send_message.py
```

Opções:
- **1**: Modo interativo (digitar uma por uma)
- **2**: Modo em lote (enviar 3 mensagens de teste)

---

## 🧪 Testes Práticos

### Test 1: Via Script Python
```bash
# Terminal 1: Monitorar
python scripts/listen_messages.py

# Terminal 2: Enviar
python scripts/send_message.py
# Escolha opção 2 para modo em lote
```

**Resultado esperado:** As mensagens enviadas aparecem no Terminal 1 em tempo real ✅

### Test 2: Via JavaScript
```javascript
// Abra o DevTools do navegador e execute:
const ws = new WebSocket('ws://localhost:8000/ws');

ws.onopen = () => console.log('✅ Conectado');

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  if (data.data?.event === 'message') {
    console.log('📨 Nova mensagem:', data.data.body);
  }
};

ws.onerror = (e) => console.error('❌ Erro:', e);
```

### Test 3: Via WhatsApp Real
1. Envie uma mensagem de verdade para o número configurado no WAHA
2. Veja a mensagem aparecer em tempo real em `listen_messages.py` ✅

### Test 4: Via cURL
```bash
# Verificar webhook config
curl -H "X-Api-Key: YOUR_KEY" \
  http://localhost:3000/api/sessions/default/webhook

# Enviar evento de teste
curl -X POST http://localhost:8000/webhook \
  -H "Content-Type: application/json" \
  -d '{
    "event": "message",
    "session": "default",
    "chatId": "5511987654321@c.us",
    "from": "5511987654321@c.us",
    "body": "Teste via curl",
    "timestamp": 1697184000,
    "fromMe": false
  }'
```

---

## 🏗️ Estrutura de Dados

### Evento Recebido do WAHA
```json
{
  "event": "message",
  "session": "default",
  "chatId": "5511987654321@c.us",
  "messageId": "true_5511987654321_5511987654321_5f8c5c8a8f8c8f8a",
  "from": "5511987654321@c.us",
  "fromMe": false,
  "body": "Olá, tudo bem?",
  "timestamp": 1697184000,
  "type": "chat",
  "ack": 1,
  "hasMedia": false
}
```

### Dados Transmitidos via WebSocket
```json
{
  "event": "message",
  "session": "default",
  "data": {
    "event": "message",
    "session": "default",
    "chatId": "5511987654321@c.us",
    "from": "5511987654321@c.us",
    "body": "Olá, tudo bem?",
    "timestamp": 1697184000,
    "fromMe": false
  },
  "timestamp": "2025-10-22T15:30:45.123456"
}
```

---

## 🔍 Troubleshooting

### ❌ Problema: "Conexão recusada"
```
❌ Erro: Não conseguiu conectar a ws://localhost:8000/ws
```
**Solução:**
- Verifique se os containers estão rodando: `docker-compose ps`
- Reinicie os containers: `docker-compose restart`

### ❌ Problema: Webhook não está configurado
```
⚠️ Webhook pode não estar pronto. Continuando mesmo assim...
```
**Solução:**
- Execute o setup novamente: `python scripts/setup_webhook.py`
- Verifique se o WAHA está pronto: `curl http://localhost:3000/api/sessions/default -H "X-Api-Key: YOUR_KEY"`

### ❌ Problema: Mensagens não chegam
**Checklist:**
1. Webhook está configurado? Rode `setup_webhook.py` novamente
2. Cliente WebSocket está conectado? Rode `listen_messages.py`
3. WAHA está autenticado? Verifique logs: `docker logs wpp-api-waha-1`
4. Firewall bloqueando? Tente localhost ao invés de seu IP

### ❌ Problema: Erro "Not authenticated"
```
"detail": "Not authenticated"
```
**Solução:**
- O endpoint `/api/default/messages/send` requer token JWT
- Faça login primeiro via `/api/auth/login`
- Ou use `Authorization: Bearer TOKEN` no header

### ✅ Debug: Ver logs do WAHA
```bash
docker logs wpp-api-waha-1 --follow
```

### ✅ Debug: Ver logs da API
```bash
docker logs wpp-api-wpp-api-1 --follow
```

### ✅ Debug: Monitorar tráfego de rede
```bash
# Ver requisições HTTP
docker exec wpp-api-wpp-api-1 tail -f /var/log/access.log

# Ver WebSocket connections
python -m http.server 8001 &
curl http://localhost:8000/ws
```

---

## 📱 Integrações Suportadas

### Frontend - React
```jsx
import { useEffect, useState } from 'react';

export function ChatApp() {
  const [messages, setMessages] = useState([]);

  useEffect(() => {
    const ws = new WebSocket('ws://localhost:8000/ws');
    
    ws.onmessage = (e) => {
      const data = JSON.parse(e.data);
      if (data.data?.event === 'message') {
        setMessages(m => [...m, data.data]);
      }
    };

    return () => ws.close();
  }, []);

  return (
    <div>
      {messages.map(m => (
        <p key={m.messageId}>{m.from}: {m.body}</p>
      ))}
    </div>
  );
}
```

### Backend - FastAPI
```python
from fastapi import WebSocket

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    async for data in websocket.iter_json():
        if data.get("event") == "message":
            # Processar mensagem
            print(f"Mensagem recebida: {data}")
```

### Backend - Node.js Express
```javascript
const WebSocket = require('ws');

const ws = new WebSocket('ws://localhost:8000/ws');

ws.on('message', (data) => {
  const event = JSON.parse(data);
  if (event.event === 'message') {
    console.log('📨 Mensagem:', event.data.body);
  }
});
```

---

## 🎯 Próximos Passos

1. **Implementar bot automático:**
   - Processar mensagens automaticamente
   - Responder com IA/NLP
   - Integrar com banco de dados

2. **Dashboard em tempo real:**
   - Mostrar chats ativos
   - Exibir contadores de mensagens
   - Notificações visuais

3. **Integração com CRM:**
   - Sincronizar contatos
   - Histórico de conversas
   - Tags e categorias

4. **Escalabilidade:**
   - Redis para múltiplas instâncias
   - Message queue (RabbitMQ/Kafka)
   - Horizontal scaling

---

## 📚 Documentação Relacionada

- [REALTIME_MESSAGES_GUIDE.md](./REALTIME_MESSAGES_GUIDE.md) - Guia detalhado com exemplos
- [README.md](./README.md) - Documentação geral do projeto
- API Docs: http://localhost:8000/docs

---

## ✨ Pronto!

Você está pronto para receber mensagens em tempo real! 🎉

**Dúvidas?** Verifique:
- Logs dos containers
- Configuração do webhook
- Exemplo de teste no `REALTIME_MESSAGES_GUIDE.md`
