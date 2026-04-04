# Guia de Segurança

## Configuração Inicial

### 1. Variáveis de Ambiente

**NUNCA** faça commit de arquivos `.env` com credenciais reais.

```bash
# Copie o arquivo de exemplo
cp .env.example .env
cp waha.env.example waha.env

# Edite os arquivos com suas credenciais
nano .env
nano waha.env
```

### 2. Gerar Secrets Seguros

#### JWT Secret Key
```bash
# Gerar uma chave JWT segura (mínimo 32 caracteres)
openssl rand -hex 32
```

#### Senhas do WAHA
```bash
# Gerar senha forte
openssl rand -base64 24
```

## Checklist de Segurança

### Antes de Deploy

- [ ] Todas as senhas foram alteradas dos valores padrão
- [ ] JWT_SECRET_KEY foi gerado aleatoriamente
- [ ] Arquivos `.env` estão no `.gitignore`
- [ ] HTTPS/TLS está configurado para produção
- [ ] WebSocket usa WSS (WebSocket Secure)
- [ ] Rate limiting está ativado
- [ ] CORS está configurado adequadamente (não usar `*` em produção)
- [ ] Logs não contêm informações sensíveis
- [ ] Backup das credenciais está armazenado com segurança

### Em Produção

- [ ] Monitoramento de tentativas de autenticação falhas
- [ ] Logs de auditoria estão sendo coletados
- [ ] Certificados SSL são válidos e não expiraram
- [ ] Firewall está configurado adequadamente
- [ ] Apenas portas necessárias estão expostas
- [ ] Rotação de secrets está agendada
- [ ] Backups são testados regularmente

## Práticas de Segurança

### Autenticação JWT

```python
# Validar tokens em todos os endpoints protegidos
from src.middleware.auth_middleware import require_auth

@router.get("/protected")
async def protected_endpoint(
    user=Depends(require_auth)
):
    return {"user": user}
```

### Validação de Entrada

```python
from pydantic import BaseModel, Field, validator

class MessageRequest(BaseModel):
    chat_id: str = Field(..., min_length=10, max_length=50)
    text: str = Field(..., max_length=4096)
    
    @validator('chat_id')
    def validate_chat_id(cls, v):
        if not v.endswith('@c.us'):
            raise ValueError('Invalid chat_id format')
        return v
```

### Tratamento de Erros

```python
# Nunca exponha detalhes internos
try:
    result = await service.process()
except Exception as e:
    logger.error(f"Internal error: {e}", exc_info=True)
    raise HTTPException(
        status_code=500,
        detail="Internal server error"  # Mensagem genérica
    )
```

### Logging Seguro

```python
# ❌ NÃO FAÇA
logger.info(f"User password: {password}")
logger.info(f"JWT token: {token}")

# ✅ FAÇA
logger.info(f"User authenticated", extra={"user_id": user.id})
logger.info(f"Token validated for session: {session_id}")
```

## Webhooks

### Validação de Assinatura

```python
import hmac
import hashlib

def verify_webhook_signature(
    payload: bytes,
    signature: str,
    secret: str
) -> bool:
    """Verifica assinatura do webhook."""
    expected = hmac.new(
        secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)
```

### Configuração no Controller

```python
from src.middleware.webhook_auth import verify_webhook

@router.post("/webhook")
async def receive_webhook(
    request: Request,
    verified=Depends(verify_webhook)
):
    # Webhook autenticado
    pass
```

## WebSocket

### Autenticação WSS

```python
# Cliente
const token = "Bearer your-jwt-token";
const ws = new WebSocket(
    'wss://api.example.com/api/ws',
    { headers: { Authorization: token } }
);
```

```python
# Servidor
from fastapi import WebSocket, Depends
from src.middleware.auth_middleware import verify_websocket_token

@app.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    user=Depends(verify_websocket_token)
):
    await websocket.accept()
    # Conexão autenticada
```

## MongoDB

### Strings de Conexão Seguras

```bash
# Use autenticação
MONGODB_URI=mongodb://user:password@host:27017/database?authSource=admin

# Use TLS em produção
MONGODB_URI=mongodb+srv://user:password@cluster.mongodb.net/database?retryWrites=true&w=majority
```

### Queries Parametrizadas

```python
# ✅ Seguro - queries parametrizadas
result = await collection.find_one({"user_id": user_id})

# ❌ Perigoso - nunca construa queries com strings
query = f"{{user_id: '{user_id}'}}"  # NÃO FAÇA ISSO
```

## Redis

### Conexão Segura

```bash
# Use TLS para Redis em produção
REDIS_URL=rediss://default:password@host:6379

# Upstash (já usa TLS)
UPSTASH_REDIS_REST_URL=https://your-redis.upstash.io
UPSTASH_REDIS_REST_TOKEN=your-token
```

## Docker

### Secrets no Docker

Use Docker secrets ao invés de variáveis de ambiente:

```yaml
# docker-compose.yml
services:
  api:
    secrets:
      - jwt_secret
      - db_password

secrets:
  jwt_secret:
    file: ./secrets/jwt_secret.txt
  db_password:
    file: ./secrets/db_password.txt
```

## Monitoramento

### Eventos de Segurança para Logar

- Tentativas de autenticação falhas
- Acesso a recursos protegidos
- Mudanças em configurações sensíveis
- Erros de validação suspeitos
- Rate limit atingido

```python
logger.warning(
    "Failed authentication attempt",
    extra={
        "ip": request.client.host,
        "user_agent": request.headers.get("user-agent"),
        "endpoint": request.url.path
    }
)
```

## Incidentes de Segurança

### Em caso de comprometimento:

1. **Rotacionar imediatamente**:
   - JWT_SECRET_KEY
   - WAHA_API_KEY
   - Senhas de banco de dados
   - Tokens de API

2. **Investigar**:
   - Revisar logs de acesso
   - Identificar escopo do comprometimento
   - Verificar dados acessados

3. **Comunicar**:
   - Notificar equipe
   - Documentar incidente
   - Implementar correções

## Recursos Adicionais

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [FastAPI Security](https://fastapi.tiangolo.com/tutorial/security/)
- [Docker Security Best Practices](https://docs.docker.com/develop/security-best-practices/)
