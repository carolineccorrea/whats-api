# WPP API - Proxy para WAHA (WhatsApp HTTP API)

API proxy para interagir com o WhatsApp via WAHA (WhatsApp HTTP API).

## Requisitos

- Python 3.11 ou superior
- Docker e Docker Compose

## Configuração

1. Clone o repositório
2. Instale as dependências:

```bash
pip install -e .
```

## Execução

Para iniciar a aplicação com Docker Compose:

```bash
docker compose up -d
```

A API estará disponível em `http://localhost:8000`.

A documentação da API estará disponível em `http://localhost:8000/docs`.

## Autenticação do WhatsApp

Ao iniciar a aplicação pela primeira vez, você precisará autenticar o WhatsApp:

1. Verifique os logs do container WAHA para obter o QR code:

   ```bash
docker compose logs waha
```

2. Escaneie o QR code com o aplicativo WhatsApp no seu celular
3. Após a autenticação, a API estará pronta para uso

## Endpoints Principais

### Envio de Mensagens

- `/api/sendText` - Enviar mensagem de texto
- `/api/sendImage` - Enviar imagem
- `/api/sendFile` - Enviar arquivo
- `/api/sendVoice` - Enviar mensagem de voz
- `/api/sendVideo` - Enviar vídeo
- `/api/sendButtons` - Enviar mensagem com botões
- `/api/sendList` - Enviar lista de opções

### Gestão de Chats

- `/api/chats` - Listar chats
- `/api/messages` - Obter mensagens de um chat
- `/api/checkNumberStatus` - Verificar status de um número

### Gestão de Sessão

- `/api/status` - Obter status da sessão
- `/api/sessions` - Gerenciar sessões
- `/api/ping` - Verificar se a API está respondendo

## Exemplo de Uso

### Enviar Mensagem de Texto

```bash
curl -X POST "http://localhost:8000/api/sendText" \
  -H "Content-Type: application/json" \
  -d '{
    "chatId": "5521990760676@c.us",
    "text": "Olá, esta é uma mensagem de teste!"
  }'
```

### Enviar Mensagem com Botões

```bash
curl -X POST "http://localhost:8000/api/sendButtons" \
  -H "Content-Type: application/json" \
  -d '{
    "chatId": "5521990760676@c.us",
    "body": "Escolha uma opção:",
    "buttons": [
      {"text": "Opção 1"},
      {"text": "Opção 2"},
      {"text": "Opção 3"}
    ]
  }'
```

## Testes

Para instalar as dependências de teste:

```bash
pip install -e ".[test]"
```

### Testes Unitários

Para executar os testes unitários:

```bash
pytest
```

Para verificar a cobertura de testes:

```bash
pytest --cov=src
```

### Testes de Integração

Os testes de integração enviam mensagens reais para os números configurados. Execute apenas quando necessário.

Para executar os testes de integração:

```bash
python run_integration_tests.py
```

Ou diretamente com pytest:

```bash
pytest -v --asyncio-mode=auto -m integration tests/test_integration.py
```

**ATENÇÃO**: Estes testes enviam mensagens reais para os números configurados.

## Estrutura do Projeto

```
wpp-api/
├── src/
│   ├── __init__.py
│   ├── config.py
│   └── main.py
├── tests/
│   ├── __init__.py
│   └── test_endpoints.py
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
└── README.md
```