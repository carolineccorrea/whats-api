# WPP API — System Specification

> **Versão**: 2.2.0  
> **Última revisão**: 2026-05-23  
> **Status**: Aprovado  

---

## 1. Propósito

O WPP API é um **broker/proxy** entre clientes externos e o WAHA (WhatsApp HTTP API). Ele adiciona:

- Camada de autenticação JWT e controle de acesso
- Cache inteligente (Redis em produção, in-memory em dev)
- Persistência de histórico de mensagens no MongoDB
- Distribuição de eventos em tempo real via WebSocket
- Normalização e simplificação da interface WAHA

O sistema **não implementa** o protocolo WhatsApp diretamente; toda comunicação com o WhatsApp passa pelo WAHA.

---

## 2. Stakeholders e Casos de Uso Chave

| Ator | Caso de uso principal |
|---|---|
| Aplicação cliente | Enviar/receber mensagens WhatsApp via REST |
| Dashboard / frontend | Receber eventos em tempo real via WebSocket |
| WAHA | Entregar eventos (webhook POST) |
| Administrador | Gerenciar sessões e monitorar saúde do sistema |

---

## 3. Requisitos Funcionais

### RF-01 — Gerenciamento de Sessão
- O sistema deve iniciar, parar e reiniciar sessões WAHA.
- O sistema deve detectar automaticamente sessões desconectadas e tentar reconexão.
- O sistema deve expor o QR Code para autenticação via screenshot da sessão WAHA.
- O sistema deve suportar a sessão padrão (`default`) e sessões nomeadas.

### RF-02 — Envio de Mensagens
- O sistema deve enviar: texto, imagem, arquivo, voz, vídeo, localização, contato, link, botões e listas.
- O sistema deve aceitar `chatId` em qualquer formato (`número puro`, `@c.us`, `@g.us`, `@s.whatsapp.net`) e normalizar para `@c.us`.
- O limite de texto deve ser respeitado: máximo 4096 caracteres.
- O limite de botões deve ser respeitado: máximo 3 botões por mensagem.

### RF-03 — Recebimento de Mensagens (Webhook)
- O sistema deve receber eventos POST do WAHA no endpoint `/api/webhook`.
- O endpoint deve retornar `200 OK` imediatamente e processar o evento em background.
- O sistema deve filtrar mensagens enviadas pelo próprio usuário (`fromMe: true`) antes de armazenar no cache de debug.
- Eventos suportados: `message`, `message.status`, `session.status`, `group.join`, `group.leave`.

### RF-04 — Cache de Chats e Mensagens
- O sistema deve cachear listas de chats com TTL de 60 segundos.
- O sistema deve cachear fotos de perfil com TTL de 5 minutos.
- O sistema deve expor endpoints de saúde e estatísticas do cache.
- Em produção, o cache deve usar Redis; em desenvolvimento, pode usar in-memory.

### RF-05 — Histórico de Mensagens (MongoDB)
- O sistema deve persistir mensagens recebidas via webhook no MongoDB.
- O sistema deve suportar consulta de mensagens por sessão, chat e intervalo de tempo.
- O sistema deve expor histórico de contatos.

### RF-06 — WebSocket em Tempo Real
- O sistema deve distribuir todos os eventos recebidos via webhook para clientes WebSocket conectados.
- O sistema deve aceitar conexões em `/api/ws` com parâmetro opcional `?client_id=`.
- O sistema deve transmitir o payload exato recebido do WAHA (estrutura preservada).

### RF-07 — Autenticação e Autorização
- O sistema deve emitir JWT tokens via endpoint de login.
- O sistema deve validar JWT em todas as rotas protegidas.
- O sistema deve suportar API Key (`X-API-Key` header) como alternativa para integrações machine-to-machine.

### RF-08 — Busca de Chats e Contatos
- O sistema deve listar todos os chats de uma sessão.
- O sistema deve retornar fotos de perfil de múltiplos chats em batch.
- O sistema deve retornar histórico e dados de contatos.
- O sistema deve deduplicar contatos por número normalizado.

---

## 4. Requisitos Não-Funcionais

### RNF-01 — Performance
- O endpoint `/webhook` deve retornar em < 50ms (processamento async).
- O endpoint de envio de mensagem deve ter timeout de 10s com 5 retentativas.
- O cache deve reduzir chamadas à WAHA em pelo menos 80% para dados de chat.

### RNF-02 — Disponibilidade
- O serviço deve iniciar gracefully e registrar no log o estado de cada dependência.
- Falha no MongoDB não deve impedir recebimento e distribuição de mensagens.
- Falha no Redis deve causar fallback automático para cache in-memory.

### RNF-03 — Segurança
- Chaves JWT não devem ter valor padrão em produção (validação via variável de ambiente obrigatória).
- O webhook deve suportar autenticação via `WEBHOOK_SECRET` (HMAC ou header simples).
- Credenciais não devem aparecer em logs.
- CORS deve ser configurável via variável de ambiente.

### RNF-04 — Observabilidade
- Toda requisição deve ser logada com: método, path, status code e duração.
- Erros inesperados devem registrar stack trace completo.
- O endpoint `/health` deve reportar status de cada dependência individualmente.

### RNF-05 — Manutenibilidade
- O código deve seguir Clean Architecture com as camadas: Domain → Application → Infrastructure → Presentation.
- Interfaces (protocolos) devem ser definidas no Domain para todas as dependências externas.
- Cobertura de testes mínima: 32% (baseline); meta: 80%.
- O código deve passar em `ruff` e `black` sem erros.

### RNF-06 — Deployment
- O sistema deve ser executável via `docker-compose up`.
- Variáveis de ambiente devem ter fallbacks seguros para desenvolvimento.
- O sistema deve suportar deployment em cloud (Terraform incluso).

---

## 5. Restrições e Premissas

| # | Restrição |
|---|---|
| C-01 | Python ≥ 3.11 |
| C-02 | FastAPI como framework web |
| C-03 | WAHA deve estar acessível via HTTP em `WAHA_BASE_URL` |
| C-04 | Redis é obrigatório em produção para cache compartilhado |
| C-05 | MongoDB é opcional; sistema funciona sem ele com recursos degradados |
| C-06 | NGROK ou equivalente necessário para webhooks externos |
| C-07 | O sistema não implementa criptografia WhatsApp diretamente |

---

## 6. Interfaces Externas

### 6.1 WAHA (upstream)
- Protocolo: HTTP/HTTPS REST
- Autenticação: `X-Api-Key` header
- Base URL: configurável via `WAHA_BASE_URL`
- Timeout por requisição: 10s; 5 retentativas com backoff exponencial

### 6.2 Redis (cache)
- Protocolo: Redis TCP ou Upstash REST API
- Configuração: `REDIS_URL` ou `UPSTASH_REDIS_REST_URL` + `UPSTASH_REDIS_REST_TOKEN`

### 6.3 MongoDB (persistência)
- Protocolo: MongoDB Wire Protocol via Motor (async)
- Configuração: `MONGODB_URI` + `MONGODB_DATABASE`

### 6.4 Clientes WebSocket (downstream)
- Protocolo: WebSocket (`ws://` ou `wss://`)
- Endpoint: `/api/ws?client_id=<id>`

### 6.5 Webhook caller (WAHA → sistema)
- Protocolo: HTTP POST para `/api/webhook`
- Payload: JSON com estrutura WAHA padrão

---

## 7. Glossário

| Termo | Definição |
|---|---|
| **Session** | Instância de conexão com uma conta WhatsApp no WAHA |
| **chatId** | Identificador único de chat no formato `número@c.us` ou `número-ts@g.us` |
| **fromMe** | Flag indicando se mensagem foi enviada pelo próprio usuário |
| **WAHA** | WhatsApp HTTP API — serviço upstream que implementa o protocolo WhatsApp |
| **Broker** | Este sistema; atua como intermediário entre clientes e WAHA |
| **TTL** | Time-to-Live; tempo de validade de entrada de cache |
| **ADR** | Architecture Decision Record |
