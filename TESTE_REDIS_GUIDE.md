# 🔍 Guia Completo: Teste de Integração Redis, Webhook e WebSocket

## 📋 Índice
1. [Setup e Configuração](#1-setup-e-configuração)
2. [Testes Automatizados](#2-testes-automatizados)
3. [Monitoramento de Logs](#3-monitoramento-de-logs)
4. [Verificação Manual](#4-verificação-manual)
5. [Troubleshooting](#5-troubleshooting)
6. [Fluxo de Dados](#6-fluxo-de-dados)

---

## 1. Setup e Configuração

### 1.1 Verificar Variáveis de Ambiente

Criar ou editar `.env` com as seguintes variáveis:

```bash
# Upstash Redis REST API (para histórico de mensagens)
UPSTASH_REDIS_REST_URL=https://your-instance.upstash.io
UPSTASH_REDIS_REST_TOKEN=your_token_here

# Redis local (para cache híbrido)
REDIS_URL=redis://localhost:6379

# Webhook
WEBHOOK_URL=https://seu-servidor.com/api/webhook

# WAHA
WAHA_BASE_URL=https://waha-dev-5rg74alv5a-uc.a.run.app
WAHA_API_KEY=fdeed84e8b604aaa844878abd9983878
```

### 1.2 Verificar Dependências

```bash
# Python >= 3.9
python --version

# Instalar dependências
pip install upstash-redis redis[asyncio] httpx aiofiles

# Verificar que upstash-redis está instalado
python -c "from upstash_redis import Redis; print('✅ upstash-redis OK')"
```

### 1.3 Estrutura de Diretórios

```
wpp-api/
├── src/
│   ├── infrastructure/
│   │   └── cache/
│   │       ├── redis_cache.py              # Cache Redis
│   │       ├── message_history_cache.py    # Upstash REST API
│   │       └── hybrid_cache.py             # L1 (memoria) + L2 (Redis)
│   ├── application/
│   │   └── use_cases/
│   │       └── webhook_event_handler.py    # Processa eventos
│   └── infrastructure/
│       └── websocket/
│           └── websocket_manager.py        # Broadcast de eventos
├── test_redis_integration.py                # 🆕 Script de testes
└── monitor_logs.py                          # 🆕 Script de monitoramento
```

---

## 2. Testes Automatizados

### 2.1 Executar Suite Completa de Testes

```bash
# Terminal 1: Iniciar aplicação
python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2: Executar testes
python test_redis_integration.py
```

**Saída esperada:**
```
╔══════════════════════════════════════════════════════════════════════════════╗
║                🔧 TESTE COMPLETO DE INTEGRAÇÃO REDIS                         ║
╚══════════════════════════════════════════════════════════════════════════════╝

📋 Configuração atual:
  UPSTASH_REDIS_REST_URL: ✅ Configurado
  UPSTASH_REDIS_REST_TOKEN: ✅ Configurado

================================================================================
TEST 1: Conexão com Upstash Redis
================================================================================
✅ SUCESSO: Conexão com Upstash estabelecida

================================================================================
TEST 2: Salvamento de Mensagens no Upstash
================================================================================
✅ SUCESSO: Todas as mensagens foram salvas

[... mais testes ...]

📊 Total: 11/11 testes passaram
🎉 TODOS OS TESTES PASSARAM!
```

### 2.2 Testes Específicos

```bash
# Testar apenas conexão Upstash
python -c "
from src.infrastructure.cache.message_history_cache import MessageHistoryCache
from src.config import settings

cache = MessageHistoryCache(
    rest_url=settings.UPSTASH_REDIS_REST_URL,
    rest_token=settings.UPSTASH_REDIS_REST_TOKEN
)
print('✅ Upstash conectado!' if cache._initialized else '❌ Falha!')
"

# Testar Redis local
python -c "
import asyncio
from src.infrastructure.cache.redis_cache import RedisCache
from src.config import settings

async def test():
    cache = RedisCache(redis_url=settings.REDIS_URL)
    redis = await cache._get_redis()
    result = await redis.ping()
    print('✅ Redis local OK!' if result else '❌ Falha!')

asyncio.run(test())
"
```

---

## 3. Monitoramento de Logs

### 3.1 Script Interativo de Monitoramento

```bash
python monitor_logs.py
```

Opções:
- **1**: Monitorar GCP Cloud Run em tempo real
- **2**: Monitorar logs locais
- **3**: Verificação de saúde (todos os serviços)
- **4**: Apenas Upstash
- **5**: Apenas Webhook
- **6**: Apenas WebSocket

### 3.2 Monitorar GCP Cloud Run Diretamente

```bash
# Seguir logs em tempo real
gcloud logging read 'resource.type="cloud_run_revision"' --follow

# Filtrar por logger específico
gcloud logging read 'resource.type="cloud_run_revision" AND jsonPayload.logger_name="message_history_cache"' --follow

# Com mais contexto
gcloud logging read \
  'resource.type="cloud_run_revision" AND (jsonPayload.logger_name="redis_cache" OR jsonPayload.logger_name="message_history_cache")' \
  --follow \
  --format=json | jq '.[] | "\(.timestamp) [\(.jsonPayload.logger_name)] \(.jsonPayload.message)"'
```

### 3.3 Monitorar Redis Local

```bash
# Terminal dedicado
redis-cli
> MONITOR

# Ou em outro terminal
watch -n 1 'redis-cli INFO stats | grep -E "(total_commands|instantaneous)"'
```

### 3.4 Monitorar Upstash Console

1. Acesse https://console.upstash.com
2. Selecione seu banco Redis
3. Abra aba "Browser"
4. Procure por chaves: `msg_history:*`
5. Para cada chave, veja:
   - Tipo: ZSET (Sorted Set)
   - Elementos: N mensagens
   - TTL: Tempo de vida

---

## 4. Verificação Manual

### 4.1 Testar Webhook com cURL

```bash
# Simular evento de mensagem
curl -X POST http://localhost:8000/api/webhook \
  -H "Content-Type: application/json" \
  -d '{
    "event": "message",
    "session": "default",
    "company_id": "test-company-001",
    "payload": {
      "id": "msg-test-001",
      "chatId": "5521999887766@c.us",
      "from": "5521999887766@c.us",
      "body": "Teste de mensagem",
      "fromMe": false,
      "timestamp": '$(date +%s)',
      "hasMedia": false,
      "type": "chat"
    }
  }'

# Resposta esperada:
# {"status":"ok","message":"Evento processado com sucesso"}
```

### 4.2 Testar WebSocket com wscat

```bash
# Instalar wscat
npm install -g wscat

# Conectar ao WebSocket
wscat -c ws://localhost:8000/api/ws

# Enviar mensagem de teste (em outro terminal)
curl -X POST http://localhost:8000/api/webhook \
  -H "Content-Type: application/json" \
  -d '{"event":"message","session":"default","payload":{"chatId":"5521999887766@c.us","body":"teste"}}'

# Você deve ver a mensagem no wscat client:
# {"event":"message","session":"default","payload":{...}}
```

### 4.3 Testar com Browser

1. Abra [examples/websocket_test.html](../examples/websocket_test.html)
2. Clique "Connect to WebSocket"
3. Abra DevTools Console (F12)
4. Envie mensagem pelo WhatsApp
5. Veja evento recebido em tempo real no console

### 4.4 Verificar Dados no Upstash

```bash
# Via CLI do Redis (se tiver redis-cli + tunnel SSH para Upstash)
redis-cli -u redis://<user>:<pass>@<host>:<port>

# Dentro do redis-cli:
> KEYS msg_history:*                          # Listar todas chaves
> ZCARD msg_history:test-company-001:*        # Contar mensagens
> ZRANGE msg_history:test-company-001:* 0 -1  # Ver todas as mensagens
> TTL msg_history:test-company-001:*          # Ver tempo de vida
```

---

## 5. Troubleshooting

### ❌ "Upstash Redis: OFFLINE"

**Possíveis causas:**
1. Variáveis de ambiente não configuradas
2. URL ou Token incorretos
3. Sem internet/conexão com Upstash

**Solução:**
```bash
# Verificar variáveis
echo $UPSTASH_REDIS_REST_URL
echo $UPSTASH_REDIS_REST_TOKEN

# Testar conectividade
curl -X GET "https://seu-instance.upstash.io" \
  -H "Authorization: Bearer seu_token"

# Verificar em Upstash Console que o banco está ativo
```

### ❌ "Redis local: OFFLINE"

**Possíveis causas:**
1. Redis não instalado
2. Redis não rodando na porta 6379
3. Configuração incorreta

**Solução:**
```bash
# Instalar Redis (macOS)
brew install redis

# Iniciar Redis
redis-server

# Verificar se está rodando
redis-cli ping
# Resposta esperada: PONG
```

### ❌ "Webhook não recebendo mensagens"

**Verificar:**
1. WEBHOOK_URL está correto no código do WAHA
2. Firewall/NAT permite conexões
3. Servidor está rodando: `http://localhost:8000/docs`
4. Logs do webhook: `grep -i webhook app.log`

**Solução:**
```bash
# Verificar se servidor está respondendo
curl -v http://localhost:8000/api/webhook

# Verificar logs
tail -f src/logs/app.log | grep -i webhook

# Se estiver em GCP Cloud Run
gcloud logging read 'resource.type="cloud_run_revision" AND jsonPayload.logger_name="webhook_event_handler"' --follow
```

### ❌ "WebSocket não recebendo eventos"

**Verificar:**
1. Número de conexões WebSocket: `python monitor_logs.py` → opção 6
2. Eventos estão sendo broadcast: logs de webhook
3. Browser console para erros de JavaScript

**Solução:**
```bash
# Verificar conexões ativas
python -c "
from src.infrastructure.websocket.websocket_manager import manager
print(f'Conexões ativas: {manager.get_connection_count()}')
print(f'Stats: {manager.get_stats()}')
"

# Testar WebSocket
wscat -c ws://localhost:8000/api/ws

# Enviar evento em outro terminal
curl -X POST http://localhost:8000/api/webhook \
  -H "Content-Type: application/json" \
  -d '{"event":"message","session":"default","payload":{"body":"teste"}}'
```

### ❌ "Mensagens não estão sendo salvas no Redis"

**Verificar:**
1. Logs de save: `grep -i "REDIS SAVE" app.log`
2. Configuração company_id no webhook
3. Upstash está respondendo

**Solução:**
```bash
# Debug com log detalhado
python -c "
import asyncio
import logging
from src.infrastructure.cache.message_history_cache import MessageHistoryCache
from src.config import settings

logging.basicConfig(level=logging.DEBUG)

async def test():
    cache = MessageHistoryCache(
        rest_url=settings.UPSTASH_REDIS_REST_URL,
        rest_token=settings.UPSTASH_REDIS_REST_TOKEN
    )
    
    message = {
        'id': 'test-001',
        'chatId': '5521999887766@c.us',
        'body': 'Teste',
        'timestamp': 1234567890,
        'fromMe': False
    }
    
    result = await cache.save_message('test-company', '5521999887766@c.us', message)
    print(f'Resultado: {result}')

asyncio.run(test())
"
```

---

## 6. Fluxo de Dados

### Diagrama do Fluxo

```
┌─────────────────────────────────────────────────────────────────┐
│ WHATSAPP/WAHA                                                   │
└────────────────────┬────────────────────────────────────────────┘
                     │ (evento webhook)
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│ POST /api/webhook                                               │
│ (webhook_event_handler.py)                                      │
└────────────────────┬────────────────────────────────────────────┘
                     │
        ┌────────────┴────────────┬─────────────┐
        │                         │             │
        ▼                         ▼             ▼
   ┌────────────┐        ┌──────────────┐  ┌────────────┐
   │ LOG EVENT  │        │ REDIS SAVE   │  │ BROADCAST  │
   └────────────┘        └──────────────┘  │  WEBSOCKET │
                                │           └────────────┘
                                │                   │
                                ▼                   ▼
                    ┌────────────────────┐  ┌──────────────┐
                    │ Upstash REST API   │  │ Active WS    │
                    │ (msg_history:*)    │  │ Connections  │
                    └────────────────────┘  └──────────────┘
```

### Checkpoints Críticos

1. **Webhook Recebimento**
   - Log: `"📨 WEBHOOK EVENT: type=message"`
   - Verificar: URL, headers, formato JSON

2. **Redis Save**
   - Log: `"💾 REDIS SAVE ATTEMPT"`
   - Log: `"✅ REDIS SAVE OK"` ou `"❌ REDIS SAVE FAIL"`
   - Verificar: Upstash status, company_id, chat_id

3. **WebSocket Broadcast**
   - Log: `"📡 Broadcasting event 'message' to N clients"`
   - Verificar: Conexões ativas, listener no client

### Rastreamento de Mensagem Específica

```bash
# Procurar por ID de mensagem específico
CHAT_ID="5521999887766@c.us"
MSG_ID="msg-12345"

# Em logs
grep -r $MSG_ID src/logs/

# No GCP
gcloud logging read "jsonPayload.payload.id=\"$MSG_ID\"" --follow

# No Upstash Console (procurar pela string JSON)
KEYS msg_history:*
ZRANGE msg_history:company:$CHAT_ID 0 -1
```

---

## 📊 Checklist de Validação

- [ ] `.env` com todas as variáveis configuradas
- [ ] `upstash-redis` instalado e importável
- [ ] Redis local rodando (ou configurado externamente)
- [ ] Servidor rodando: `http://localhost:8000/docs`
- [ ] WEBHOOK_URL correto em WAHA
- [ ] `test_redis_integration.py` passa todos os 11 testes
- [ ] Logs do GCP visíveis em tempo real
- [ ] WebSocket recebendo eventos
- [ ] Mensagens persistindo no Upstash
- [ ] Cleanup automático por TTL funcionando

---

## 🔗 Links Úteis

- **Upstash Console**: https://console.upstash.com
- **GCP Cloud Logging**: https://console.cloud.google.com/logs
- **WAHA API**: https://docs.waha.io
- **Redis Documentation**: https://redis.io/commands

---

## 💡 Dicas de Performance

1. **Redis Híbrido**: L1 (memória local) + L2 (Upstash) para baixa latência
2. **Message Trim**: Limite de 30 mensagens por contato, auto-limpeza
3. **TTL 24h**: Conversas inativas removidas automaticamente
4. **Batch Operations**: Use `save_messages_bulk()` para múltiplas

---

## 🆘 Suporte e Debug

Para debug avançado:

```bash
# Terminal 1: Logs detalhados
LOG_LEVEL=DEBUG python -m uvicorn src.main:app --reload

# Terminal 2: Monitor em tempo real
python monitor_logs.py

# Terminal 3: Testes
python test_redis_integration.py
```

