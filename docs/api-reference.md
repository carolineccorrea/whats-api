# API Reference

## Visão Geral

API REST para gerenciamento de sessões WhatsApp com suporte a webhooks e WebSocket.

**Base URL**: `http://localhost:8000/api`

## Autenticação

A API usa JWT Bearer tokens para autenticação.

```bash
Authorization: Bearer <token>
```

## Endpoints

### Health Check

#### GET `/health`
Verifica status da API e dependências.

**Response**:
```json
{
  "status": "healthy",
  "timestamp": "2026-02-07T10:00:00Z",
  "services": {
    "waha": "ok",
    "mongodb": "ok",
    "redis": "ok"
  }
}
```

---

### Sessões

#### POST `/sessions/start`
Inicia uma nova sessão WhatsApp.

**Request**:
```json
{
  "session_id": "default",
  "webhook_url": "https://your-webhook.com/webhook"
}
```

**Response** `201`:
```json
{
  "session_id": "default",
  "status": "STARTING",
  "qr_code": "data:image/png;base64,..."
}
```

#### GET `/sessions/{session_id}/qr`
Obtém QR code para autenticação.

**Response** `200`:
```json
{
  "qr_code": "data:image/png;base64,..."
}
```

#### GET `/sessions/{session_id}/status`
Verifica status da sessão.

**Response** `200`:
```json
{
  "session_id": "default",
  "status": "WORKING",
  "authenticated": true
}
```

#### DELETE `/sessions/{session_id}`
Encerra uma sessão.

**Response** `204`: No content

---

### Chats

#### GET `/chats`
Lista todos os chats da sessão padrão.

**Query Parameters**:
- `limit` (int): Limite de resultados (padrão: 100)
- `offset` (int): Offset para paginação (padrão: 0)
- `session_id` (str): ID da sessão (padrão: "default")

**Response** `200`:
```json
[
  {
    "id": "5511999999999@c.us",
    "name": "João Silva",
    "timestamp": 1707300000,
    "unreadCount": 2,
    "lastMessage": {
      "body": "Olá!",
      "timestamp": 1707300000,
      "fromMe": false
    }
  }
]
```

#### GET `/chats/{chat_id}/messages`
Busca mensagens de um chat específico.

**Query Parameters**:
- `limit` (int): Limite de mensagens (padrão: 50)
- `offset` (int): Offset para paginação (padrão: 0)

**Response** `200`:
```json
{
  "chat_id": "5511999999999@c.us",
  "messages": [
    {
      "id": "msg_123",
      "body": "Olá!",
      "timestamp": 1707300000,
      "fromMe": false,
      "type": "text"
    }
  ],
  "total": 150
}
```

---

### Mensagens

#### POST `/messages/send`
Envia uma mensagem de texto.

**Request**:
```json
{
  "session_id": "default",
  "chat_id": "5511999999999@c.us",
  "text": "Olá! Como posso ajudar?"
}
```

**Response** `201`:
```json
{
  "message_id": "msg_456",
  "status": "sent",
  "timestamp": 1707300100
}
```

---

### Contatos

#### GET `/contacts`
Lista todos os contatos.

**Query Parameters**:
- `limit` (int): Limite de resultados (padrão: 100)
- `offset` (int): Offset para paginação (padrão: 0)

**Response** `200`:
```json
[
  {
    "id": "5511999999999@c.us",
    "name": "João Silva",
    "phone": "+55 11 99999-9999",
    "isGroup": false
  }
]
```

---

### WebSocket

#### WS `/api/ws`
Conecta-se para receber eventos em tempo real **repassados pelo broker** após o processamento do webhook WAHA (payload alinhado ao que a WAHA envia em `POST /webhook`).

**Query Parameters**:
- `client_id` (str, opcional): Identificador do cliente (apenas metadado local; não confundir com o WebSocket nativo da WAHA em `ws://<waha-host>:3000/ws`).

**Eventos Recebidos** (exemplo):

```json
{
  "event": "message",
  "session": "default",
  "payload": {
    "id": "msg_789",
    "body": "Nova mensagem",
    "from": "5511999999999@c.us",
    "timestamp": 1707300200
  }
}
```

**Tipos de Eventos** (conforme configuración WAHA / webhook):
- `message`: Nova mensagem
- `message.status`: Estado de entrega/leitura
- `session.status`: Estado da sessão
- Outros eventos repassados transparentemente

---

## Webhooks

A API envia eventos via webhook para a URL configurada na sessão.

**Formato do Webhook**:
```json
{
  "event": "message",
  "session": "default",
  "payload": {
    "id": "msg_123",
    "body": "Mensagem recebida",
    "from": "5511999999999@c.us",
    "timestamp": 1707300000
  }
}
```

**Autenticação**:
- Header `X-Webhook-Secret`: Secret configurado

---

## Códigos de Status HTTP

- `200 OK`: Requisição bem-sucedida
- `201 Created`: Recurso criado
- `204 No Content`: Sucesso sem retorno
- `400 Bad Request`: Erro de validação
- `401 Unauthorized`: Não autenticado
- `403 Forbidden`: Sem permissão
- `404 Not Found`: Recurso não encontrado
- `500 Internal Server Error`: Erro no servidor

## Rate Limiting

- Limite padrão: 100 requisições por minuto
- Headers de resposta:
  - `X-RateLimit-Limit`: Limite total
  - `X-RateLimit-Remaining`: Requisições restantes
  - `X-RateLimit-Reset`: Timestamp do reset
