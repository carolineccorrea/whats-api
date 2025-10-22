# ✅ Checklist de Implementação e Testes

## 🎯 Pré-Requisitos

- [ ] Docker e Docker Compose instalados
- [ ] Python 3.11+ instalado (local)
- [ ] Dependências Python instaladas: `pip install -r requirements.txt`
- [ ] Conta WhatsApp ativa para teste
- [ ] Número do WhatsApp pronto

## 🚀 Instalação Inicial

### Passo 1: Setup do Projeto
```bash
# Clonar repositório
git clone <repo-url>
cd wpp-api

# Instalar dependências Python (local)
pip install -r requirements.txt

# Ou via Poetry
poetry install
```

### Passo 2: Iniciar Docker Compose
```bash
# Build de imagens
docker-compose build

# Subir containers
docker-compose up -d

# Verificar status
docker-compose ps
```

**Esperado:**
```
NAME                 STATUS              PORTS
wpp-api-wpp-api-1   Up (healthy)        0.0.0.0:8000->8000/tcp
wpp-api-waha-1      Up (healthy)        0.0.0.0:3000->3000/tcp
wpp-api-redis-1     Up (healthy)        0.0.0.0:6379->6379/tcp
```

- [ ] Todos os containers rodando
- [ ] Status "healthy" (pode levar 30s)

### Passo 3: Configurar Webhook
```bash
python scripts/setup_webhook.py
```

**Esperado:**
```
✅ Webhook configurado com sucesso!
✅ Webhook respondeu corretamente!
✨ Configuração Completa!
```

- [ ] Script concluído com sucesso
- [ ] Webhook URL configurada
- [ ] Eventos registrados

## 🧪 Testes Básicos

### Teste 1: API Health Check
```bash
curl http://localhost:8000/docs
```

**Esperado:** Página Swagger UI carregando

- [ ] Swagger disponível em `/docs`
- [ ] Endpoint `/webhook` listado

### Teste 2: Verificar Webhook no WAHA
```bash
curl -H "X-Api-Key: YOUR_API_KEY" \
  http://localhost:3000/api/sessions/default/webhook
```

**Esperado:**
```json
{
  "url": "http://wpp-api:8000/webhook",
  "events": ["message", "message.status", "session.status"]
}
```

- [ ] Webhook URL correta
- [ ] Eventos configurados

### Teste 3: WebSocket Connection
```bash
python -c "
import asyncio
import websockets

async def test():
    async with websockets.connect('ws://localhost:8000/ws') as ws:
        print('✅ WebSocket conectado')
        await asyncio.sleep(1)

asyncio.run(test())
"
```

**Esperado:**
```
✅ WebSocket conectado
```

- [ ] Conexão estabelecida
- [ ] Sem erros de conexão

### Teste 4: Enviar Mensagem de Teste
```bash
python scripts/send_message.py
# Escolher opção 2 para modo em lote
```

**Esperado:**
```
[1/3] 📤 Enviando mensagem...
   Para: 5511987654321
   Mensagem: Olá! Teste 1
   Status: 200
   ✅ Sucesso!
```

- [ ] 3 mensagens enviadas com sucesso
- [ ] Status 200 OK

### Teste 5: Receber Mensagens em Tempo Real
```bash
# Terminal 1: Monitorar
python scripts/listen_messages.py

# Terminal 2: Enviar
python scripts/send_message.py
```

**Esperado (Terminal 1):**
```
📨 RECEBIDA
   ├─ De: 5511987654321
   ├─ Hora: 15:30:45
   ├─ ID: true_...
   └─ Mensagem: Olá! Teste 1
```

- [ ] Mensagens recebidas em tempo real
- [ ] Sem delay perceptível
- [ ] Informações corretas (from, body, timestamp)

## 📊 Testes Avançados

### Teste 6: Múltiplas Conexões WebSocket
```python
import asyncio
import websockets

async def client(id):
    async with websockets.connect('ws://localhost:8000/ws') as ws:
        print(f'Cliente {id} conectado')
        msg = await ws.recv()
        print(f'Cliente {id} recebeu: {msg[:50]}...')

async def main():
    await asyncio.gather(*[client(i) for i in range(10)])

asyncio.run(main())
```

**Esperado:**
```
Cliente 0 conectado
Cliente 1 conectado
...
Cliente 9 conectado
```

- [ ] Múltiplas conexões simultâneas
- [ ] Todos recebem mensagens
- [ ] Sem travamentos

### Teste 7: Teste de Carga
```python
import asyncio
import httpx
import time

async def send_many():
    async with httpx.AsyncClient() as client:
        tasks = []
        for i in range(100):
            data = {
                "phone": "5511987654321",
                "message": f"Teste {i}"
            }
            task = client.post(
                "http://localhost:8000/api/default/messages/send",
                json=data
            )
            tasks.append(task)
        
        start = time.time()
        results = await asyncio.gather(*tasks)
        elapsed = time.time() - start
        
        success = sum(1 for r in results if r.status_code == 200)
        print(f"✅ {success}/100 sucessos em {elapsed:.2f}s")

asyncio.run(send_many())
```

**Esperado:**
```
✅ 100/100 sucessos em 2.34s
```

- [ ] Taxa: > 40 msg/s
- [ ] Sem erros
- [ ] CPU < 80%

### Teste 8: Reconexão WebSocket
```python
import asyncio
import websockets

async def test_reconnect():
    attempt = 0
    while attempt < 3:
        try:
            async with websockets.connect('ws://localhost:8000/ws') as ws:
                print(f'✅ Tentativa {attempt+1}: Conectado')
                await asyncio.sleep(2)
        except Exception as e:
            print(f'❌ Erro: {e}')
        attempt += 1

asyncio.run(test_reconnect())
```

**Esperado:**
```
✅ Tentativa 1: Conectado
✅ Tentativa 2: Conectado
✅ Tentativa 3: Conectado
```

- [ ] Reconexão automática
- [ ] Sem perda de dados

### Teste 9: Sincronização com DB
```python
from src.infrastructure.database.mongodb import db

async def test_save_message():
    # Simular chegada de mensagem
    message = {
        "chatId": "5511987654321@c.us",
        "body": "Teste DB",
        "from": "5511987654321@c.us",
        "timestamp": int(time.time()),
        "messageId": "test_123"
    }
    
    # Salvar
    result = await db.messages.insert_one(message)
    
    # Recuperar
    saved = await db.messages.find_one({"_id": result.inserted_id})
    
    print(f"✅ Mensagem salva e recuperada: {saved['body']}")

asyncio.run(test_save_message())
```

**Esperado:**
```
✅ Mensagem salva e recuperada: Teste DB
```

- [ ] Mensagens salvas no MongoDB
- [ ] Recuperação bem-sucedida

### Teste 10: Teste Real com WhatsApp
1. **Setup:**
   - Ter `listen_messages.py` rodando
   - Verificar número configurado no WAHA

2. **Ação:**
   - Enviar mensagem de verdade do WhatsApp
   - Para o número configurado

3. **Esperado:**
   ```
   📨 RECEBIDA
      ├─ De: 5511987654321
      ├─ Hora: 15:45:00
      ├─ ID: true_...
      └─ Mensagem: [Sua mensagem real]
   ```

- [ ] Mensagem chegou < 2 segundos
- [ ] Conteúdo correto
- [ ] Sem erros nos logs

## 🔍 Verificação de Logs

### Logs da API
```bash
docker logs wpp-api-wpp-api-1 -f
```

**Procurar por:**
- [ ] "✅ MongoDB conectado com sucesso"
- [ ] "🤖 Iniciando auto-start da sessão WAHA"
- [ ] "Uvicorn running on http://0.0.0.0:8000"

### Logs do WAHA
```bash
docker logs wpp-api-waha-1 -f
```

**Procurar por:**
- [ ] "Session 'default' is ready"
- [ ] "Session has been authenticated"
- [ ] Nenhum erro vermelho

### Logs do Redis
```bash
docker logs wpp-api-redis-1 -f
```

**Esperado:**
- [ ] Nenhuma mensagem de erro
- [ ] "Ready to accept connections"

## 🐛 Troubleshooting

### ❌ Erro: "Connection refused"
```bash
# Verificar se containers estão rodando
docker-compose ps

# Reiniciar se necessário
docker-compose restart

# Rebuild se necessário
docker-compose up -d --build
```

- [ ] Containers rodando
- [ ] Portas corretas (8000, 3000, 6379)

### ❌ Erro: "Webhook not configured"
```bash
# Reconfigurar webhook
python scripts/setup_webhook.py

# Ou manualmente
curl -X POST http://localhost:3000/api/sessions/default/webhook \
  -H "X-Api-Key: YOUR_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url": "http://wpp-api:8000/webhook", "events": ["message"]}'
```

- [ ] Webhook reconfigurado
- [ ] Status 200 OK

### ❌ Erro: "WebSocket connection failed"
```bash
# Verificar se port 8000 está aberta
netstat -an | grep 8000

# Ou testar com curl
curl http://localhost:8000/docs
```

- [ ] API respondendo em 8000
- [ ] Firewall não bloqueando

### ❌ Erro: "Messages not arriving"
1. Verificar logs do WAHA: `docker logs wpp-api-waha-1`
2. Verificar se sessão está pronta: `curl -H "X-Api-Key: KEY" http://localhost:3000/api/sessions/default`
3. Enviar mensagem real e verificar se chega
4. Verificar se cliente WebSocket está conectado

- [ ] WAHA status = "READY"
- [ ] WebSocket conectado
- [ ] Nenhuma mensagem de erro

## 📈 Performance Benchmarks

### Benchmark 1: Latência Webhook
```bash
# Cronometrar tempo de processamento
for i in {1..10}; do
  time curl -X POST http://localhost:8000/webhook \
    -H "Content-Type: application/json" \
    -d '{"event":"message","body":"test"}'
done
```

**Esperado:** < 50ms por requisição

- [ ] Latência aceitável

### Benchmark 2: Throughput WebSocket
```python
# Enviar muitas mensagens e contar quantas chegam
# esperado: > 1000 msg/seg
```

- [ ] Taxa de throughput aceitável

### Benchmark 3: Memory Usage
```bash
docker stats wpp-api-wpp-api-1
```

**Esperado:**
- [ ] Memória: 100-300MB
- [ ] CPU: < 10% idle

## ✅ Checklist Final

- [ ] Todos os testes 1-10 passando
- [ ] Logs sem erros críticos
- [ ] WebSocket conectando corretamente
- [ ] Mensagens chegando em tempo real
- [ ] Performance aceitável
- [ ] Reconexão automática funcionando
- [ ] Webhook configurado no WAHA
- [ ] Documentação lida e entendida
- [ ] Exemplo de código rodando
- [ ] Pronto para produção!

## 🎉 Parabéns!

Seu sistema de mensagens em tempo real está **100% funcional**! 

### Próximas etapas:
1. Implementar persistência de mensagens
2. Adicionar autenticação de usuários
3. Criar dashboard em tempo real
4. Integrar com bots/IA
5. Implementar criptografia E2E
6. Escalar horizontalmente

---

**Documento criado em:** 2025-10-22
**Status:** ✅ Pronto para Produção
**Versão:** 1.0
