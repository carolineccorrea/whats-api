# WPP API - Proxy para WAHA (WhatsApp HTTP API)

![Arquitetura da API](https://i.imgur.com/your-image-url.png) <!-- Adicionar URL de uma imagem da arquitetura -->

**WPP API** é uma camada de proxy construída com **FastAPI** que simplifica a comunicação com a **WAHA (WhatsApp HTTP API)**. Ela foi projetada para expor os endpoints mais comuns da WAHA de forma clara e organizada, facilitando a integração com outros sistemas.

## Arquitetura

A solução utiliza dois serviços principais orquestrados com Docker Compose:

1.  **`wpp-api` (Este repositório)**: O serviço FastAPI que atua como um proxy. Ele recebe as requisições, adiciona a chave de API e o nome da sessão (`default`), e as encaminha para a API WAHA.
2.  **`waha`**: A imagem Docker oficial da [WAHA (WhatsApp HTTP API)](https://github.com/devlikeapro/waha), que gerencia a conexão com o WhatsApp Web.

## Pré-requisitos

Antes de começar, certifique-se de que você tem as seguintes ferramentas instaladas:

-   **Python 3.11 ou superior**
-   **Poetry** (para gerenciamento de dependências e ambiente virtual)
-   **Docker e Docker Compose**

## Configuração do Ambiente

Siga os passos abaixo para configurar o ambiente de desenvolvimento.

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

| Método | Endpoint                 | Descrição                            |
| :----- | :----------------------- | :----------------------------------- |
| `POST` | `/api/sendText`          | Envia uma mensagem de texto.         |
| `POST` | `/api/sendButtons`       | Envia uma mensagem com botões.       |
| `POST` | `/api/sendImage`         | Envia uma imagem a partir de uma URL.|
| `POST` | `/api/sendFile`          | Envia um arquivo a partir de uma URL.|
| `GET`  | `/api/checkNumberStatus` | Verifica se um número tem WhatsApp.  |
| `GET`  | `/api/status`            | Obtém o status da sessão atual.      |
| `GET`  | `/api/chats`             | Lista os chats abertos.              |
| `GET`  | `/api/ping`              | Verifica se a API WAHA está online.  |
| `POST` | `/webhook`               | **Webhook** para receber eventos da WAHA. |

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

## Estrutura do Projeto

```
.
├── src/                # Código fonte da aplicação
│   ├── __init__.py
│   ├── config.py       # Configuração de variáveis de ambiente
│   └── main.py         # Arquivo principal da API FastAPI
├── tests/              # Testes da aplicação
│   ├── __init__.py
│   ├── test_endpoints.py # Testes unitários
│   └── test_integration.py # Testes de integração
├── .gitignore
├── docker-compose.yml  # Orquestração dos containers
├── Dockerfile          # Definição do container da API
├── poetry.lock
├── pyproject.toml      # Dependências e configuração do projeto
├── README.md           # Documentação
└── run_integration_tests.py # Script auxiliar para testes
```