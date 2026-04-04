# 🚀 WPP API - WhatsApp Proxy com Webhook

API REST poderosa para WhatsApp com suporte a **webhooks em tempo real**, **caching inteligente** e **múltiplas sessões**.

## 📋 Índice

- [Início Rápido](#início-rápido)
- [Configuração](#configuração)
- [Uso](#uso)
- [Endpoints](#endpoints)
- [Webhook](#webhook)
- [Troubleshooting](#troubleshooting)

## 📚 Documentação

- [Arquitetura do Sistema](docs/architecture.md)
- [Guia de Desenvolvimento](docs/development-guide.md)
- [Referência da API](docs/api-reference.md)
- [Guia de Segurança](docs/security-guide.md)

---

## 🚀 Início Rápido

### 1. Pré-requisitos

- Docker e Docker Compose
- NGROK (para webhooks externos)
- Python 3.11+ (opcional, para scripts locais)

### 2. Iniciar os Containers

```bash
# Iniciar todos os serviços
docker-compose up -d

# Verificar status
docker ps --format "table {{.Names}}\t{{.Status}}"
```

### 3. Acessar o QR Code

```
http://localhost:3000/api/screenshot
```

Escaneie com seu WhatsApp mobile para autenticar.

## 📡 WebSocket Tempo Real

Conecte-se para receber eventos em tempo real (mensagens, status, etc.).

- **URL:** `ws://localhost:8000/api/ws` (rota montada com prefixo `/api`)
- **Query Params (opcional):** `?client_id=seu_id`

### Exemplo de código (JavaScript):

```javascript
const ws = new WebSocket('ws://localhost:8000/api/ws?client_id=dashboard_1');

ws.onopen = () => {
    console.log('Conectado ao WebSocket!');
};

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log('Evento recebido:', data);
    
    if (data.event === 'message') {
        console.log('Nova mensagem:', data.payload.body);
    }
};

ws.onclose = () => {
    console.log('Desconectado');
};
```

---

## 🔧 Configuração

### Variáveis de Ambiente (`.env`)

```ini
# WAHA Configuration
WAHA_BASE_URL=http://localhost:3000
WAHA_API_KEY=f1415a892fd9406053d34a62424d0e6da189f3e0aab95a27c28b704fb60e1682d423b93e3cd1e3cf804c732226854069f06e14e774a4bcdbe3dfe93e0c0f0297

# NGROK Configuration
NGROK_PUBLIC_URL=https://2ac6c49b24e5.ngrok-free.app
WEBHOOK_PATH=/webhook
WEBHOOK_URL=https://2ac6c49b24e5.ngrok-free.app/webhook

# Broker (FastAPI)
BROKER_PORT=8000
BROKER_HOST=0.0.0.0

# Database
MONGODB_URI=mongodb+srv://...
MONGODB_DATABASE=database_chatbot

# JWT
JWT_SECRET_KEY=your-super-secret-jwt-key-change-this-in-production-min-32-chars
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=1440

# Cache
REDIS_URL=redis://localhost:6379
```

### Docker Compose

Principais serviços:

- **WAHA** (Port 3000) - WhatsApp HTTP API
- **FastAPI** (Port 8000) - Broker/Proxy API
- **Redis** (Port 6379) - Cache

```yaml
# docker-compose.yml - Webhooks globais (WAHA)
environment:
  - WHATSAPP_HOOK_URL=https://2ac6c49b24e5.ngrok-free.app/webhook
  - WHATSAPP_HOOK_EVENTS=message,message.any
  - WHATSAPP_HOOK_RETRIES_POLICY=exponential
  - WHATSAPP_HOOK_RETRIES_ATTEMPTS=15
  - WHATSAPP_HOOK_RETRIES_DELAY_SECONDS=2
```

### NGROK Tunnel

```bash
# Iniciar tunnel para port 8000
ngrok http 8000

# Copiar URL pública (ex: https://2ac6c49b24e5.ngrok-free.app)
# Atualizar em .env: NGROK_PUBLIC_URL=...
# Reiniciar containers: docker-compose restart waha
```

---

## 📱 Uso

### Autenticação WhatsApp

1. **Obter QR Code**
   ```
   GET http://localhost:3000/api/screenshot
   ```

2. **Escanear com WhatsApp**
   - Abrir link acima no navegador
   - Escanear com câmera do celular
   - Confirmar autenticação

3. **Verificar Status**
   ```bash
   curl -H "X-API-Key: f1415a..." http://localhost:3000/api/sessions/default
   # Procurar por: "status":"WORKING", "engine":{"state":"CONNECTED"}
   ```

### Verificar Sessão

```bash
# Ver todas as sessões
curl http://localhost:3000/api/sessions?all=true

# Ver sessão específica
curl -H "X-API-Key: f1415a..." http://localhost:3000/api/sessions/default | jq '.config.webhooks'
```

---

## 📡 Endpoints

### Health Check

```bash
GET /health
# Resposta: {"status":"healthy"}
```

### Mensagens

```bash
# Obter mensagens recebidas via webhook
GET /get-messages
# Resposta: {"count": 5, "messages": [...], "_debug": {...}}

# Simular mensagem (teste)
POST /simulate-message
# Corpo: {"from":"5521999999999@c.us","body":"Teste"}
```

### Webhook

```bash
# Receber eventos do WAHA
POST /webhook
# Headers: Content-Type: application/json
# Corpo: {
#   "id": "msg_123",
#   "timestamp": 1729782541,
#   "event": "message",
#   "session": "default",
#   "payload": {
#     "id": "msg_456",
#     "from": "5524998808299@c.us",
#     "to": "5521990760676@c.us",
#     "body": "Olá!",
#     "timestamp": 1729782541,
#     "fromMe": false,
#     "hasMedia": false
#   }
# }

# Ver status do webhook
GET /webhook-status
# Resposta: {"webhook_cache_size":5,"test_cache_size":0,"total_available":5}
```

### Cache

```bash
# Status do cache
GET /cache/health

# Estatísticas
GET /cache/stats
```

---

## 🔔 Webhook

### Como Funciona

```
WAHA (WhatsApp)
    ↓ (detecta mensagem)
    ↓ POST → NGROK
    ↓ (tunnel redirecionado)
    ↓ FastAPI (/webhook)
    ↓ (processa e armazena)
    ↓ Cache Redis
    ✅ GET /get-messages (acesso)
```

### Configuração Manual

Se os webhooks não forem configurados automaticamente:

```bash
# 1. Deletar sessão antiga
curl -X DELETE -H "X-API-Key: f1415a..." http://localhost:3000/api/sessions/default

# 2. Criar nova sessão com webhook
curl -X PUT -H "X-API-Key: f1415a..." \
  -H "Content-Type: application/json" \
  -d '{
    "name":"default",
    "config":{
      "webhooks":[{
        "url":"https://2ac6c49b24e5.ngrok-free.app/webhook",
        "events":["message","message.any"],
        "retries":{
          "policy":"exponential",
          "delaySeconds":2,
          "attempts":15
        }
      }]
    }
  }' \
  http://localhost:3000/api/sessions/default
```

### Eventos Suportados

- `message` - Mensagens recebidas
- `message.any` - Qualquer tipo de mensagem
- `message.ack` - Confirmação de entrega
- `session.status` - Mudança de status da sessão
- `group.join` - Ingresso em grupo
- `group.leave` - Saída de grupo

---

## 🛠️ Administração

### Logs

```bash
# FastAPI
docker logs wpp-api-wpp-api-1 -f

# WAHA
docker logs wpp-api-waha-1 -f

# Redis
docker logs wpp-api-redis-1 -f
```

### Reiniciar Serviços

```bash
# Reiniciar tudo
docker-compose down
docker-compose up -d

# Reiniciar específico
docker-compose restart waha
docker-compose restart wpp-api
```

### Limpar Cache

```bash
# Remover volumes (PERDA DE DADOS!)
docker-compose down -v
```

---

## 🐛 Troubleshooting

### Problema: Mensagens não chegam no webhook

**Solução:**

1. **Verificar WAHA autenticado**
   ```bash
   docker logs wpp-api-waha-1 --tail 20 | grep "authenticated"
   ```

2. **Verificar webhooks configurados**
   ```bash
   curl -H "X-API-Key: f1415a..." http://localhost:3000/api/sessions/default | jq '.config.webhooks'
   ```

3. **Verificar NGROK ativo**
   ```bash
   curl https://2ac6c49b24e5.ngrok-free.app
   ```

4. **Testar webhook direto**
   ```bash
   curl -X POST http://localhost:8000/webhook \
     -H "Content-Type: application/json" \
     -d '{"event":"message","session":"default","payload":{"from":"5521999999@c.us","body":"Teste"}}'
   ```

### Problema: QR Code retorna 401

**Solução:**

```bash
# Verificar se sessão existe
curl -H "X-API-Key: f1415a..." http://localhost:3000/api/sessions/default

# Se não existir, criar:
curl -X POST -H "X-API-Key: f1415a..." \
  -H "Content-Type: application/json" \
  -d '{"name":"default"}' \
  http://localhost:3000/api/sessions/
```

### Problema: NGROK URL expirada

**Solução:**

1. Reiniciar NGROK
   ```bash
   ngrok http 8000
   ```

2. Copiar nova URL pública

3. Atualizar `.env`
   ```ini
   NGROK_PUBLIC_URL=https://[NEW-URL].ngrok-free.app
   WEBHOOK_URL=https://[NEW-URL].ngrok-free.app/webhook
   ```

4. Reiniciar WAHA
   ```bash
   docker-compose restart waha
   ```

### Problema: FastAPI retorna 500

**Solução:**

```bash
# Verificar logs
docker logs wpp-api-wpp-api-1 --tail 50

# Reconstruir container
docker-compose build --no-cache wpp-api
docker-compose restart wpp-api
```

---

## 📊 Monitoramento

### Verificar Saúde Geral

```bash
# FastAPI
curl http://localhost:8000/health

# WAHA
curl http://localhost:3000/api/server/status

# Redis
docker exec wpp-api-redis-1 redis-cli ping
```

### Dashboard WAHA

```
http://localhost:3000/dashboard
User: admin
Password: ffd8da2fe9dc4a51b27679495a78055b
```

---

## 📚 Documentação Adicional

- **WAHA Docs**: https://waha.devlike.pro/docs/
- **FastAPI Docs**: http://localhost:8000/docs (Swagger)
- **FastAPI ReDoc**: http://localhost:8000/redoc

---

## 💡 Dicas

### Desenvolvimento Local

```bash
# Instalar dependências
pip install -e .

# Rodar tests
pytest -v

# Formatar código
black src/
```

### Produção

- Usar variáveis de ambiente seguras
- Configurar CORS corretamente
- Usar HTTPS/TLS
- Implementar autenticação JWT
- Monitorar métricas de performance

---

## 📄 Licença

MIT

---

**Última atualização**: 24/10/2025

**Status**: ✅ Webhook Funcional | ✅ Autenticação Ativa | ✅ Cache Operacional
