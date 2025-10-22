# 🚀 WPP API - WhatsApp HTTP API Proxy

API proxy para WhatsApp com funcionalidades avançadas: auto-start automático, ordenação de chats, caching e comunicação em tempo real.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
![Python](https://img.shields.io/badge/python-v3.11-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.95.0-green.svg)
![Redis](https://img.shields.io/badge/redis-7.0-red.svg)

## ✨ Principais Funcionalidades

### 🤖 **Auto-Start Automático**
- ✅ Sessão WAHA inicia automaticamente ao reiniciar API/container
- ✅ Health check inteligente com retry automático
- ✅ Configurável via variáveis de ambiente

### 🔄 **Sistema de Ordenação de Chats**
- ✅ **5 critérios de ordenação:** `smart`, `timestamp`, `unread`, `name`, `pinned`
- ✅ Ordenação inteligente (prioriza não lidas + recentes + fixados)
- ✅ Endpoints: `/api/chats?sort_by=smart&order=desc`

### 🏗️ **Arquitetura Robusta**
- ✅ Cache em memória/Redis para performance
- ✅ WebSocket para tempo real
- ✅ Proxy inteligente para WAHA API

## 📡 Principais Endpoints

### **Chats com Ordenação**
```bash
# Ordenação inteligente (recomendado)
GET /api/chats?sort_by=smart&order=desc

# Mais recentes primeiro
GET /api/default/chats?sort_by=timestamp&order=desc

# Mais mensagens não lidas
GET /api/chats?sort_by=unread&order=desc

# Alfabético A-Z
GET /api/chats?sort_by=name&order=asc
```

### **Configuração Auto-Start**
```bash
# Variáveis de ambiente
WAHA_AUTO_START=true                 # Habilita auto-start
WAHA_AUTO_START_SESSION=default      # Nome da sessão
```

## 📁 Estrutura do Projeto

```
wpp-api/
├── 📂 src/                          # Código fonte principal
│   ├── 📂 application/              # Casos de uso
│   ├── 📂 domain/                   # Entidades e interfaces
│   ├── 📂 infrastructure/           # Adaptadores e implementações
│   ├── 📂 middleware/               # Middlewares
│   └── 📂 presentation/             # Controllers e rotas
├── 📂 tests/                        # Testes automatizados
├── 📂 scripts/                      # Scripts auxiliares
│   ├── auto_start_waha.py          # Auto inicialização WAHA
│   ├── check_waha_status.py        # Verificação de status
│   ├── configure_waha_webhook.py   # Configuração webhooks
│   └── start_waha_session.py       # Iniciar sessão específica
├── 📂 tools/                        # Ferramentas de desenvolvimento
│   ├── debug_waha_picture.py       # Debug de imagens
│   ├── test_sorting_*.py           # Testes de ordenação
│   └── websocket_listener.py       # Listener WebSocket
├── 📂 examples/                     # Exemplos e demos
│   └── websocket_demo.html         # Demo WebSocket HTML
├── 📂 config/                       # Configurações Docker
│   ├── Dockerfile                  # Build da aplicação
│   ├── docker-compose.yml          # Orquestração principal
│   └── docker-compose.memory.yml   # Versão otimizada
└── 📄 README.md                     # Este arquivo
```

## Arquitetura

A solução utiliza dois serviços principais orquestrados com Docker Compose:

1.  **`wpp-api` (Este repositório)**: O serviço FastAPI que atua como um proxy. Ele recebe as requisições, adiciona a chave de API e o nome da sessão (`default`), e as encaminha para a API WAHA.
2.  **`waha`**: A imagem Docker oficial da [WAHA (WhatsApp HTTP API)](https://github.com/devlikeapro/waha), que gerencia a conexão com o WhatsApp Web.

## Pré-requisitos

Antes de começar, certifique-se de que você tem as seguintes ferramentas instaladas:

-   **Python 3.11 ou superior**
-   **Poetry** (para gerenciamento de dependências e ambiente virtual)
-   **Docker e Docker Compose**

## 🔧 Configuração

### 📝 Variáveis de Ambiente

### CORS

Por padrão, a API está configurada para permitir CORS de qualquer origem (allow_origins=["*"], métodos e cabeçalhos liberados). Isso facilita o consumo a partir de aplicações web hospedadas em domínios diferentes durante o desenvolvimento.

Se desejar restringir em produção, defina a variável `CORS_ORIGINS` com uma lista separada por vírgulas (ex.: `https://minhaapp.com,https://admin.minhaapp.com`) e ajuste o middleware para utilizar `settings.CORS_ORIGINS` e `allow_credentials=True` quando apropriado.

### 1. Clonar o Repositório

```bash
git clone https://github.com/seu-usuario/wpp-api.git
cd wpp-api
```

### 2. Configurar Variáveis de Ambiente

A API WAHA requer uma chave de API para autenticação. Esta chave deve ser configurada tanto no serviço `wpp-api` quanto no `waha`.

No arquivo `docker-compose.yml`, localize a variável `WAHA_API_KEY` e defina um valor seguro para ela em ambos os serviços.

```yaml
services:
  wpp-api:
    # ...
    environment:
      - WAHA_API_KEY=sua-chave-de-api-segura

  waha:
    # ...
    environment:
      - WAHA_API_KEY=sua-chave-de-api-segura
```

### 3. Instalar Dependências

Este projeto utiliza Poetry para gerenciar as dependências. Para instalá-las, execute:

```bash
poetry install
```

Isso criará um ambiente virtual e instalará todas as dependências listadas no `pyproject.toml`.

## Como Executar

Você pode executar a aplicação de duas formas: com Docker (recomendado para produção) ou localmente (para desenvolvimento).

### Com Docker (Recomendado)

A forma mais simples de iniciar a aplicação é com Docker Compose.

   ```bash
docker compose up -d --build
```

-   A API estará disponível em: `http://localhost:8000`
-   A documentação interativa (Swagger UI) estará em: `http://localhost:8000/docs`

### Localmente (Para Desenvolvimento)

Para executar a API localmente, você precisará ter o serviço `waha` rodando via Docker.

1.  **Inicie apenas o serviço WAHA:**
   ```bash
    docker compose up -d waha
   ```

2.  **Ative o ambiente virtual:**
   ```bash
    poetry shell
   ```

3.  **Inicie a aplicação FastAPI:**
   ```bash
    uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
    ```

## Autenticação com o WhatsApp

Na primeira vez que você iniciar o serviço `waha`, será necessário autenticar sua conta do WhatsApp escaneando um QR code.

1.  **Acompanhe os logs do container `waha`:**
```bash
    docker compose logs -f waha
    ```

2.  **Escaneie o QR Code:** Use o aplicativo do WhatsApp no seu celular para escanear o QR code que aparecerá nos logs.

3.  **Sessão Ativa:** Após a leitura, a sessão será iniciada e o status mudará para `WORKING`. Agora você pode começar a enviar mensagens.

## Documentação da API

Abaixo estão os principais endpoints disponíveis na API. Para uma documentação completa e interativa, acesse `http://localhost:8000/docs`.

### Endpoints HTTP

| Método | Endpoint                              | Descrição                            |
| :----- | :------------------------------------ | :----------------------------------- |
| `POST` | `/api/sendText`                       | Envia uma mensagem de texto.         |
| `POST` | `/api/sendButtons`                    | Envia uma mensagem com botões.       |
| `POST` | `/api/sendImage`                      | Envia uma imagem a partir de uma URL.|
| `POST` | `/api/sendFile`                       | Envia um arquivo a partir de uma URL.|
| `GET`  | `/api/checkNumberStatus`              | Verifica se um número tem WhatsApp.  |
| `GET`  | `/api/status`                         | Obtém o status da sessão atual.      |
| `GET`  | `/api/chats`                          | Lista os chats abertos.              |
| `GET`  | `/api/{session}/messages/{phone}`     | **NOVO!** Obtém mensagens de um chat específico. |
| `GET`  | `/api/ping`                           | Verifica se a API WAHA está online.  |
| `POST` | `/webhook`                            | **Webhook** para receber eventos da WAHA. |

#### 📩 Novo Endpoint de Mensagens - Simplificado!

O endpoint de mensagens foi simplificado para facilitar o uso. Agora você pode usar apenas o número de telefone, sem precisar adicionar `@c.us`:

**Antes (ainda funciona para compatibilidade):**
```
GET /api/default/messages/5521990760676@c.us?limit=10
```

**Agora (formato simplificado):**
```
GET /api/default/messages/5521990760676?limit=10
```

**Exemplo de resposta:**
```json
{
  "success": true,
  "messages": [
    {
      "id": "true_5521990760676@c.us_3EB0B141C239D106CE068B",
      "timestamp": 1760308109,
      "from": "5524998808299@c.us",
      "fromMe": true,
      "to": "5521990760676@c.us", 
      "body": "Olá! Como posso ajudar?",
      "type": "chat"
    }
  ]
}
```

### Endpoint WebSocket

A API também expõe um endpoint WebSocket para comunicação em tempo real. Serviços como dashboards ou outros bots podem se conectar para receber eventos instantaneamente.

| Protocolo | Endpoint                 | Descrição                               |
| :-------- | :----------------------- | :-------------------------------------- |
| `ws`      | `/ws/{client_id}`        | Conecta um cliente para receber eventos. |

**Como funciona:**

1.  Um cliente (ex: seu dashboard) estabelece uma conexão com `ws://localhost:8000/ws/dashboard`.
2.  Quando a WAHA envia um evento (ex: nova mensagem) para o endpoint `/webhook`, a `wpp-api` o recebe.
3.  A `wpp-api` imediatamente transmite esse evento em formato JSON para todos os clientes conectados via WebSocket.

**Exemplo de Evento de Mensagem Recebida (transmitido via WebSocket):**

```json
{
  "event": "message",
  "session": "default",
  "payload": {
    "id": {
      "fromMe": false,
      "remote": "552199076076@c.us",
      "id": "ABCDEFG12345",
      "_serialized": "false_552199076076@c.us_ABCDEFG12345"
    },
    "body": "Olá, chatbot!",
    "type": "chat",
    "from": "552199076076@c.us",
    "to": "5524998808299@c.us",
    // ... outros campos
  }
}
```

### Exemplo de Requisição: Enviar Mensagem de Texto

**Request (`POST /api/sendText`):**
```json
{
  "chatId": "552199076076@c.us",
  "text": "Olá! Esta é uma mensagem de teste."
}
```

**Response (Sucesso):**
```json
{
  "id": {
    "fromMe": true,
    "remote": "552199076076@c.us",
    "id": "3EB0D1B01C2B4F6A7E9C",
    "_serialized": "true_552199076076@c.us_3EB0D1B01C2B4F6A7E9C"
  },
  "ack": 0,
  "body": "Olá! Esta é uma mensagem de teste.",
  "type": "chat",
  "timestamp": 1760139084,
  "from": "5524998808299@c.us",
  "to": "552199076076@c.us",
  // ... outros campos
}
```

## 📚 Documentação

### 🌐 Swagger / OpenAPI
Acesse a documentação interativa em [http://localhost:8000/docs](http://localhost:8000/docs)

## ✨ Funcionalidades Principais

### 📡 WebSocket em Tempo Real
- **Endpoint:** `/ws`
- **Propósito:** Receber mensagens e eventos automaticamente, sem polling
- **Eventos suportados:**
  - `message`: Novas mensagens
  - `message.status`: Status de entrega/leitura
  - `session.status`: Status da sessão WhatsApp
  - `group.join`: Entrada em grupos
  - `group.leave`: Saída de grupos

```javascript
// Exemplo de cliente WebSocket
const ws = new WebSocket('ws://localhost:8000/ws');

ws.onopen = () => {
    console.log('🔌 Conectado ao WebSocket');
};

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    
    switch(data.event) {
        case 'message':
            console.log('💬 Nova mensagem:', data.body);
            console.log('👤 De:', data.from);
            console.log('📱 Chat:', data.chatId);
            break;
        case 'message.status':
            console.log('📊 Status:', data.status);
            break;
        case 'session.status':
            console.log('🔄 Sessão:', data.status);
            break;
    }
};

ws.onclose = () => {
    console.log('❌ Desconectado do WebSocket');
};
```

### 🔄 Sistema de Webhook
- **Endpoint:** `/webhook`
- **Método:** POST
- **Fluxo:** WAHA → Webhook → WebSocket → Clientes
- **Formato:**
```json
{
    "event": "message",
    "chatId": "5521999999999@c.us",
    "from": "5521999999999@c.us",
    "body": "Olá!",
    "type": "text",
    "timestamp": 1760308500
}
```

### ⚡ Sistema de Cache
- **Suporte:** In-memory e Redis
- **Endpoints:**
  - `/api/cache/health`: Status do cache
  - `/api/cache/stats`: Estatísticas detalhadas
- **Métricas:**
  - Taxa de acertos (hit ratio)
  - Itens armazenados
  - Tempo de resposta

### 💬 API de Chat
- **Endpoints:**
  - `/api/chats`: Lista todos os chats
  - `/api/{session}/chats`: Lista por sessão
  - `/api/{session}/chats/pictures`: Fotos dos chats
- **Recursos:**
  - Paginação
  - Filtros
  - Cache de imagens

## 🎯 Benefícios

- ✅ **Tempo Real:**
  - Recebimento instantâneo de mensagens
  - Sem necessidade de polling
  - Economia de recursos

- ✅ **Cache Otimizado:**
  - Menor latência
  - Redução de chamadas à API WAHA
  - Suporte a Redis para ambientes distribuídos

- ✅ **Arquitetura Robusta:**
  - WebSocket para comunicação em tempo real
  - Webhook para integração com WAHA
  - Cache distribuído com Redis

## 🛠️ Tecnologias

- **FastAPI:** Framework web assíncrono
- **Redis:** Cache distribuído
- **WebSocket:** Comunicação em tempo real
- **WAHA:** Interface WhatsApp

## Testes

O projeto conta com testes unitários e de integração.

### Testes Unitários

Os testes unitários não fazem requisições reais para a API WAHA. Eles usam mocks para simular as respostas.

```bash
# Instalar dependências de teste
poetry install --with test

# Executar os testes
pytest

# Executar com cobertura de código
pytest --cov=src
```

### Testes de Integração

**Atenção:** Os testes de integração enviam **mensagens reais** para os números configurados nos arquivos de teste. Use com cuidado.

```bash
# Certifique-se de que a API esteja em execução
docker compose up -d

# Executar os testes de integração
pytest -v -m integration
```

## 🎯 Guia de Uso Rápido

### **1. Auto-Start (Configuração Única)**
```bash
# No docker-compose.yml ou .env
WAHA_AUTO_START=true
WAHA_AUTO_START_SESSION=default

# Agora toda vez que reiniciar: docker compose up -d
# A sessão WAHA inicia automaticamente! 🤖
```

### **2. Listar Chats Ordenados**
```bash
# Mais importantes primeiro (mensagens não lidas + recentes)
curl "http://localhost:8000/api/chats?sort_by=smart&order=desc"

# Mais recentes primeiro  
curl "http://localhost:8000/api/default/chats?sort_by=timestamp&order=desc"

# Alfabético A-Z
curl "http://localhost:8000/api/chats?sort_by=name&order=asc"
```

### **3. Documentação Interativa**
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### **4. Logs e Monitoramento**
```bash
# Ver logs em tempo real
docker compose logs -f wpp-api

# Status dos containers
docker compose ps
```

## Estrutura do Projeto

```
.
├── src/                # Código fonte da aplicação
│   ├── __init__.py
│   ├── config.py       # Configuração de variáveis de ambiente
│   └── main.py         # Arquivo principal da API FastAPI
├── tests/              # Testes da aplicação
│   ├── __init__.py
│   ├── run_integration_tests.py  # Script auxiliar para testes
│   ├── simple_test.py           # Testes simples
│   ├── test_api.py             # Testes da API
│   ├── test_cache_api.py       # Testes de cache
│   ├── test_endpoints.py       # Testes dos endpoints
│   ├── test_integration.py     # Testes de integração
│   ├── test_websocket.py      # Testes de WebSocket
│   └── ... (outros arquivos de teste)
├── .gitignore
├── docker-compose.yml  # Orquestração dos containers
├── Dockerfile          # Definição do container da API
├── poetry.lock
├── pyproject.toml      # Dependências e configuração do projeto
├── README.md           # Documentação
└── run_integration_tests.py # Script auxiliar para testes
```