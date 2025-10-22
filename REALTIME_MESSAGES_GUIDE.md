# 📨 Guia Completo: Receber Mensagens em Tempo Real do WhatsApp

## 🏗️ Arquitetura da Solução

```
┌─────────────────────────────────────────────────────────────┐
│                     WhatsApp (WAHA)                         │
└────────────────────────┬────────────────────────────────────┘
                         │ Evento (mensagem recebida)
                         │
┌────────────────────────▼────────────────────────────────────┐
│              WPP-API (FastAPI)                              │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ POST /webhook                                        │   │
│  │ ├─ Recebe eventos do WAHA                           │   │
│  │ ├─ Processa e valida mensagem                       │   │
│  │ ├─ Salva no banco de dados                          │   │
│  │ └─ Transmite via WebSocket                          │   │
│  └──────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ WebSocket /ws                                        │   │
│  │ ├─ Conexão bidirecional em tempo real               │   │
│  │ ├─ Envia mensagens para clientes                    │   │
│  │ └─ Recebe confirmações de leitura                   │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                         │
         ┌───────────────┼───────────────┐
         │               │               │
    ┌────▼────┐    ┌─────▼─────┐   ┌──▼──────┐
    │ Cliente │    │ Cliente 2  │   │ Cliente │
    │ Frontend│    │ Mobile App │   │ Backend │
    │ (React) │    │            │   │ System  │
    └─────────┘    └────────────┘   └─────────┘
```

## 🚀 Passo 1: Configurar o Webhook no WAHA

O WAHA precisa saber para onde enviar os eventos. Execute este comando:

### Option A: Via curl
```bash
curl -X POST http://localhost:3000/api/sessions/default/webhook \
  -H "X-Api-Key: YOUR_WAHA_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "http://localhost:8000/webhook",
    "events": [
      "message",
      "message.status",
      "session.status"
    ]
  }'
```

### Option B: Via Python
```python
import requests

waha_base_url = "http://localhost:3000"
wpp_api_url = "http://localhost:8000"
waha_api_key = "YOUR_WAHA_API_KEY"

webhook_config = {
    "url": f"{wpp_api_url}/webhook",
    "events": [
        "message",        # Mensagens recebidas
        "message.status", # Status de entrega
        "session.status"  # Mudanças na sessão
    ]
}

response = requests.post(
    f"{waha_base_url}/api/sessions/default/webhook",
    headers={
        "X-Api-Key": waha_api_key,
        "Content-Type": "application/json"
    },
    json=webhook_config
)

print(f"Status: {response.status_code}")
print(f"Response: {response.json()}")
```

### Em Produção (Docker Compose)
```bash
curl -X POST http://waha:3000/api/sessions/default/webhook \
  -H "X-Api-Key: YOUR_WAHA_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "http://wpp-api:8000/webhook",
    "events": ["message", "message.status", "session.status"]
  }'
```

## 🎯 Passo 2: Cliente Frontend - JavaScript/React

### Opção A: Vanilla JavaScript
```javascript
// Conectar ao WebSocket
const ws = new WebSocket('ws://localhost:8000/ws');

// Quando conectado
ws.onopen = () => {
  console.log('✅ Conectado ao servidor em tempo real');
};

// Receber mensagens em tempo real
ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('📨 Nova mensagem recebida:', data);
  
  // Tipos de eventos
  if (data.event === 'message') {
    console.log(`Mensagem de ${data.from}: ${data.body}`);
    // Atualizar UI com a mensagem
    addMessageToUI(data);
  } else if (data.event === 'message.status') {
    console.log(`Status da mensagem: ${data.status}`);
    // Atualizar status de entrega/leitura
    updateMessageStatus(data);
  } else if (data.event === 'session.status') {
    console.log(`Status da sessão: ${data.status}`);
    // Verificar se sessão está online
  }
};

// Enviar mensagem (se necessário)
function sendMessage(chatId, text) {
  ws.send(JSON.stringify({
    action: 'send_message',
    chatId: chatId,
    text: text
  }));
}

// Tratamento de erros
ws.onerror = (error) => {
  console.error('❌ Erro WebSocket:', error);
};

// Quando desconectar
ws.onclose = () => {
  console.log('❌ Desconectado do servidor');
  // Tenta reconectar a cada 3 segundos
  setTimeout(() => {
    location.reload();
  }, 3000);
};
```

### Opção B: React com Hooks
```jsx
import { useEffect, useState, useRef } from 'react';

function ChatComponent() {
  const [messages, setMessages] = useState([]);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef(null);

  useEffect(() => {
    // Conectar ao WebSocket
    const ws = new WebSocket('ws://localhost:8000/ws');

    ws.onopen = () => {
      console.log('✅ WebSocket conectado');
      setConnected(true);
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      if (data.event === 'message') {
        // Adicionar mensagem ao estado
        setMessages(prev => [...prev, {
          id: data.id,
          from: data.from,
          body: data.body,
          timestamp: data.timestamp,
          fromMe: data.fromMe
        }]);
      }
    };

    ws.onclose = () => {
      console.log('❌ WebSocket desconectado');
      setConnected(false);
    };

    wsRef.current = ws;

    // Cleanup ao desmontar
    return () => ws.close();
  }, []);

  return (
    <div className="chat-container">
      <div className={`status ${connected ? 'online' : 'offline'}`}>
        {connected ? '🟢 Online' : '🔴 Offline'}
      </div>
      
      <div className="messages">
        {messages.map(msg => (
          <div key={msg.id} className={`message ${msg.fromMe ? 'sent' : 'received'}`}>
            <p>{msg.body}</p>
            <small>{new Date(msg.timestamp * 1000).toLocaleTimeString()}</small>
          </div>
        ))}
      </div>
    </div>
  );
}

export default ChatComponent;
```

## 💻 Passo 3: Cliente Backend - Python

```python
import asyncio
import websockets
import json

async def listen_messages():
    """Conectar e receber mensagens em tempo real"""
    uri = "ws://localhost:8000/ws"
    
    async with websockets.connect(uri) as websocket:
        print("✅ Conectado ao WebSocket")
        
        try:
            while True:
                # Receber mensagem
                message = await websocket.recv()
                data = json.loads(message)
                
                # Processar evento
                if data['event'] == 'message':
                    print(f"📨 Mensagem de {data['from']}: {data['body']}")
                    # Fazer algo com a mensagem
                    await process_message(data)
                
                elif data['event'] == 'message.status':
                    print(f"📤 Status: {data['status']}")
        
        except websockets.exceptions.ConnectionClosed:
            print("❌ Conexão fechada")

async def process_message(message_data):
    """Processar mensagem recebida"""
    # Salvar em banco de dados
    # Enviar resposta automática
    # Integrar com IA/Bot
    pass

# Executar
if __name__ == "__main__":
    asyncio.run(listen_messages())
```

## 🔧 Passo 4: Estrutura do Evento Recebido no Webhook

Quando o WAHA envia uma mensagem para seu webhook, o payload é assim:

```json
{
  "event": "message",
  "session": "default",
  "chatId": "5511964974944@c.us",
  "messageId": "true_5511964974944_5511987654321_5f8c5c8a8f8c8f8a",
  "from": "5511964974944@c.us",
  "fromMe": false,
  "body": "Olá, tudo bem?",
  "timestamp": 1697184000,
  "type": "chat",
  "ack": 1,
  "hasMedia": false,
  "author": "5511964974944@c.us",
  "mediaUrl": null,
  "quote": null,
  "mentions": [],
  "location": null
}
```

## 📊 Passo 5: Estrutura de Resposta do Webhook

Seu webhook DEVE retornar:

```python
@router.post("/webhook")
async def receive_webhook(request: Request):
    data = await request.json()
    
    # Processar evento
    event_type = data.get('event')
    
    if event_type == 'message':
        # Transmitir para clientes WebSocket
        await manager.broadcast_json({
            'event': 'message',
            'from': data.get('from'),
            'body': data.get('body'),
            'timestamp': data.get('timestamp'),
            'messageId': data.get('messageId')
        })
    
    # IMPORTANTE: Retornar 200 OK para confirmar ao WAHA
    return {
        "status": "ok",
        "message": "Evento processado com sucesso"
    }
```

## 🧪 Passo 6: Testar Tudo

### Test 1: Verificar se webhook está configurado no WAHA
```bash
curl http://localhost:3000/api/sessions/default/webhook \
  -H "X-Api-Key: YOUR_WAHA_API_KEY"
```

### Test 2: Conectar ao WebSocket (em outro terminal)
```bash
# Python
python -c "
import asyncio
import websockets
import json

async def test():
    async with websockets.connect('ws://localhost:8000/ws') as ws:
        print('✅ WebSocket conectado')
        msg = await ws.recv()
        print(f'📨 Recebido: {msg}')

asyncio.run(test())
"
```

### Test 3: Enviar mensagem de teste via WhatsApp
- Abra WhatsApp
- Envie uma mensagem para o número configurado no WAHA
- Você deve ver a mensagem aparecer no WebSocket em tempo real!

### Test 4: Enviar mensagem de teste via API
```bash
curl -X POST http://localhost:8000/api/default/messages/send \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "phone": "5511987654321",
    "message": "Olá, teste de mensagem!"
  }'
```

## 📊 Monitorar Eventos em Tempo Real

Use este script para ver todos os eventos passando:

```python
import asyncio
import websockets
import json
from datetime import datetime

async def monitor():
    """Monitor todos os eventos do webhook"""
    uri = "ws://localhost:8000/ws"
    
    async with websockets.connect(uri) as ws:
        print(f"✅ Monitorando eventos (conectado às {datetime.now()})")
        print("=" * 60)
        
        while True:
            try:
                event = await ws.recv()
                data = json.loads(event)
                
                timestamp = datetime.now().strftime("%H:%M:%S")
                event_type = data.get('event', 'unknown')
                
                print(f"\n[{timestamp}] 📡 Evento: {event_type}")
                print(json.dumps(data, indent=2, ensure_ascii=False))
                print("-" * 60)
                
            except Exception as e:
                print(f"❌ Erro: {e}")
                break

if __name__ == "__main__":
    asyncio.run(monitor())
```

## 🚀 Checklist de Implementação

- [ ] Configurar webhook no WAHA
- [ ] Testar conexão webhook com curl
- [ ] Implementar cliente WebSocket no frontend
- [ ] Testar recebimento de mensagens
- [ ] Implementar tratamento de erros e reconexão
- [ ] Adicionar persistência de mensagens no banco
- [ ] Implementar notificações/alertas para novas mensagens
- [ ] Testar em ambiente de produção (HTTPS/WSS)

## 🔐 Segurança em Produção

```python
# Validar origem do webhook
from fastapi import HTTPException

@router.post("/webhook")
async def receive_webhook(request: Request):
    # Validar IP permitido
    client_ip = request.client.host
    ALLOWED_IPS = ["172.18.0.0/24"]  # IP do WAHA no Docker
    
    if not is_ip_allowed(client_ip, ALLOWED_IPS):
        raise HTTPException(status_code=403, detail="IP não autorizado")
    
    # Validar token/signature
    webhook_key = request.headers.get("X-Webhook-Key")
    if webhook_key != os.getenv("WEBHOOK_SECRET_KEY"):
        raise HTTPException(status_code=401, detail="Webhook key inválida")
    
    # Processar...
    data = await request.json()
    return {"status": "ok"}
```

## 📞 Suporte

Se tiver dúvidas:
1. Verifique os logs do WAHA: `docker logs wpp-api-waha-1`
2. Verifique os logs da API: `docker logs wpp-api-wpp-api-1`
3. Monitore eventos em tempo real com o script acima
4. Valide o JSON do webhook com `jsonlint`
