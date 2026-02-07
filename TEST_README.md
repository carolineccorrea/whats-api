# 🧪 Testes - Redis, Webhook e WebSocket

## ⚡ Quick Start

### 1️⃣ Diagnóstico Rápido
```bash
python diagnose.py
```
Verifica status de todos os componentes em ~5 segundos.

### 2️⃣ Suite Completa de Testes
```bash
python test_redis_integration.py
```
Executa 11 testes:
- ✅ Conexão Upstash Redis
- ✅ Salvamento de mensagens
- ✅ Leitura de histórico
- ✅ Contagem de mensagens
- ✅ Estatísticas
- ✅ + 6 mais (GCP, webhook, websocket)

**Saída:** `11/11 testes passaram` ✅

### 3️⃣ Monitoramento em Tempo Real
```bash
python monitor_logs.py
```
Menu interativo com opções:
- Monitorar GCP Cloud Run
- Monitorar logs locais
- Verificação de saúde
- Testes de componentes

## 🗂️ Arquivos

| Arquivo | Descrição |
|---------|-----------|
| `diagnose.py` | Diagnóstico rápido (1-2s) |
| `test_redis_integration.py` | Suite completa de testes (2-5m) |
| `monitor_logs.py` | Monitor interativo em tempo real |
| `TESTE_REDIS_GUIDE.md` | Guia completo (50+ páginas) |

## 🔍 O Que Está Sendo Testado

### Cache (Redis)
```
┌─ Upstash Redis (REST API)
│  └─ Histórico de mensagens (Sorted Sets)
│     └─ Trimming automático (últimas 30 msgs)
│     └─ TTL 24h (auto-cleanup)
│
└─ Redis Local (Async)
   └─ Cache híbrido (L1 memória + L2 Redis)
   └─ Fallback automático
```

### Webhook
```
POST /api/webhook
├─ Recebimento de eventos WAHA
├─ Validação de estrutura
├─ Salvamento em Redis
└─ Broadcast WebSocket
```

### WebSocket
```
/api/ws
├─ Conexões persistentes
├─ Broadcast de eventos
├─ Event handlers customizados
└─ Cleanup automático
```

## 📊 Fluxo de Dados Testado

```
WAHA (WhatsApp)
    ↓
POST /api/webhook
    ↓
┌─────────────────┐
│ PARSE EVENT     │
└────────┬────────┘
         ↓
    ┌────────────┐
    │ LOG EVENT  │
    └────────────┘
         ↓
    ┌────────────────────────┐
    │ SAVE TO REDIS UPSTASH  │
    │ msg_history:*:*        │
    └────────────────────────┘
         ↓
    ┌─────────────────────────────┐
    │ BROADCAST TO WEBSOCKET      │
    │ (todos os clientes)         │
    └─────────────────────────────┘
         ↓
    ┌──────────────┐
    │ CLIENTE (JS) │
    │ Recebe em RT │
    └──────────────┘
```

## 🎯 Checkpoint Críticos

Cada teste verifica:

### 1. Conexão Upstash ✅
- URL configurada
- Token válido
- Redis respondendo

### 2. Salvamento de Mensagens ✅
- 4 mensagens de teste
- Compressão de payload
- Timestamp ordenado
- TTL renovado

### 3. Leitura de Histórico ✅
- Fetch de mensagens
- Desserialização JSON
- Ordenação correta

### 4. Contagem ✅
- Quantidade correta
- ZCARD no Upstash

### 5. Estatísticas ✅
- Hits/misses
- Memory usage
- Operações

### 6-11. Integrações ✅
- GCP Logs visíveis
- Upstash Console acessível
- Webhook estructura OK
- WebSocket conectando
- Event flow completo
- Redis local OK (fallback)

## 🔧 Solução de Problemas

### ❌ "Upstash: OFFLINE"
```bash
# Verificar variáveis
echo $UPSTASH_REDIS_REST_URL
echo $UPSTASH_REDIS_REST_TOKEN

# Testar manualmente
python -c "
from src.infrastructure.cache.message_history_cache import MessageHistoryCache
from src.config import settings
cache = MessageHistoryCache(settings.UPSTASH_REDIS_REST_URL, settings.UPSTASH_REDIS_REST_TOKEN)
print('OK' if cache._initialized else 'ERRO')
"
```

### ❌ "Webhook não recebendo"
```bash
# 1. Verificar se servidor está rodando
curl http://localhost:8000/docs

# 2. Testar webhook manualmente
curl -X POST http://localhost:8000/api/webhook \
  -H "Content-Type: application/json" \
  -d '{"event":"message","session":"default","payload":{"body":"teste"}}'

# 3. Ver logs
tail -f src/logs/app.log | grep -i webhook
```

### ❌ "WebSocket não recebendo"
```bash
# Instalar wscat
npm install -g wscat

# Conectar
wscat -c ws://localhost:8000/api/ws

# Em outro terminal, enviar evento
curl -X POST http://localhost:8000/api/webhook \
  -H "Content-Type: application/json" \
  -d '{"event":"message","session":"default","payload":{}}'

# Deve aparecer no wscat
```

## 📈 Métricas Esperadas

| Métrica | Esperado | Crítico |
|---------|----------|---------|
| Cache Hit Ratio | >80% | <50% |
| Latência Redis | <50ms | >200ms |
| Memory Usage | <500MB | >2GB |
| Upstash Connections | 1 | 0 |
| WebSocket Clients | 1+ | 0 |
| Webhook Response Time | <100ms | >500ms |

## 🌍 Ambientes

### Local (Desenvolvimento)
```bash
# Terminal 1: App
python -m uvicorn src.main:app --reload

# Terminal 2: Diagnóstico
python diagnose.py

# Terminal 3: Testes
python test_redis_integration.py

# Terminal 4: Monitor
python monitor_logs.py
```

### GCP Cloud Run (Produção)
```bash
# Logs em tempo real
gcloud logging read 'resource.type="cloud_run_revision"' --follow

# Health check
curl https://wpp-api-dev-*.run.app/docs

# Ver eventos específicos
gcloud logging read 'jsonPayload.logger_name="message_history_cache"' --follow
```

## 📚 Documentação

- **Guia Completo**: [TESTE_REDIS_GUIDE.md](TESTE_REDIS_GUIDE.md)
  - 50+ páginas
  - Todas as operações
  - Troubleshooting extenso
  - Fluxos de dados

- **API Docs**: http://localhost:8000/docs (Swagger)
- **WAHA Docs**: https://docs.waha.io
- **Upstash Docs**: https://docs.upstash.com

## ✅ Checklist de Validação

Antes de ir para produção:

- [ ] `diagnose.py` mostra 100% OK
- [ ] `test_redis_integration.py` passa todos 11 testes
- [ ] Mensagens aparecem no Upstash Console
- [ ] WebSocket recebendo eventos em tempo real
- [ ] GCP Logs visíveis
- [ ] Cleanup automático por TTL funcionando
- [ ] Fallback para memória se Redis cai
- [ ] Webhook testado com WAHA real
- [ ] Performance em limites esperados

## 🚀 Próximos Passos

1. **Executar diagnóstico**
   ```bash
   python diagnose.py
   ```

2. **Se tudo OK, rodar testes**
   ```bash
   python test_redis_integration.py
   ```

3. **Se tudo OK, iniciar monitoramento**
   ```bash
   python monitor_logs.py
   ```

4. **Enviar mensagens reais pelo WhatsApp**
   - Verifique webhook recebendo
   - Verifique Redis salvando
   - Verifique WebSocket transmitindo

5. **Acessar guia completo para detalhes**
   ```bash
   cat TESTE_REDIS_GUIDE.md
   ```

## 📞 Suporte

Para erros:
1. Verifique logs: `python monitor_logs.py`
2. Leia guia: `TESTE_REDIS_GUIDE.md` (seção Troubleshooting)
3. Execute diagnóstico: `python diagnose.py`
4. Examine implementação: `src/infrastructure/cache/`

---

**Última atualização**: 7 Feb 2026
**Status**: ✅ Pronto para testes
