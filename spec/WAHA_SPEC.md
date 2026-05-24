# WAHA — WhatsApp HTTP API: Especificação Técnica Completa

> **Versão da documentação**: 2026.4.x  
> **Fonte oficial**: https://waha.devlike.pro  
> **Repositório**: https://github.com/devlikeapro/waha  
> **Licença**: Apache-2.0  
> **Aviso**: Este projeto não é afiliado, associado, autorizado ou endossado pelo WhatsApp ou qualquer subsidiária. O uso de clientes não-oficiais pode resultar em bloqueio de conta.

---

## Sumário

1. [Visão Geral](#1-visão-geral)
2. [Engines (Motores)](#2-engines-motores)
3. [Docker Images](#3-docker-images)
4. [Sessions (Sessões)](#4-sessions-sessões)
5. [Autenticação de Sessão](#5-autenticação-de-sessão)
6. [Envio de Mensagens](#6-envio-de-mensagens)
7. [Recebimento de Mensagens](#7-recebimento-de-mensagens)
8. [Eventos (Events)](#8-eventos-events)
9. [Webhooks](#9-webhooks)
10. [WebSockets](#10-websockets)
11. [Storages (Armazenamento)](#11-storages-armazenamento)
12. [Segurança](#12-segurança)
13. [Configuração por Variáveis de Ambiente](#13-configuração-por-variáveis-de-ambiente)
14. [API Keys (Chaves de API)](#14-api-keys-chaves-de-api)
15. [Recursos Adicionais da API](#15-recursos-adicionais-da-api)
16. [Apps e Integrações](#16-apps-e-integrações)
17. [WAHA Plus vs Core](#17-waha-plus-vs-core)
18. [Referência de Endpoints](#18-referência-de-endpoints)

---

## 1. Visão Geral

WAHA é uma REST API para WhatsApp que pode ser executada em servidor próprio via Docker em menos de 5 minutos. Funciona como uma camada de abstração (*glue layer*) sobre múltiplos engines open-source de WhatsApp, expondo uma interface HTTP/WebSocket unificada independente do engine utilizado.

### Arquitetura de Alto Nível

```
        ┌─────────────────────────────────────────────┐
        │                   WAHA                       │
        │  ┌──────────┐  ┌──────────┐  ┌──────────┐  │
        │  │  WEBJS   │  │  NOWEB   │  │  GOWS    │  │
        │  │(Chromium)│  │(WebSocket│  │(Go WS)   │  │
        │  │          │  │Node.js)  │  │          │  │
        │  └──────────┘  └──────────┘  └──────────┘  │
        │         Unified REST API + Webhooks          │
        └─────────────────────────────────────────────┘
                          │
              ┌───────────┼──────────────┐
              ▼           ▼              ▼
          Webhooks    WebSockets     REST API
        (HTTP POST)  (ws://...)   (GET/POST/PUT)
```

### Características Principais

| Característica | Descrição |
|---|---|
| Auto-hospedado | Roda inteiramente no seu servidor Docker |
| Multi-engine | Suporta WEBJS, WPP, NOWEB, GOWS |
| Multi-sessão | Múltiplas contas WhatsApp em um container (Plus) |
| Persistent sessions | Sessões sobrevivem a reinicios do container |
| Webhooks + WebSockets | Dois mecanismos de entrega de eventos |
| Dashboard UI | Interface web para gerenciar sessões e monitorar eventos |
| Swagger/OpenAPI | Documentação interativa embutida |
| MCP Server | Integração com AI agents via Model Context Protocol |

---

## 2. Engines (Motores)

WAHA suporta 4 engines ativas. Cada engine representa uma biblioteca open-source diferente para comunicar com o WhatsApp.

### 2.1 Comparativo de Engines

| Engine | Base Técnica | Browser | CPU/RAM | Estabilidade | Casos de Uso |
|---|---|---|---|---|---|
| **WEBJS** | whatsapp-web.js (Puppeteer) | Chromium | Alto | Estável | Padrão, produção |
| **WPP** | wppconnect (Puppeteer) | Chromium | Alto | Estável | Alternativa ao WEBJS |
| **NOWEB** | Baileys (Node.js WebSocket) | Nenhum | Baixo | Flexível | Alta escala, sem browser |
| **GOWS** | whatsmeow (Go WebSocket) | Nenhum | Muito baixo | Nova geração | Alta performance, futuro do NOWEB |

> **Nota**: VENOM foi **depreciado**. Não usar em novos projetos.

### 2.2 Como Selecionar o Engine

```bash
# Variável de ambiente para selecionar o engine padrão
WHATSAPP_DEFAULT_ENGINE=WEBJS   # padrão
WHATSAPP_DEFAULT_ENGINE=NOWEB
WHATSAPP_DEFAULT_ENGINE=GOWS
WHATSAPP_DEFAULT_ENGINE=WPP
```

Ou via Docker run:
```bash
docker run -it -e "WHATSAPP_DEFAULT_ENGINE=NOWEB" devlikeapro/waha
```

### 2.3 Namespaces de Engine

Cada engine possui namespace próprio para isolar dados de armazenamento:

```bash
# Compartilhar API keys e config entre engines
WAHA_NAMESPACE=all

# Compartilhar autenticação de sessão entre WEBJS/WPP
WAHA_SESSION_NAMESPACE=webjs
```

### 2.4 Configurações Específicas por Engine

#### WEBJS
```bash
# Argumentos customizados do Puppeteer
WAHA_WEBJS_PUPPETER_ARGS=--single-process
```

Config por sessão:
```json
{
  "config": {
    "webjs": {
      "tagsEventsOn": false
    }
  }
}
```
> `tagsEventsOn: true` habilita eventos `tag:*` necessários para `presence.update` e `message.ack`. Tem impacto em performance — desabilitado por padrão.

#### GOWS
```bash
# Resolver DNS alternativo
GODEBUG=netdns=go

# Limitar sincronização de histórico
WAHA_GOWS_DEVICE_REQUIRE_FULL_SYNC=false
WAHA_GOWS_DEVICE_HISTORY_SYNC_FULL_SYNC_DAYS_LIMIT=365
WAHA_GOWS_DEVICE_HISTORY_SYNC_RECENT_SYNC_DAYS_LIMIT=30
WAHA_GOWS_DEVICE_HISTORY_SYNC_INITIAL_SYNC_MAX_MESSAGES_PER_CHAT=100
```

Config por sessão:
```json
{
  "config": {
    "gows": {
      "storage": {
        "messages": true,
        "groups": true,
        "chats": true,
        "labels": true
      }
    }
  }
}
```

#### NOWEB
```json
{
  "config": {
    "noweb": {
      "store": {
        "enabled": true,
        "fullSync": false
      }
    }
  }
}
```

---

## 3. Docker Images

### 3.1 Nomenclatura das Imagens

```
devlikeapro/{image}:{browser}[-cpu][-version]
```

| Componente | Opções |
|---|---|
| `{image}` | `waha` (Core) ou `waha-plus` (Plus) |
| `{browser}` | `latest` (Chromium), `chrome` (Chrome), `noweb` (sem browser), `gows` (sem browser) |
| `{cpu}` | vazio (x86) ou `-arm` (ARM) |

### 3.2 Tabela Completa de Imagens

| Imagem | Arch | Browser | Indicação |
|---|---|---|---|
| `devlikeapro/waha-plus:latest` | x86 | Chromium | Padrão Plus |
| `devlikeapro/waha-plus:chrome` | x86 | Chrome | Suporte a vídeo (Plus) |
| `devlikeapro/waha-plus:noweb` | x86 | Nenhum | NOWEB engine (Plus) |
| `devlikeapro/waha-plus:gows` | x86 | Nenhum | GOWS engine (Plus) |
| `devlikeapro/waha-plus:arm` | ARM | Chromium | Apple Silicon, Raspberry Pi |
| `devlikeapro/waha-plus:noweb-arm` | ARM | Nenhum | NOWEB em ARM |
| `devlikeapro/waha:latest` | x86 | Chromium | Padrão Core |
| `devlikeapro/waha:chrome` | x86 | Chrome | Core com Chrome |
| `devlikeapro/waha:noweb` | x86 | Nenhum | NOWEB Core |
| `devlikeapro/waha:arm` | ARM | Chromium | Core em ARM |
| `devlikeapro/waha:noweb-arm` | ARM | Nenhum | NOWEB Core em ARM |

> **Nota sobre vídeo**: Para receber/enviar vídeos no WEBJS, use a imagem `:chrome`.

---

## 4. Sessions (Sessões)

Uma **sessão** representa uma conta WhatsApp (número de telefone) conectada ao WAHA.

### 4.1 Ciclo de Vida da Sessão

```
            ┌─────────────────────────────────────────┐
            │             Session Lifecycle            │
            │                                          │
  CREATE ──►│  STOPPED ──► STARTING ──► SCAN_QR_CODE  │
            │                               │          │
            │                     (scan QR) ▼          │
            │                          WORKING         │
            │                          │    │          │
            │               (error/disc)│    │(stop)   │
            │                          ▼    ▼          │
            │                        FAILED STOPPED    │
            └─────────────────────────────────────────┘
```

### 4.2 Status Possíveis

| Status | Descrição |
|---|---|
| `STOPPED` | Sessão parada |
| `STARTING` | Iniciando |
| `SCAN_QR_CODE` | Aguardando scan do QR code. Emitido a cada atualização do QR |
| `WORKING` | Funcionando e pronta para uso |
| `FAILED` | Falha — requer reautenticação ou reinicialização |

### 4.3 CRUD de Sessões

#### Criar Sessão
```http
POST /api/sessions
Content-Type: application/json
X-Api-Key: yoursecretkey

{
  "name": "default",
  "config": {
    "webhooks": [
      {
        "url": "https://webhook.site/...",
        "events": ["message"]
      }
    ]
  }
}
```

Resposta:
```json
{
  "name": "default",
  "status": "STARTING",
  "engine": { "engine": "WEBJS" },
  "config": { ... },
  "me": null
}
```

#### Criar com Início Adiado
```json
{
  "name": "default",
  "start": false
}
```

#### Listar Sessões
```http
GET /api/sessions           # sessões ativas
GET /api/sessions?all=true  # todas, incluindo STOPPED
```

#### Obter Sessão
```http
GET /api/sessions/{session}
```

Resposta:
```json
{
  "name": "default",
  "status": "WORKING",
  "config": { ... },
  "me": {
    "id": "79111111111@c.us",
    "pushName": "WAHA"
  },
  "engine": { "engine": "NOWEB" }
}
```

#### Atualizar Sessão
```http
PUT /api/sessions/{session}
```
> ⚠️ Se não estiver em `STOPPED`, a sessão será reiniciada com a nova config.

#### Controle de Sessão

```http
POST /api/sessions/{session}/start    # Iniciar (idempotente)
POST /api/sessions/{session}/stop     # Parar (NÃO faz logout)
POST /api/sessions/{session}/restart  # Reiniciar
POST /api/sessions/{session}/logout   # Logout (remove auth, mantém config)
DELETE /api/sessions/{session}        # Deletar (logout + remove config)
```

#### Obter Info da Conta
```http
GET /api/sessions/{session}/me
```

### 4.4 Session Config — Estrutura Completa

```json
{
  "name": "default",
  "config": {
    "debug": false,
    "noweb": {
      "store": {
        "enabled": true,
        "fullSync": false
      }
    },
    "webjs": {
      "tagsEventsOn": false
    },
    "gows": {
      "storage": {
        "messages": true,
        "groups": true,
        "chats": true,
        "labels": true
      }
    },
    "client": {
      "deviceName": "MyApp",
      "browserName": "Chrome"
    },
    "metadata": {
      "user.id": "123",
      "user.email": "email@example.com"
    },
    "ignore": {
      "status": false,
      "groups": false,
      "channels": false,
      "broadcast": false
    },
    "webhooks": [
      {
        "url": "https://webhook.site/...",
        "events": ["message"],
        "hmac": { "key": "your-secret-key" },
        "customHeaders": [
          { "name": "X-My-Header", "value": "Value" }
        ],
        "retries": {
          "policy": "constant",
          "delaySeconds": 2,
          "attempts": 15
        }
      }
    ],
    "proxy": {
      "server": "localhost:3128",
      "username": "username",
      "password": "P@ssw0rd"
    }
  }
}
```

#### config.ignore — Filtros de Eventos

| Campo | Filtra |
|---|---|
| `ignore.status` | Mensagens de Status/Stories (`status@broadcast`) |
| `ignore.groups` | Grupos (`*@g.us`) |
| `ignore.channels` | Canais/Newsletters (`*@newsletter`) |
| `ignore.broadcast` | Broadcasts (`*@broadcast`, exceto status) |

> Filtra eventos de webhook e escrita no banco (GOWS/NOWEB). **Não** filtra envio de mensagens.

#### config.metadata

Armazena dados arbitrários key-value na sessão. Disponível em:
- Resposta de `GET /api/sessions`
- Payload de eventos (webhooks/websockets)
- Dashboard (busca por metadata)

```json
{
  "metadata": {
    "tenant.id": "abc123",
    "user.email": "user@company.com"
  }
}
```

---

## 5. Autenticação de Sessão

### 5.1 QR Code

O QR code expira: 60s o primeiro, 20s os subsequentes (máx. 6 QRs antes de ir para `FAILED`).

```http
GET /api/{session}/auth/qr                        # imagem binária (PNG)
GET /api/{session}/auth/qr?format=image           # imagem binária
GET /api/{session}/auth/qr?format=raw             # valor raw do QR
```

Com header `Accept: application/json`:
```json
{
  "mimetype": "image/png",
  "data": "base64-encoded-data"
}
```

Com `format=raw`:
```json
{
  "value": "valor-para-gerar-qr-code"
}
```

> **Regra geral**: ao receber `session.status` com `SCAN_QR_CODE`, buscar novo QR imediatamente pois ele mudou.

### 5.2 Pairing Code (Código de Pareamento)

```http
POST /api/{session}/auth/request-code

{
  "phoneNumber": "12132132130"
}
```

Resposta:
```json
{
  "code": "ABCD-ABCD"
}
```

> ⚠️ Sempre implemente QR code como fallback — o pairing code nem sempre está disponível.  
> ⚠️ Pairing code falha se `deviceName` customizado estiver definido.

### 5.3 Screenshot da Sessão

```http
GET /api/screenshot?session=default               # imagem binária
GET /api/screenshot?session=default               # base64 (com Accept: application/json)
```

---

## 6. Envio de Mensagens

### 6.1 Campos Comuns

| Campo | Formato | Descrição |
|---|---|---|
| `session` | `"default"` | Nome da sessão |
| `chatId` | `"123@c.us"` | Destino da mensagem |
| `reply_to` | message ID | Responder a uma mensagem |

### 6.2 Formatos de chatId

| Formato | Tipo |
|---|---|
| `12132132130@c.us` | Usuário (número internacional sem `+`) |
| `123123123@s.whatsapp.net` | ID interno GOWS/NOWEB (converter para `@c.us`) |
| `123123123@lid` | ID oculto (comunidades) |
| `12312312123133@g.us` | Grupo |
| `12312312123133@newsletter` | Canal/Newsletter |
| `status@broadcast` | Status/Stories |

> ⚠️ Números brasileiros pré-2012: usar o campo `chatId` retornado por `GET /api/contacts/check-exists`.

### 6.3 Enviar Texto

```http
POST /api/sendText

{
  "session": "default",
  "chatId": "12132132130@c.us",
  "text": "Hi there!",
  "linkPreview": true,
  "linkPreviewHighQuality": true,
  "reply_to": "false_11111111111@c.us_AAAA",
  "mentions": ["2132132130@c.us"]
}
```

Mencionar todos em um grupo:
```json
{
  "mentions": ["all"]
}
```

### 6.4 Enviar Imagem

```http
POST /api/sendImage

{
  "session": "default",
  "chatId": "11111111111@c.us",
  "file": {
    "mimetype": "image/jpeg",
    "url": "https://example.com/image.jpg",
    "filename": "image.jpeg"
  },
  "caption": "Legenda da imagem"
}
```

> **Formato**: WhatsApp funciona melhor com JPEG. Converter antes com `ffmpeg -i input.png -q:v 2 output.jpg`.

### 6.5 Enviar Áudio/Voz

```http
POST /api/sendVoice

{
  "session": "default",
  "chatId": "11111111111@c.us",
  "file": {
    "mimetype": "audio/ogg; codecs=opus",
    "url": "https://example.com/voice.opus"
  },
  "convert": false
}
```

> **Formato**: WhatsApp aceita apenas OGG com codec OPUS.  
> Se `convert: true`, o WAHA converte automaticamente.  
> Converter manualmente: `ffmpeg -i input.mp3 -c:a libopus -b:a 32k -ar 48000 -ac 1 output.opus`

**Converter via API:**
```http
POST /api/{SESSION}/media/convert/voice

{
  "url": "https://example.com/voice.mp3"
}
```

### 6.6 Enviar Vídeo

```http
POST /api/sendVideo

{
  "session": "default",
  "chatId": "11111111111@c.us",
  "caption": "Vídeo",
  "asNote": false,
  "file": {
    "mimetype": "video/mp4",
    "filename": "video.mp4",
    "url": "https://example.com/video.mp4"
  },
  "convert": false
}
```

> **Formato**: MP4 com libx264. Converter: `ffmpeg -i input.mp4 -c:v libx264 -map 0 -movflags +faststart output.mp4`  
> `asNote: true` envia como vídeo circular ("video note").  
> Para receber vídeos no WEBJS, usar imagem `:chrome`.

**Converter via API:**
```http
POST /api/{SESSION}/media/convert/video
```

### 6.7 Enviar Arquivo

```http
POST /api/sendFile

{
  "session": "default",
  "chatId": "11111111111@c.us",
  "caption": "Documento",
  "file": {
    "mimetype": "application/pdf",
    "filename": "document.pdf",
    "url": "https://example.com/file.pdf"
  }
}
```

### 6.8 Enviar Enquete (Poll)

```http
POST /api/sendPoll

{
  "session": "default",
  "chatId": "123123123@c.us",
  "poll": {
    "name": "Como você está?",
    "options": ["Ótimo!", "Bem!", "Ok!"],
    "multipleAnswers": false
  }
}
```

### 6.9 Enviar Lista (List Message)

```http
POST /api/sendList

{
  "session": "default",
  "chatId": "11111111111@c.us",
  "message": {
    "title": "Menu",
    "description": "Escolha uma opção",
    "footer": "Obrigado!",
    "button": "Escolher",
    "sections": [
      {
        "title": "Principal",
        "rows": [
          { "title": "Opção 1", "rowId": "option1" },
          { "title": "Opção 2", "rowId": "option2" }
        ]
      }
    ]
  }
}
```

> ⚠️ List Messages são frágeis e podem parar de funcionar. Usar Polls como fallback.  
> ⚠️ Apenas para chats diretos (1:1).

### 6.10 Enviar Localização

```http
POST /api/sendLocation

{
  "chatId": "11111111111@c.us",
  "latitude": -23.5505,
  "longitude": -46.6333,
  "title": "Nosso escritório",
  "session": "default"
}
```

### 6.11 Enviar Contato (vCard)

```http
POST /api/sendContactVcard

{
  "session": "default",
  "chatId": "79111111@c.us",
  "contacts": [
    {
      "fullName": "John Doe",
      "organization": "Company",
      "phoneNumber": "+91 11111 11111",
      "whatsappId": "911111111111"
    }
  ]
}
```

### 6.12 Encaminhar Mensagem

```http
POST /api/forwardMessage

{
  "chatId": "11111111111@c.us",
  "messageId": "false_11111111111@c.us_AAAA",
  "session": "default"
}
```

### 6.13 Editar Mensagem

```http
PUT /api/{session}/chats/{chatId}/messages/{messageId}

{
  "text": "Texto editado",
  "linkPreview": true
}
```

> URL-encode `@` como `%40` em `chatId` e `messageId`.

### 6.14 Deletar Mensagem

```http
DELETE /api/{session}/chats/{chatId}/messages/{messageId}
```

### 6.15 Reações

```http
PUT /api/reaction

{
  "messageId": "false_11111111111@c.us_AAAA",
  "reaction": "👍",
  "session": "default"
}
```

Remover reação: `"reaction": ""`

### 6.16 Marcar/Desmarcar Mensagem

```http
PUT /api/star

{
  "messageId": "false_71111111111@c.us_AAAA",
  "chatId": "71111111111@c.us",
  "star": true,
  "session": "default"
}
```

### 6.17 Marcar como Lido (Send Seen)

```http
POST /api/sendSeen

{
  "session": "default",
  "chatId": "11111111111@c.us"
}
```

Para NOWEB/GOWS com IDs específicos:
```json
{
  "session": "default",
  "chatId": "11111111111@c.us",
  "messageIds": ["false_11111111111@c.us_AAAA"]
}
```

### 6.18 Enviar Evento (Event Message)

```http
POST /api/{SESSION}/events

{
  "chatId": "12132132130@c.us",
  "event": {
    "title": "Team Meeting",
    "description": "Monthly sync",
    "location": "Conference Room A",
    "startTime": "2026-12-15T10:00:00Z",
    "endTime": "2026-12-15T11:00:00Z"
  }
}
```

### 6.19 Link Preview Customizado (Plus)

```http
POST /api/send/link-custom-preview

{
  "session": "default",
  "chatId": "11111111111@c.us",
  "text": "Veja isso! https://github.com/",
  "linkPreviewHighQuality": true,
  "preview": {
    "url": "https://github.com/",
    "title": "Título customizado",
    "description": "Descrição customizada",
    "image": {
      "url": "https://example.com/preview.jpg"
    }
  }
}
```

---

## 7. Recebimento de Mensagens

### 7.1 Métodos de Recebimento

1. **Webhooks** (recomendado): configurar na sessão, WAHA faz POST para seu endpoint
2. **WebSockets**: conexão persistente `ws://localhost:3000/ws`
3. **API Poll** (não recomendado para produção):
   ```http
   GET /api/messages?chatId=11111111111%40c.us&limit=100&session=default
   GET /api/{session}/chats/{chatId}/messages/{messageId}?downloadMedia=true
   ```

### 7.2 Estrutura de Mensagem Recebida

```json
{
  "event": "message",
  "session": "default",
  "payload": {
    "id": "true_11111111111@c.us_AAAAAAAAAAAAAAAA",
    "timestamp": 1667561485,
    "from": "11111111111@c.us",
    "fromMe": true,
    "source": "app",
    "to": "11111111111@c.us",
    "body": "Hi there!",
    "hasMedia": false,
    "ack": 1,
    "ackName": "SERVER",
    "vCards": [],
    "replyTo": null,
    "_data": { ... }
  }
}
```

### 7.3 Mensagem com Mídia

```json
{
  "payload": {
    "hasMedia": true,
    "media": {
      "url": "http://localhost:3000/api/files/true_111...jpg",
      "mimetype": "image/jpeg",
      "filename": null,
      "error": null
    }
  }
}
```

Baixar mídia:
```bash
curl -H "X-Api-Key: yoursecretkey" \
    -O http://localhost:3000/api/files/true_111...jpg
```

### 7.4 Campo `replyTo`

```json
{
  "replyTo": {
    "id": "false_22222222@c.us_AAAA",
    "participant": "22222222222@c.us",
    "body": "Mensagem original",
    "hasMedia": true,
    "media": { ... }
  }
}
```

---

## 8. Eventos (Events)

### 8.1 Todos os Eventos Disponíveis

| Evento | Trigger |
|---|---|
| `session.status` | Mudança de status da sessão |
| `message` | Nova mensagem recebida |
| `message.any` | Qualquer criação de mensagem (incluindo próprias) |
| `message.reaction` | Reação a mensagem |
| `message.ack` | Confirmação de entrega/leitura |
| `message.ack.group` | ACK em grupo por participante |
| `message.waiting` | "Aguardando esta mensagem" |
| `message.edited` | Mensagem editada |
| `message.revoked` | Mensagem apagada |
| `chat.archive` | Chat arquivado/desarquivado |
| `group.v2.join` | Entrou/foi adicionado a grupo |
| `group.v2.leave` | Saiu/foi removido de grupo |
| `group.v2.participants` | Mudanças de participantes no grupo |
| `group.v2.update` | Info do grupo atualizada |
| `presence.update` | Status de presença (online/typing/etc) |
| `poll.vote` | Voto em enquete |
| `poll.vote.failed` | Falha ao decifrar voto |
| `event.response` | Resposta a Event Message (GOING/NOT_GOING/MAYBE) |
| `event.response.failed` | Falha ao decifrar resposta de evento |
| `label.upsert` | Label criada/atualizada |
| `label.deleted` | Label deletada |
| `label.chat.added` | Label adicionada a chat |
| `label.chat.deleted` | Label removida de chat |
| `call.received` | Chamada recebida |
| `call.accepted` | Chamada aceita |
| `call.rejected` | Chamada rejeitada |
| `engine.event` | Evento interno de baixo nível do engine |

> **Nota**: `events=*` não inclui `engine.event`. Usar `events=*&events=engine.event` para incluir todos.

### 8.2 Estrutura Base do Payload de Evento

```json
{
  "id": "evt_1111111111111111111111111111",
  "timestamp": 1741249702485,
  "event": "message",
  "session": "default",
  "metadata": {
    "user.id": "123",
    "user.email": "email@example.com"
  },
  "me": {
    "id": "71111111111@c.us",
    "pushName": "~"
  },
  "payload": { ... },
  "environment": {
    "tier": "PLUS",
    "version": "2026.4.3"
  },
  "engine": "WEBJS"
}
```

### 8.3 session.status

```json
{
  "event": "session.status",
  "payload": {
    "status": "WORKING",
    "statuses": [
      { "status": "STOPPED", "timestamp": 1700000001000 },
      { "status": "STARTING", "timestamp": 1700000002000 },
      { "status": "WORKING", "timestamp": 1700000003000 }
    ]
  }
}
```

### 8.4 message.ack — Status de Confirmação

| `ackName` | `ack` | Significado |
|---|---|---|
| `ERROR` | -1 | Erro no envio |
| `PENDING` | 0 | Pendente |
| `SERVER` | 1 | Entregue ao servidor |
| `DEVICE` | 2 | Entregue ao dispositivo |
| `READ` | 3 | Lida pelo destinatário |
| `PLAYED` | 4 | Reproduzida (áudio/vídeo) |

### 8.5 presence.update — Presenças

```json
{
  "payload": {
    "id": "111111111111111111@g.us",
    "presences": [
      {
        "participant": "11111111111@c.us",
        "lastKnownPresence": "typing",
        "lastSeen": null
      }
    ]
  }
}
```

Estados possíveis: `online`, `offline`, `typing`, `recording`, `paused`

### 8.6 group.v2.participants — Papéis

Tipos de evento (`type`): `join`, `leave`, `promote`, `demote`

Roles: `left`, `participant`, `admin`, `superadmin`

---

## 9. Webhooks

### 9.1 Configuração por Sessão

```json
{
  "name": "default",
  "config": {
    "webhooks": [
      {
        "url": "https://your-server.com/webhook",
        "events": ["message", "session.status"],
        "hmac": {
          "key": "your-secret-key"
        },
        "customHeaders": [
          { "name": "X-Tenant-ID", "value": "abc123" }
        ],
        "retries": {
          "policy": "exponential",
          "delaySeconds": 2,
          "attempts": 15
        }
      }
    ]
  }
}
```

### 9.2 Configuração Global (Variáveis de Ambiente)

```bash
WHATSAPP_HOOK_URL=https://webhook.site/...
WHATSAPP_HOOK_EVENTS=message,message.any,session.status
WHATSAPP_HOOK_HMAC_KEY=your-secret-key
WHATSAPP_HOOK_RETRIES_POLICY=linear
WHATSAPP_HOOK_RETRIES_DELAY_SECONDS=2
WHATSAPP_HOOK_RETRIES_ATTEMPTS=4
WHATSAPP_HOOK_CUSTOM_HEADERS=X-Header-1:Value1;X-Header-2:Value2
```

> A config global NÃO aparece em `session.config`.

### 9.3 Políticas de Retry

| Policy | Comportamento |
|---|---|
| `constant` | Mesmo delay: `2s, 2s, 2s, 2s` |
| `linear` | Linear: `2s, 4s, 6s, 8s` |
| `exponential` | Exponencial com 20% jitter: `2s, 4.1s, 8.4s, 16.3s` |

### 9.4 Headers HTTP Enviados pelo WAHA

| Header | Descrição |
|---|---|
| `X-Webhook-Request-Id` | ID único da requisição |
| `X-Webhook-Timestamp` | Unix timestamp em ms |
| `X-Webhook-Hmac` | HMAC SHA512 do body (quando configurado) |
| `X-Webhook-Hmac-Algorithm` | `sha512` |

### 9.5 Autenticação HMAC

```python
import hmac
import hashlib

def verify_webhook(body: bytes, received_hmac: str, secret_key: str) -> bool:
    expected = hmac.new(
        secret_key.encode(),
        body,
        hashlib.sha512
    ).hexdigest()
    return hmac.compare_digest(expected, received_hmac)
```

---

## 10. WebSockets

### 10.1 Conexão

```
ws://localhost:3000/ws
```

Parâmetros de query:
- `session` — nome da sessão ou `*` para todas
- `events` — eventos desejados ou `*` para todos (múltiplos: `&events=message&events=session.status`)
- `x-api-key` — chave de autenticação

### 10.2 Exemplos de Conexão

```bash
# Todos os eventos de todas as sessões
websocat -E ws://localhost:3000/ws?session=*&events=*

# Eventos específicos
websocat -E ws://localhost:3000/ws?session=*&events=session.status&events=message

# Com autenticação
websocat -E ws://localhost:3000/ws?x-api-key=yoursecretkey

# SSL
websocat -E wss://your-server.com/ws?x-api-key=yoursecretkey
```

### 10.3 Exemplo JavaScript

```javascript
const apiKey = 'yoursecretkey';
const baseUrl = 'ws://localhost:3000/ws';
const session = '*';
const events = ['session.status', 'message'];

const params = new URLSearchParams({ 'x-api-key': apiKey, session });
events.forEach(e => params.append('events', e));

const socket = new WebSocket(`${baseUrl}?${params}`);

socket.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Evento recebido:', data.event, data.payload);
};

socket.onopen = () => console.log('WebSocket conectado');
socket.onerror = (err) => console.error('Erro WebSocket:', err);
socket.onclose = () => console.log('WebSocket desconectado');
```

---

## 11. Storages (Armazenamento)

### 11.1 Tipos de Storage

| Tipo | Storage | Core | Plus |
|---|---|---|---|
| Local - Sessões | ✔️ | ✔️ | ✔️ |
| Local - Mídia | ✔️ | ✔️ | ✔️ |
| PostgreSQL - Sessões | ➕ | — | ✔️ |
| PostgreSQL - Mídia | ➕ | — | ✔️ |
| S3 - Mídia | ➕ | — | ✔️ |
| MongoDB - Sessões | ⚠️ Depreciado | — | ✔️ |

### 11.2 Storage de Sessões

#### Local (Padrão)

```yaml
# docker-compose.yaml
services:
  waha:
    image: devlikeapro/waha-plus
    volumes:
      - ./.sessions:/app/.sessions
    ports:
      - "127.0.0.1:3000:3000"
```

```bash
WAHA_LOCAL_STORE_BASE_DIR=/app/.sessions
```

#### PostgreSQL

```yaml
services:
  waha:
    image: devlikeapro/waha-plus
    environment:
      - WHATSAPP_SESSIONS_POSTGRESQL_URL=postgres://postgres:postgres@postgres:5432/postgres?sslmode=disable
    depends_on:
      - postgres

  postgres:
    image: postgres:17
    environment:
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=postgres
      - POSTGRES_DB=postgres
    command: postgres -c "max_connections=3000"
    volumes:
      - postgres_data:/var/lib/postgresql/data
```

### 11.3 Storage de Mídia

#### Local

```yaml
environment:
  - WHATSAPP_FILES_FOLDER=/app/.media
  - WHATSAPP_FILES_LIFETIME=0     # 0 = sem expiração; padrão: 180s
  - WHATSAPP_DOWNLOAD_MEDIA=true
  - WHATSAPP_FILES_MIMETYPES=audio,image  # filtrar por tipo
volumes:
  - ./.media:/app/.media
```

#### S3 / MinIO

```yaml
environment:
  - WAHA_MEDIA_STORAGE=S3
  - WAHA_S3_REGION=us-east-1
  - WAHA_S3_BUCKET=waha-media
  - WAHA_S3_ACCESS_KEY_ID=minioadmin
  - WAHA_S3_SECRET_ACCESS_KEY=minioadmin
  - WAHA_S3_ENDPOINT=http://minio:9000          # omitir para AWS S3
  - WAHA_S3_FORCE_PATH_STYLE=True               # omitir para AWS S3
  - WAHA_S3_PROXY_FILES=False                   # False = pre-signed URLs
```

Metadata S3 por arquivo:
- `X-Amz-Meta-Waha-Session` — nome da sessão
- `X-Amz-Meta-Waha-Message-Id` — ID da mensagem
- `X-Amz-Meta-Waha-Media-File-Name` — nome do arquivo original

#### PostgreSQL para Mídia

```yaml
environment:
  - WAHA_MEDIA_STORAGE=POSTGRESQL
  - WAHA_MEDIA_POSTGRESQL_URL=postgres://postgres:postgres@postgres:5432/postgres?sslmode=disable
```

### 11.4 Namespace de Storage

WAHA cria bancos separados por namespace:

```
waha_{namespace}                    # config, API keys, apps
waha_{session_namespace}_{session}  # dados específicos da sessão
```

Estrutura local:
```
.sessions/
├── all/                      # WAHA_NAMESPACE=all
│   └── waha.sqlite3
├── webjs/                    # WAHA_SESSION_NAMESPACE=webjs
│   ├── default/
│   └── session-2/
└── noweb/
    └── default/
```

### 11.5 Multi-Worker com Banco Compartilhado

```yaml
services:
  waha-worker-1:
    environment:
      - WAHA_WORKER_ID=worker-1
      - WHATSAPP_SESSIONS_POSTGRESQL_URL=postgres://...

  waha-worker-2:
    environment:
      - WAHA_WORKER_ID=worker-2
      - WHATSAPP_SESSIONS_POSTGRESQL_URL=postgres://...
```

> ⚠️ `WAHA_WORKER_ID` deve ser único por worker quando compartilhando banco.

---

## 12. Segurança

### 12.1 Configuração Rápida Segura

```bash
# Gerar secrets
uuidgen | tr -d '-'  # → 6c35dcbf31914c65a90f29e2ca1840d2
```

```env
WAHA_API_KEY=yoursecretkey
WAHA_API_KEY_PLAIN=yoursecretkey
WAHA_DASHBOARD_USERNAME=admin
WAHA_DASHBOARD_PASSWORD=yoursecretpassword
WHATSAPP_SWAGGER_USERNAME=admin
WHATSAPP_SWAGGER_PASSWORD=yoursecretpassword
```

### 12.2 API Key com Hash SHA512 (Recomendado)

```bash
# 1. Gerar API Key
uuidgen | tr -d '-'
# → 00000000000000000000000000000000

# 2. Gerar hash SHA512
echo -n "00000000000000000000000000000000" | shasum -a 512
# → 98b6d128...24648 -
```

```env
# Armazenar apenas o hash
WAHA_API_KEY=sha512:98b6d128...24648
```

Uso: enviar `X-Api-Key: 00000000000000000000000000000000` nas requisições.

### 12.3 Usar a API Key

```bash
# Header HTTP (recomendado)
curl -H 'X-Api-Key: yoursecretkey' http://localhost:3000/api/sessions

# Query parameter (apenas para casos sem acesso a headers, ex: <img> tags)
<img src="http://localhost:3000/api/files/...jpg?x-api-key=your-key">
```

> ⚠️ Nunca use admin key em URLs — aparecem em logs, histórico de browser e headers Referer.

### 12.4 Excluir Paths da Autenticação

```env
WHATSAPP_API_KEY_EXCLUDE_PATH=health,ping,api/files/(.*)
```

### 12.5 Proteção do Dashboard

```env
WAHA_DASHBOARD_ENABLED=true
WAHA_DASHBOARD_USERNAME=admin
WAHA_DASHBOARD_PASSWORD=strongpassword
```

### 12.6 Proteção do Swagger

```env
WHATSAPP_SWAGGER_ENABLED=true
WHATSAPP_SWAGGER_USERNAME=admin
WHATSAPP_SWAGGER_PASSWORD=strongpassword
```

### 12.7 HTTPS

Usar Nginx (ou outro reverse proxy) para terminação TLS. Não expor WAHA diretamente na internet.

```nginx
server {
    listen 443 ssl;
    server_name waha.example.com;

    ssl_certificate     /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header Host $host;
        # WebSocket support
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

### 12.8 Desabilitar Segurança (NÃO Recomendado)

```env
WAHA_API_KEY=
WAHA_NO_API_KEY=True
WAHA_DASHBOARD_PASSWORD=
WAHA_DASHBOARD_NO_PASSWORD=True
WHATSAPP_SWAGGER_PASSWORD=
WHATSAPP_SWAGGER_NO_PASSWORD=True
```

---

## 13. Configuração por Variáveis de Ambiente

### 13.1 Servidor HTTP

```env
WHATSAPP_API_PORT=3000
WHATSAPP_API_HOSTNAME=localhost
WHATSAPP_API_SCHEMA=https
WAHA_BASE_URL=https://waha.example.com
WAHA_PUBLIC_URL=https://waha.example.com
TZ=America/Sao_Paulo
WAHA_DEBUG_MODE=false
```

### 13.2 Logging

```env
WAHA_LOG_FORMAT=PRETTY        # PRETTY | JSON
WAHA_LOG_LEVEL=info           # error | warn | info | debug | trace
WAHA_HTTP_LOG_LEVEL=info      # nível do log de requests HTTP
DEBUG=1                        # atalho para WAHA_LOG_LEVEL=debug
```

### 13.3 Sessions

```env
WHATSAPP_DEFAULT_ENGINE=WEBJS
WAHA_AUTO_START_DELAY_SECONDS=0       # delay entre reinícios de sessão
WAHA_PRINT_QR=True                    # imprimir QR no console
WAHA_WORKER_ID=waha1
WAHA_WORKER_RESTART_SESSIONS=True     # reiniciar sessões ao reiniciar worker
WHATSAPP_RESTART_ALL_SESSIONS=False   # reiniciar TODAS sessões no boot
WHATSAPP_START_SESSION=session1,session2  # iniciar sessões específicas no boot
WAHA_CLIENT_DEVICE_NAME=WAHA
WAHA_CLIENT_BROWSER_NAME=Chrome
WAHA_NAMESPACE=all
WAHA_SESSION_NAMESPACE=webjs          # avançado — não alterar sem necessidade
```

### 13.4 Sessions — Ignorar Tipos de Chat

```env
WAHA_SESSION_CONFIG_IGNORE_STATUS=false
WAHA_SESSION_CONFIG_IGNORE_GROUPS=false
WAHA_SESSION_CONFIG_IGNORE_CHANNELS=false
WAHA_SESSION_CONFIG_IGNORE_BROADCAST=false
```

### 13.5 Presença Automática

```env
WAHA_PRESENCE_AUTO_ONLINE=True
WAHA_PRESENCE_AUTO_ONLINE_DURATION_SECONDS=25
```

### 13.6 Storage de Sessões

```env
# Local
WAHA_LOCAL_STORE_BASE_DIR=/app/.sessions
WAHA_SQLITE_ENGINE=sqlite3              # sqlite3 | better-sqlite3

# PostgreSQL
WHATSAPP_SESSIONS_POSTGRESQL_URL=postgres://user:pass@host:5432/db?sslmode=disable

# MongoDB (depreciado)
WHATSAPP_SESSIONS_MONGO_URL=mongodb://user:password@host:27017/
```

### 13.7 Storage de Mídia

```env
# Local
WHATSAPP_FILES_FOLDER=/tmp/whatsapp-files
WHATSAPP_FILES_LIFETIME=180             # segundos; 0 = desabilitar expiração
WHATSAPP_DOWNLOAD_MEDIA=true
WHATSAPP_FILES_MIMETYPES=audio,image/png  # filtrar tipos

# S3
WAHA_MEDIA_STORAGE=S3
WAHA_S3_REGION=us-east-1
WAHA_S3_BUCKET=waha
WAHA_S3_ACCESS_KEY_ID=key
WAHA_S3_SECRET_ACCESS_KEY=secret
WAHA_S3_ENDPOINT=http://minio:9000
WAHA_S3_FORCE_PATH_STYLE=True
WAHA_S3_PROXY_FILES=False

# PostgreSQL
WAHA_MEDIA_STORAGE=POSTGRESQL
WAHA_MEDIA_POSTGRESQL_URL=postgres://user:pass@host:5432/db
```

### 13.8 Proxy

```env
WHATSAPP_PROXY_SERVER=host:3128
WHATSAPP_PROXY_SERVER_USERNAME=user
WHATSAPP_PROXY_SERVER_PASSWORD=pass
WHATSAPP_PROXY_SERVER_LIST=host1:3128,host2:3128   # round-robin
WHATSAPP_PROXY_SERVER_INDEX_PREFIX=proxy-           # prefixo para seleção por nome de sessão
```

### 13.9 Swagger

```env
WHATSAPP_SWAGGER_ENABLED=true
WHATSAPP_SWAGGER_USERNAME=admin
WHATSAPP_SWAGGER_PASSWORD=admin
WHATSAPP_SWAGGER_CONFIG_ADVANCED=false
WHATSAPP_SWAGGER_TITLE=My WhatsApp API
WHATSAPP_SWAGGER_DESCRIPTION=API de WhatsApp para meu serviço
```

### 13.10 Apps (Plus)

```env
WAHA_APPS_ENABLED=True
WAHA_APPS_ON=calls,chatwoot
WAHA_APPS_OFF=chatwoot
REDIS_URL=redis://:redis@redis:6379
WAHA_API_KEY_PLAIN=yoursecretkey

# Jobs
WAHA_APPS_JOBS_CONCURRENCY=50
WAHA_APPS_JOBS_ATTEMPTS=3
WAHA_APPS_JOBS_BACKOFF_TYPE=exponential
WAHA_APPS_JOBS_BACKOFF_DELAY=1000
```

### 13.11 Health Check (Plus)

```env
WHATSAPP_HEALTH_MEDIA_FILES_THRESHOLD_MB=100
WHATSAPP_HEALTH_SESSIONS_FILES_THRESHOLD_MB=100
WHATSAPP_HEALTH_MONGODB_TIMEOUT=5000
```

---

## 14. API Keys (Chaves de API)

### 14.1 Tipos de Keys

| Tipo | Acesso | Uso |
|---|---|---|
| Admin (`isAdmin: true`) | Todas as sessões, todas as operações | Backend principal |
| Session (`isAdmin: false`) | Sessão específica, escopos limitados | Frontend, integrações |

### 14.2 Escopos de Session Key

| Escopo | Padrão | Descrição |
|---|---|---|
| `read` | `true` | Ler mensagens, contatos, chats, grupos |
| `send` | `true` | Enviar mensagens, gerenciar entidades |
| `control` | `true` | Ciclo de vida da sessão (start/stop/restart/logout/auth) |
| `setting` | `true` | Atualizar configurações da sessão |
| `app` | `true` | Gerenciar apps |
| `delete` | `false` | Deletar sessão |

> Escopos só se aplicam a keys de sessão. Admin keys têm acesso total sempre.

### 14.3 API de Keys

```http
# Listar
GET /api/keys

# Criar — Admin Key
POST /api/keys
{
  "isAdmin": true,
  "session": null,
  "isActive": true
}

# Criar — Session Key (read-only)
POST /api/keys
{
  "isAdmin": false,
  "session": "default",
  "isActive": true,
  "actions": {
    "read": true,
    "send": false,
    "control": false,
    "setting": false,
    "app": false,
    "delete": false
  }
}

# Atualizar
PUT /api/keys/{id}

# Deletar
DELETE /api/keys/{id}
```

---

## 15. Recursos Adicionais da API

### 15.1 Chats

```http
GET  /api/{session}/chats                      # listar chats
GET  /api/{session}/chats/{chatId}/messages    # mensagens do chat
GET  /api/{session}/chats/{chatId}             # info do chat
POST /api/{session}/chats/{chatId}/read        # marcar como lido
DELETE /api/{session}/chats/{chatId}           # deletar chat
```

### 15.2 Contatos

```http
GET  /api/contacts?session=default                    # listar contatos
GET  /api/contacts/check-exists?phone=12132&session=default  # verificar existência
GET  /api/contacts/{contactId}?session=default        # info do contato
GET  /api/contacts/{contactId}/about?session=default  # sobre/status
GET  /api/contacts/{contactId}/profile-picture        # foto de perfil
```

### 15.3 Grupos

```http
POST   /api/{session}/groups                          # criar grupo
GET    /api/{session}/groups                          # listar grupos
GET    /api/{session}/groups/{groupId}                # info do grupo
PUT    /api/{session}/groups/{groupId}                # atualizar grupo
DELETE /api/{session}/groups/{groupId}                # sair/deletar
GET    /api/{session}/groups/{groupId}/participants   # participantes
POST   /api/{session}/groups/{groupId}/participants/add
POST   /api/{session}/groups/{groupId}/participants/remove
POST   /api/{session}/groups/{groupId}/participants/promote
POST   /api/{session}/groups/{groupId}/participants/demote
GET    /api/{session}/groups/{groupId}/invite-code
```

### 15.4 Canais (Channels/Newsletter)

```http
GET  /api/{session}/channels           # listar canais
GET  /api/{session}/channels/{id}      # info do canal
POST /api/{session}/channels/{id}/follow
POST /api/{session}/channels/{id}/unfollow
```

### 15.5 Labels (WhatsApp Business)

```http
GET  /api/{session}/labels             # listar labels
POST /api/{session}/labels             # criar label
GET  /api/{session}/labels/{labelId}/chats   # chats por label
POST /api/{session}/labels/{labelId}/chats/{chatId}   # adicionar label
DELETE /api/{session}/labels/{labelId}/chats/{chatId} # remover label
```

### 15.6 Status (Stories)

```http
GET  /api/{session}/status             # ver status de contatos
POST /api/{session}/status/text        # postar status texto
POST /api/{session}/status/image       # postar status imagem
POST /api/{session}/status/voice       # postar status voz
POST /api/{session}/status/video       # postar status vídeo
```

### 15.7 Presença

```http
POST /api/presence?session=default    # atualizar presença (online/offline/typing)
POST /api/{session}/presence/subscribe?chatId=...  # subscrever presença de chat
```

### 15.8 Perfil

```http
GET  /api/profile?session=default     # info do perfil
PUT  /api/profile/name?session=default        # atualizar nome
PUT  /api/profile/status?session=default      # atualizar status
PUT  /api/profile/picture?session=default     # atualizar foto
DELETE /api/profile/picture?session=default   # remover foto
```

### 15.9 Enquetes (Polls)

```http
POST /api/sendPoll      # enviar enquete
POST /api/sendPollVote  # votar em enquete
```

### 15.10 Chamadas (Calls)

```http
# Rejeitar chamadas via Apps API (configurável por sessão)
```

### 15.11 Observabilidade

```http
GET /health            # health check (Plus)
GET /ping              # ping simples
GET /api/server/version # versão do servidor
GET /api/server/environment # info do ambiente
```

---

## 16. Apps e Integrações

### 16.1 Apps Disponíveis

| App | Descrição |
|---|---|
| `calls` | Rejeitar/gerenciar chamadas automaticamente |
| `chatwoot` | Integração com Chatwoot CRM |
| `mcp` | MCP Server para AI agents |

### 16.2 Apps API

```http
GET  /api/apps                           # listar apps
POST /api/{session}/apps                 # criar app para sessão
GET  /api/{session}/apps/{appId}         # obter app
PUT  /api/{session}/apps/{appId}         # atualizar app
DELETE /api/{session}/apps/{appId}       # deletar app
```

### 16.3 Configurar App via Sessão

```json
{
  "name": "default",
  "apps": [
    {
      "id": "app_default",
      "app": "calls",
      "enabled": true,
      "config": {
        "dm": {
          "reject": true,
          "message": "Não atendemos chamadas. Envie mensagem de texto!"
        },
        "group": {
          "reject": true,
          "message": "Não atendemos chamadas em grupos."
        }
      }
    }
  ]
}
```

### 16.4 Integrações de Terceiros Suportadas

| Integração | Tipo |
|---|---|
| n8n | Automação de workflow |
| Typebot | Chatbot builder |
| Chatwoot | CRM / suporte ao cliente |
| Live Helper Chat | Chat de suporte |
| Uptime Kuma | Monitoramento |
| Python, Go, Java, Kotlin, PHP, C#, JS/TS | SDKs/exemplos de código |

---

## 17. WAHA Plus vs Core

### 17.1 Diferenças Principais

| Feature | Core | Plus |
|---|---|---|
| Engines (WEBJS, NOWEB, GOWS, WPP) | ✔️ | ✔️ |
| Sessão única por container | ✔️ | ✔️ |
| Múltiplas sessões por container | — | ✔️ |
| Sessões persistentes | — | ✔️ |
| Autostart de sessões | — | ✔️ |
| Storage PostgreSQL | — | ✔️ |
| Storage S3 | — | ✔️ |
| Health Check | — | ✔️ |
| Swagger com autenticação | — | ✔️ |
| Dashboard | — | ✔️ |
| Apps (calls, chatwoot, mcp) | — | ✔️ |
| Link Preview Customizado | — | ✔️ |
| Receber vídeo (WEBJS) | — | ✔️ (`:chrome` image) |

### 17.2 Como Obter o WAHA Plus

Acesso via chave de autenticação no [portal.devlike.pro](https://portal.devlike.pro).

```bash
docker login -u devlikeapro -p {KEY}
docker pull devlikeapro/waha-plus
docker logout
```

---

## 18. Referência de Endpoints

### 18.1 Sessions

| Método | Endpoint | Descrição |
|---|---|---|
| `POST` | `/api/sessions` | Criar sessão |
| `GET` | `/api/sessions` | Listar sessões |
| `GET` | `/api/sessions/{session}` | Obter sessão |
| `PUT` | `/api/sessions/{session}` | Atualizar sessão |
| `DELETE` | `/api/sessions/{session}` | Deletar sessão |
| `POST` | `/api/sessions/{session}/start` | Iniciar sessão |
| `POST` | `/api/sessions/{session}/stop` | Parar sessão |
| `POST` | `/api/sessions/{session}/restart` | Reiniciar sessão |
| `POST` | `/api/sessions/{session}/logout` | Logout da sessão |
| `GET` | `/api/sessions/{session}/me` | Info da conta |
| `GET` | `/api/{session}/auth/qr` | Obter QR code |
| `POST` | `/api/{session}/auth/request-code` | Obter pairing code |
| `GET` | `/api/screenshot?session={session}` | Screenshot |

### 18.2 Mensagens — Envio

| Método | Endpoint | Descrição |
|---|---|---|
| `POST` | `/api/sendText` | Enviar texto |
| `POST` | `/api/sendImage` | Enviar imagem |
| `POST` | `/api/sendVoice` | Enviar áudio/voz |
| `POST` | `/api/sendVideo` | Enviar vídeo |
| `POST` | `/api/sendFile` | Enviar arquivo |
| `POST` | `/api/sendPoll` | Enviar enquete |
| `POST` | `/api/sendPollVote` | Votar em enquete |
| `POST` | `/api/sendList` | Enviar lista |
| `POST` | `/api/sendLocation` | Enviar localização |
| `POST` | `/api/sendContactVcard` | Enviar contato |
| `POST` | `/api/{SESSION}/events` | Enviar evento |
| `POST` | `/api/send/link-custom-preview` | Link preview customizado (Plus) |
| `POST` | `/api/forwardMessage` | Encaminhar mensagem |
| `POST` | `/api/sendSeen` | Marcar como lido |
| `PUT` | `/api/reaction` | Adicionar/remover reação |
| `PUT` | `/api/star` | Marcar/desmarcar mensagem |
| `PUT` | `/api/{session}/chats/{chatId}/messages/{id}` | Editar mensagem |
| `DELETE` | `/api/{session}/chats/{chatId}/messages/{id}` | Deletar mensagem |

### 18.3 Mensagens — Recebimento

| Método | Endpoint | Descrição |
|---|---|---|
| `GET` | `/api/messages?chatId=&session=` | Listar mensagens |
| `GET` | `/api/{session}/chats/{chatId}/messages/{id}` | Mensagem por ID |
| `POST` | `/api/{SESSION}/media/convert/voice` | Converter para voz |
| `POST` | `/api/{SESSION}/media/convert/video` | Converter para vídeo |

### 18.4 Security / Keys

| Método | Endpoint | Descrição |
|---|---|---|
| `GET` | `/api/keys` | Listar API keys |
| `POST` | `/api/keys` | Criar API key |
| `PUT` | `/api/keys/{id}` | Atualizar API key |
| `DELETE` | `/api/keys/{id}` | Deletar API key |

### 18.5 Observabilidade

| Método | Endpoint | Descrição |
|---|---|---|
| `GET` | `/health` | Health check (Plus) |
| `GET` | `/ping` | Ping |
| `GET` | `/api/server/version` | Versão |
| `GET` | `/api/server/environment` | Ambiente |

---

## Notas de Integração com Este Projeto

Este projeto (`wpp-api`) atua como uma camada de negócio sobre o WAHA. Abaixo, os pontos de integração críticos:

### Endpoints Utilizados

```python
# Baseado no código em src/infrastructure/adapters/waha_client.py
# e src/application/use_cases/

# Sessões
POST /api/sessions/{session}/start
GET  /api/sessions/{session}

# Mensagens
POST /api/sendText
POST /api/sendImage
POST /api/sendFile
POST /api/sendVoice

# Chats/Contatos
GET /api/{session}/chats
GET /api/contacts

# Webhooks recebidos (inbound)
# WAHA → POST /webhook/event (endpoint local)
```

### Headers Necessários

```http
X-Api-Key: {WAHA_API_KEY}
Content-Type: application/json
```

### Variáveis de Ambiente do Projeto

```env
# Ver waha.env.example para a lista completa
WAHA_BASE_URL=http://waha:3000
WAHA_API_KEY=yoursecretkey
WHATSAPP_DEFAULT_ENGINE=NOWEB
WHATSAPP_HOOK_URL=http://wpp-api:8000/webhook/event
WHATSAPP_HOOK_EVENTS=message,session.status
```

---

*Documento gerado com base na documentação oficial do WAHA v2026.4.x — https://waha.devlike.pro*
