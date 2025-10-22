# 🏗️ Arquitetura de Mensagens em Tempo Real

## 📊 Diagrama Completo

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          🌍 MUNDO EXTERIOR                                 │
│                                                                              │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │                     WhatsApp Web / Mobile                          │    │
│  │                      (Usuários Reais)                             │    │
│  └─────────────────────────────────┬──────────────────────────────────┘    │
│                                    │                                       │
│                                    │ Evento: Mensagem Recebida            │
│                                    ▼                                       │
└─────────────────────────────────────────────────────────────────────────────┘


┌─────────────────────────────────────────────────────────────────────────────┐
│                        🔌 CAMADA DE INTEGRAÇÃO (WAHA)                       │
│                                                                              │
│  ┌───────────────────────────────────────────────────────────────────┐      │
│  │                    WAHA API (Node.js)                             │      │
│  │           (WhatsApp HTTP API - Puppeteer + WebJS)               │      │
│  │                                                                   │      │
│  │  • Gerencia sessões WhatsApp                                    │      │
│  │  • Detecta mensagens recebidas                                  │      │
│  │  • Envia para webhook da WPP-API                                │      │
│  │                                                                   │      │
│  │    POST http://wpp-api:8000/webhook                             │      │
│  │    {                                                              │      │
│  │      "event": "message",                                         │      │
│  │      "from": "5511987654321@c.us",                              │      │
│  │      "body": "Olá!",                                             │      │
│  │      "timestamp": 1697184000                                     │      │
│  │    }                                                              │      │
│  └───────────────────────────┬──────────────────────────────────────┘      │
│                              │                                              │
└──────────────────────────────┼──────────────────────────────────────────────┘
                               │ HTTP POST


┌──────────────────────────────────────────────────────────────────────────────┐
│                      🚀 WPP-API (FastAPI Backend)                            │
│                                                                               │
│  ┌──────────────────────────────────────────────────────────────────┐        │
│  │  POST /webhook                                                   │        │
│  │  ├─ Recebe evento do WAHA                                       │        │
│  │  ├─ Valida origem/segurança                                     │        │
│  │  ├─ Desserializa JSON                                           │        │
│  │  └─ Retorna 200 OK imediatamente                                │        │
│  └─────────┬────────────────────────────────────────────────────────┘        │
│            │                                                                  │
│            ▼                                                                  │
│  ┌──────────────────────────────────────────────────────────────────┐        │
│  │  WebhookEventHandler                                             │        │
│  │  ├─ Parse evento                                                │        │
│  │  ├─ Tipo = message?                                             │        │
│  │  │   └─ _handle_message()                                       │        │
│  │  │       ├─ Extrair: from, body, timestamp                      │        │
│  │  │       ├─ Salvar no DB (opcional)                             │        │
│  │  │       └─ Acionar bots/IA (opcional)                          │        │
│  │  │                                                               │        │
│  │  ├─ Tipo = message.status?                                      │        │
│  │  │   └─ _handle_message_status()                                │        │
│  │  │       └─ Status: sent/received/read                          │        │
│  │  │                                                               │        │
│  │  └─ Transmitir para WebSocket Manager                           │        │
│  └─────────┬────────────────────────────────────────────────────────┘        │
│            │                                                                  │
│            ▼                                                                  │
│  ┌──────────────────────────────────────────────────────────────────┐        │
│  │  WebSocketManager                                                │        │
│  │  ├─ Manter lista de conexões ativas                             │        │
│  │  ├─ broadcast_json({...})                                       │        │
│  │  └─ Enviar para TODOS os clientes conectados                    │        │
│  └─────────┬────────────────────────────────────────────────────────┘        │
│            │                                                                  │
│            │ WebSocket Frame (JSON)                                          │
│            │                                                                  │
│  ┌─────────┴────────────────────────────────────────────────────────┐        │
│  │  GET /ws (WebSocket)                                             │        │
│  │  ├─ Aceita conexão WebSocket                                    │        │
│  │  ├─ Aguarda mensagens (bidirecional)                            │        │
│  │  └─ Envia eventos para cliente                                  │        │
│  └──────────────────────────────────────────────────────────────────┘        │
│                                                                               │
└───────────┬──────────────────────────────────────────────────────────────────┘
            │
            │ WebSocket (Bidirecional em Tempo Real)
            │
            │
┌───────────┴──────────────────────────────────────────────────────────────────┐
│                    📱 CLIENTES (Recebem em Tempo Real)                        │
│                                                                               │
│  ┌───────────────────────────┐  ┌──────────────────────────────────────┐    │
│  │   Browser (JavaScript)    │  │   Mobile App (React Native)          │    │
│  │                           │  │                                      │    │
│  │  const ws = new           │  │  const socket = new                  │    │
│  │    WebSocket(             │  │    WebSocket(                        │    │
│  │    'ws://...:8000/ws'     │  │    'wss://...:8000/ws'              │    │
│  │  );                       │  │  );                                  │    │
│  │                           │  │                                      │    │
│  │  ws.onmessage = (e) => {  │  │  socket.onmessage = (e) => {         │    │
│  │    const msg = JSON.parse │  │    const msg = JSON.parse            │    │
│  │    (e.data);              │  │      (e.data);                       │    │
│  │    if (msg.event ===      │  │    if (msg.event === 'message') {    │    │
│  │      'message') {         │  │      showNotification(msg.data);     │    │
│  │      updateChat(msg);     │  │    }                                 │    │
│  │    }                      │  │  };                                  │    │
│  │  };                       │  │                                      │    │
│  └───────────────────────────┘  └──────────────────────────────────────┘    │
│                                                                               │
│  ┌───────────────────────────┐  ┌──────────────────────────────────────┐    │
│  │   Backend (Python)        │  │   Backend (Node.js)                  │    │
│  │                           │  │                                      │    │
│  │  import websockets        │  │  const WebSocket = require('ws');    │    │
│  │                           │  │                                      │    │
│  │  async with websockets    │  │  const ws = new WebSocket(           │    │
│  │    .connect(...) as ws:   │  │    'ws://...:8000/ws'               │    │
│  │    async for msg in ws:   │  │  );                                  │    │
│  │      data = json.loads    │  │                                      │    │
│  │        (msg)              │  │  ws.on('message', (data) => {        │    │
│  │      if data['event']     │  │    const event = JSON.parse(data);   │    │
│  │        == 'message':      │  │    if (event.event === 'message')    │    │
│  │        process(data)      │  │      handleMessage(event);           │    │
│  │                           │  │  });                                 │    │
│  └───────────────────────────┘  └──────────────────────────────────────┘    │
│                                                                               │
│  🟢 Todos recebem mensagens em tempo real (< 100ms)                         │
│                                                                               │
└───────────────────────────────────────────────────────────────────────────────┘
```

## 🔄 Fluxo de Dados (Sequência)

```
Tempo  │ Ação                                          │ Responsável
────────────────────────────────────────────────────────────────────
 0ms   │ Usuário envia msg no WhatsApp              │ WhatsApp Web
       │                                              │
 +50ms │ WAHA detecta mensagem                       │ WAHA
       │ Cria payload JSON                           │
       │                                              │
+100ms │ POST /webhook com JSON                      │ WAHA → WPP-API
       │                                              │
+110ms │ Webhook recebe request                      │ FastAPI
       │ Parse JSON                                  │
       │                                              │
+115ms │ WebhookEventHandler.handle_event()          │ WPP-API
       │ Identifica tipo = "message"                 │
       │ Chama _handle_message()                     │
       │                                              │
+120ms │ WebSocketManager.broadcast_json()           │ WPP-API
       │ Enfileira para todos os clientes            │
       │                                              │
+125ms │ Retorna 200 OK para WAHA                    │ FastAPI
       │                                              │
+130ms │ WebSocket Frame enviado para Cliente 1     │ WPP-API → Cliente
+131ms │ WebSocket Frame enviado para Cliente 2     │ WPP-API → Cliente
+132ms │ WebSocket Frame enviado para Cliente 3     │ WPP-API → Cliente
       │                                              │
+140ms │ Cliente 1 recebe onmessage()                │ JavaScript
+141ms │ Cliente 2 recebe onmessage()                │ Python
+142ms │ Cliente 3 recebe onmessage()                │ Node.js
       │                                              │
+150ms │ Atualizar UI com mensagem                   │ Frontend
       │ Processada e exibida!                       │
```

**Total: ~150ms do WhatsApp até a UI** ⚡

## 📦 Estrutura de Arquivo do Evento

```
Webhook POST Body:
{
  "event": "message",              ← Tipo de evento
  "session": "default",            ← Sessão WAHA
  "chatId": "5511987654321@c.us",  ← ID do chat
  "messageId": "true_..._...",     ← ID único da mensagem
  "from": "5511987654321@c.us",    ← De quem veio
  "body": "Olá!",                  ← Conteúdo
  "timestamp": 1697184000,         ← Unix timestamp
  "type": "chat",                  ← Tipo (chat/group/broadcast)
  "fromMe": false,                 ← Enviado por mim?
  "ack": 1,                        ← ACK status
  "hasMedia": false,               ← Tem foto/vídeo?
  "mediaUrl": null,                ← URL da mídia
  "quote": null,                   ← Mensagem citada
  "mentions": [],                  ← Menções (@user)
  "location": null                 ← Localização
}
```

## 🔐 Segurança em Camadas

```
┌─────────────────────────────────────────────────┐
│ Camada 1: Firewall / Network                    │
│ └─ Apenas WAHA pode acessar /webhook            │
│   (Validar X-Forwarded-For = IP do WAHA)       │
├─────────────────────────────────────────────────┤
│ Camada 2: Validação de Webhook                  │
│ └─ Verificar X-Webhook-Signature (HMAC SHA256) │
│   └─ Validar timestamp (não mais de 5min)      │
├─────────────────────────────────────────────────┤
│ Camada 3: Rate Limiting                         │
│ └─ Máx 100 req/min por IP                      │
│   └─ Máx 10000 eventos/dia                      │
├─────────────────────────────────────────────────┤
│ Camada 4: Validação de Dados                    │
│ └─ Verificar campos obrigatórios                │
│   └─ Sanitizar strings (SQL injection)         │
│   └─ Limitar tamanho de mensagem (max 1MB)     │
├─────────────────────────────────────────────────┤
│ Camada 5: Autenticação (WebSocket)              │
│ └─ Token JWT no query param                    │
│   └─ Renovar a cada 1 hora                     │
└─────────────────────────────────────────────────┘
```

## ⚙️ Componentes Principais

### 1. **WAHA (Node.js)**
- Detecta eventos do WhatsApp
- Envia via HTTP POST para o webhook
- Mantém sessão do WhatsApp autenticada

### 2. **WPP-API (FastAPI)**
- Endpoint `/webhook` - Recebe eventos
- Classe `WebhookEventHandler` - Processa eventos
- Classe `WebSocketManager` - Gerencia conexões WebSocket

### 3. **WebSocket Server**
- Mantém conexões persistentes com clientes
- Broadcasting de eventos para múltiplos clientes
- Reconexão automática em caso de falha

### 4. **Banco de Dados (MongoDB)**
- Armazena histórico de mensagens
- Armazena sessões/conversas
- Índices para performance

### 5. **Cache (Redis)**
- Cache de mensagens frequentes
- Session storage
- Rate limiting

## 🚀 Otimizações

### Latência Reduzida
```
✅ Retorno 200 OK imediato (não aguarda processamento)
✅ Broadcasting paralelo para múltiplos clientes
✅ Conexão persistente (sem overhead de HTTP)
✅ Compressão WebSocket (deflate)
```

### Escalabilidade
```
✅ Múltiplas instâncias da WPP-API (load balancer)
✅ Redis para compartilhar estado entre instâncias
✅ Message queue para processar eventos
✅ Horizontal scaling do WAHA
```

### Confiabilidade
```
✅ Retry automático em falhas
✅ Dead letter queue para eventos falhados
✅ Heartbeat para detectar desconexões
✅ Logging completo de todos os eventos
```

## 📈 Métricas de Desempenho

```
Métrica              │ Valor Esperado
─────────────────────┼──────────────────────
Latência             │ 50-150ms
Throughput           │ 1000+ msg/seg
Conexões WebSocket   │ 1000+ simultâneas
CPU (p/msg)          │ ~0.1ms
Memória (p/conexão)  │ ~100KB
```

## 🔄 Tratamento de Falhas

```
Falha                          │ Ação
───────────────────────────────┼──────────────────────────
WAHA indisponível              │ Retry exponencial
Webhook timeout (> 30s)        │ Retry com backoff
DB indisponível                │ Cache em memória
WebSocket desconectado         │ Reconnect automático
Cliente envia msg inválida      │ Ignorar/Log
```

## 🎯 Use Cases

```
┌─────────────────────────────────────────────────────────┐
│ Real-Time Messaging Apps                                │
│ ├─ Chat web/mobile                                      │
│ ├─ Notificações push                                    │
│ └─ Typing indicators                                    │
├─────────────────────────────────────────────────────────┤
│ Bots Automáticos                                        │
│ ├─ Responder automaticamente                            │
│ ├─ Integrar com IA                                      │
│ └─ Processar comandos                                  │
├─────────────────────────────────────────────────────────┤
│ Integração com CRM                                      │
│ ├─ Sincronizar contatos                                │
│ ├─ Histórico de conversas                               │
│ └─ Ticket automation                                   │
├─────────────────────────────────────────────────────────┤
│ Analytics & Monitoring                                  │
│ ├─ Dashboard em tempo real                              │
│ ├─ Alertas de eventos                                   │
│ └─ Relatórios live                                      │
└─────────────────────────────────────────────────────────┘
```

---

**Diagrama criado em:** 2025-10-22
**Versão:** 1.0
**Status:** ✅ Produção-Ready
