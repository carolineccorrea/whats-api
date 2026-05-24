# WPP API — API Specification (OpenAPI-style)

> **Versão**: 2.2.0  
> **Base URL**: `http://localhost:8000/api`  
> **Última revisão**: 2026-05-23  

---

## Autenticação

### Opção 1 — JWT Bearer
```
Authorization: Bearer <token>
```
Token obtido via `POST /api/auth/login`.

### Opção 2 — API Key (machine-to-machine)
```
X-API-Key: <api_key>
```

---

## Convenções

- Todas as datas estão em **UTC ISO-8601**: `2026-05-23T10:00:00Z`
- `chatId` aceita: `"5521999"`, `"5521999@c.us"`, `"5521999@g.us"`, `"5521999@s.whatsapp.net"` — todos normalizados para `@c.us`
- Erros seguem o schema: `{"error": "NomeDoErro", "message": "descrição", "details": {}}`
- Parâmetros de query são opcionais salvo indicação

---

## 1. Health & Status

### `GET /health`
Verifica o status da API e dependências.

**Resposta 200**:
```json
{
  "status": "healthy",
  "timestamp": "2026-05-23T10:00:00Z",
  "services": {
    "waha": "ok",
    "mongodb": "ok",
    "redis": "ok"
  }
}
```

---

## 2. Autenticação

### `POST /auth/login`
Autentica um usuário e retorna JWT.

**Request**:
```json
{ "username": "admin", "password": "senha123" }
```

**Resposta 200**:
```json
{
  "access_token": "<jwt>",
  "token_type": "bearer",
  "expires_in": 86400
}
```

**Erros**:
- `401` — credenciais inválidas
- `422` — campos obrigatórios ausentes

---

### `POST /auth/register`
Cria novo usuário.

**Request**:
```json
{ "username": "admin", "password": "senha123", "email": "user@example.com" }
```

**Resposta 201**:
```json
{ "id": "abc123", "username": "admin", "created_at": "2026-05-23T10:00:00Z" }
```

---

## 3. Sessões

### `GET /{session}/status`
Retorna o status atual de uma sessão WAHA.

**Parâmetros de path**:
- `session`: nome da sessão (ex: `"default"`)

**Resposta 200**:
```json
{
  "id": "default",
  "status": "WORKING",
  "connected": true,
  "timestamp": "2026-05-23T10:00:00Z"
}
```

**Status possíveis**: `STARTING`, `SCAN_QR_CODE`, `WORKING`, `STOPPED`, `FAILED`

---

### `POST /sessions/start`
Inicia uma sessão com configuração de webhook.

**Request**:
```json
{
  "session_id": "default",
  "webhook_url": "https://seu-ngrok.ngrok-free.app/api/webhook"
}
```

**Resposta 201**:
```json
{
  "session_id": "default",
  "status": "STARTING",
  "qr_code": null
}
```

---

## 4. Mensagens

### `GET /{session}/messages/{phone_number}`
Busca mensagens de um chat.

**Parâmetros de path**:
- `session`: nome da sessão
- `phone_number`: número com ou sem `@c.us`

**Query params**:
- `limit`: int, 1–500 (padrão: `100`)

**Resposta 200**:
```json
{
  "messages": [
    {
      "id": "msg_abc",
      "chatId": "5521999@c.us",
      "from": "5521999@c.us",
      "fromMe": false,
      "body": "Olá!",
      "timestamp": 1716458400,
      "type": "chat",
      "hasMedia": false
    }
  ],
  "count": 1
}
```

**Erros**:
- `400` — formato de `phone_number` inválido
- `404` — sessão não encontrada
- `502` — WAHA indisponível

---

### `POST /sendText`
Envia mensagem de texto.

**Request**:
```json
{
  "session": "default",
  "chatId": "5521999@c.us",
  "text": "Olá, tudo bem?"
}
```

**Resposta 200**:
```json
{ "id": "msg_xyz", "timestamp": 1716458400, "status": "sent" }
```

**Validações**:
- `text` não pode ser vazio ou exceder 4096 caracteres
- `chatId` deve ser normalizável

---

### `POST /sendImage`
Envia imagem via URL.

**Request**:
```json
{
  "session": "default",
  "chatId": "5521999@c.us",
  "file": { "url": "https://example.com/image.jpg" },
  "caption": "Legenda opcional"
}
```

---

### `POST /sendFile`
Envia arquivo via URL.

**Request**:
```json
{
  "session": "default",
  "chatId": "5521999@c.us",
  "file": { "url": "https://example.com/doc.pdf" },
  "caption": "Documento"
}
```

---

### `POST /sendVoice`
Envia mensagem de áudio.

**Request**:
```json
{
  "session": "default",
  "chatId": "5521999@c.us",
  "file": { "url": "https://example.com/audio.ogg" }
}
```

---

### `POST /sendVideo`
Envia vídeo.

**Request**:
```json
{
  "session": "default",
  "chatId": "5521999@c.us",
  "file": { "url": "https://example.com/video.mp4" },
  "caption": "Vídeo"
}
```

---

### `POST /sendLocation`
Envia localização.

**Request**:
```json
{
  "session": "default",
  "chatId": "5521999@c.us",
  "latitude": -22.9068,
  "longitude": -43.1729,
  "title": "Rio de Janeiro"
}
```

---

### `POST /sendButtons`
Envia mensagem com botões interativos (máximo 3).

**Request**:
```json
{
  "session": "default",
  "chatId": "5521999@c.us",
  "body": "Escolha uma opção:",
  "buttons": [
    { "id": "btn1", "body": "Opção 1" },
    { "id": "btn2", "body": "Opção 2" }
  ]
}
```

**Erros**:
- `400` — mais de 3 botões

---

## 5. Chats

### `GET /chats`
Lista chats da sessão padrão (`default`).

**Resposta 200**:
```json
{
  "chats": [
    { "id": "5521999@c.us", "name": "João", "is_group": false }
  ],
  "count": 1,
  "session": "default"
}
```

---

### `GET /{session}/chats`
Lista chats de uma sessão específica.

**Query params**:
- `limit`: int (padrão: `100`)

---

### `GET /{session}/chats/pictures`
Retorna fotos de perfil de todos os chats (batch).

**Resposta 200**:
```json
{
  "pictures": {
    "5521999@c.us": "https://waha.../picture.jpg",
    "5522888@c.us": null
  }
}
```

---

### `GET /{session}/chats/{chat_id}/picture`
Retorna foto de perfil de um chat específico.

**Resposta 200**:
```json
{ "chat_id": "5521999@c.us", "picture_url": "https://..." }
```

**Resposta 200** (sem foto):
```json
{ "chat_id": "5521999@c.us", "picture_url": null }
```

---

## 6. Contatos

### `GET /{session}/contacts/{contact_id}/history`
Retorna histórico de mensagens de um contato.

**Query params**:
- `limit`: int (padrão: `50`)

---

### `POST /{session}/contacts/data`
Retorna dados de múltiplos contatos.

**Request**:
```json
{ "contact_ids": ["5521999@c.us", "5522888@c.us"] }
```

---

## 7. Webhook

### `POST /webhook`
Recebe eventos do WAHA. **Endpoint público** (não requer auth JWT).

**Request** (payload WAHA padrão):
```json
{
  "id": "evt_123",
  "timestamp": 1716458400000,
  "event": "message",
  "session": "default",
  "me": { "id": "5521990@c.us", "pushName": "Meu Nome" },
  "payload": {
    "id": "msg_456",
    "timestamp": 1716458400,
    "from": "5521999@c.us",
    "fromMe": false,
    "to": "5521990@c.us",
    "body": "Olá!",
    "hasMedia": false,
    "type": "chat"
  },
  "engine": "WEBJS"
}
```

**Resposta 200**:
```json
{ "status": "ok", "message": "Evento recebido" }
```

**Comportamento**: retorna 200 imediatamente; processamento acontece em background.

**Eventos aceitos**:

| Evento | Descrição |
|---|---|
| `message` | Nova mensagem recebida |
| `message.status` | Atualização de status de entrega/leitura |
| `session.status` | Mudança no status da sessão |
| `group.join` | Entrada em grupo |
| `group.leave` | Saída de grupo |

---

### `GET /webhook-status`
Debug: retorna contagem de eventos em cache.

**Resposta 200**:
```json
{ "webhook_cache_size": 5, "total_available": 5 }
```

---

## 8. Cache

### `GET /cache/health`
Status de saúde do cache.

**Resposta 200**:
```json
{ "status": "healthy", "type": "redis", "connected": true }
```

---

### `GET /cache/stats`
Estatísticas de uso do cache.

**Resposta 200**:
```json
{
  "hits": 1234,
  "misses": 56,
  "keys": 89,
  "memory_mb": 2.3
}
```

---

## 9. WebSocket

### `WS /ws`
Conexão WebSocket para eventos em tempo real.

**URL**: `ws://localhost:8000/api/ws?client_id=dashboard_1`

**Query params**:
- `client_id`: string opcional, identificador do cliente

**Payload recebido** (idêntico ao evento webhook):
```json
{
  "event": "message",
  "session": "default",
  "payload": { "from": "5521999@c.us", "body": "Olá!" }
}
```

---

## 10. Códigos de Erro Padrão

| Código | Significado |
|---|---|
| `400` | Requisição inválida (validação) |
| `401` | Não autenticado |
| `403` | Sem permissão |
| `404` | Recurso não encontrado |
| `422` | Erro de validação Pydantic |
| `500` | Erro interno do servidor |
| `502` | WAHA retornou erro / indisponível |
| `504` | Timeout na comunicação com WAHA |

**Schema de erro**:
```json
{
  "error": "WAHAConnectionError",
  "message": "Não foi possível conectar ao WAHA",
  "details": { "url": "http://localhost:3000", "attempt": 5 }
}
```
