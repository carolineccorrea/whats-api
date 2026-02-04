# 🏗️ Arquitetura Desacoplada - Use Cases

## 📋 Visão Geral

A aplicação foi refatorada para seguir uma arquitetura limpa com **separação clara de responsabilidades** usando o padrão **Use Cases**.

```
┌─────────────────────────────────────────────────────────────┐
│              PRESENTATION LAYER (Controllers)                │
│  ├─ chat_controller.py                                      │
│  ├─ message_controller.py                                   │
│  └─ ...                                                      │
└────────────────────┬────────────────────────────────────────┘
                     │ Orquestração
┌────────────────────▼────────────────────────────────────────┐
│           APPLICATION LAYER (Use Cases)                      │
│  ├─ GetChatsUseCase                                         │
│  ├─ GetChatsDetailedUseCase                                 │
│  ├─ GetChatsWithMessagesUseCase                             │
│  ├─ GetChatMessagesUseCase                                  │
│  ├─ GetChatPictureUseCase                                   │
│  ├─ SendMessageUseCase                                      │
│  └─ ...                                                      │
└────────────────────┬────────────────────────────────────────┘
                     │ Delegação
┌────────────────────▼────────────────────────────────────────┐
│           DOMAIN LAYER (Interfaces)                          │
│  ├─ IWhatsAppService                                        │
│  ├─ IMessageService                                         │
│  ├─ ICacheService                                           │
│  └─ ...                                                      │
└────────────────────┬────────────────────────────────────────┘
                     │ Implementação
┌────────────────────▼────────────────────────────────────────┐
│         INFRASTRUCTURE LAYER (Adapters)                      │
│  ├─ WAHAService (adapters/)                                 │
│  ├─ WAHAClient (adapters/)                                  │
│  ├─ CacheFactory (cache/)                                   │
│  └─ ...                                                      │
└─────────────────────────────────────────────────────────────┘
```

## 🎯 Use Cases Disponíveis

### 1. **GetChatsUseCase** (`get_chats.py`)
**Responsabilidade:** Buscar lista simples de chats
- **Entrada:** session, sort_by (opcional), order
- **Saída:** List[Chat]
- **Casos de uso:** Listar chats básicos sem detalhes

```python
chats = await get_chats_usecase.execute(
    session="default",
    sort_by="smart",
    order="desc"
)
```

### 2. **GetChatsDetailedUseCase** (`get_chats_detailed.py`)
**Responsabilidade:** Buscar chats com dados completos
- **Entrada:** session, sort_by, order
- **Saída:** List[Dict] com dados enriquecidos
- **Casos de uso:** Listar chats com última mensagem, contadores, etc

```python
chats = await get_chats_detailed_usecase.execute(
    session="default",
    sort_by="timestamp",
    order="desc"
)
```

### 3. **GetChatsWithMessagesUseCase** (`get_chats_with_messages.py`)
**Responsabilidade:** Buscar chats com mensagens paginado e otimizado
- **Entrada:** session, page, page_size, sort_by, order, message_count
- **Saída:** Dict com paginação e dados de chats + mensagens
- **Casos de uso:** Feed de chats com últimas mensagens

```python
result = await get_chats_with_messages_usecase.execute(
    session="default",
    page=0,
    page_size=20,
    message_count=5,
    sort_by="smart",
    order="desc"
)
# Retorna: { status, data, pagination, sort_by, order }
```

### 4. **GetChatMessagesUseCase** (`get_chat_messages.py`)
**Responsabilidade:** Buscar mensagens de um chat específico
- **Entrada:** session, chat_id, limit
- **Saída:** List[Dict] de mensagens
- **Casos de uso:** Histórico de um chat

```python
messages = await get_chat_messages_usecase.execute(
    session="default",
    chat_id="5521987654321@c.us",
    limit=100
)
```

### 5. **GetChatPictureUseCase** (`get_chat_picture.py`)
**Responsabilidade:** Buscar foto/avatar de um chat
- **Entrada:** session, chat_id
- **Saída:** Dict com { chatId, picture } ou { chatId, error }
- **Casos de uso:** Carregar foto de perfil/grupo

```python
picture_data = await get_chat_picture_usecase.execute(
    session="default",
    chat_id="5521987654321@c.us"
)
```

## 🔄 Fluxo de Uma Requisição

### Exemplo: GET /api/chats/with-messages?page=0&page_size=20

```
1. HTTP REQUEST
   ↓
2. chat_controller.get_chats_with_messages_endpoint()
   ↓
3. get_chats_with_messages_usecase.execute()
   - Valida parâmetros
   - Log de entrada
   ↓
4. whatsapp_service.get_chats_with_messages()
   - Busca chats detalhados
   - Calcula paginação
   - Busca mensagens em paralelo (asyncio.gather)
   - Trata erros e retorna resposta estruturada
   ↓
5. Resposta estruturada retorna para use case
   ↓
6. Use case retorna para controller
   ↓
7. Controller retorna para cliente
   
HTTP RESPONSE (200)
{
  "status": "success|error",
  "data": [...],
  "error": "msg de erro (se aplicável)",
  "pagination": {...},
  "sort_by": "smart",
  "order": "desc"
}
```

## ✅ Benefícios da Arquitetura

### 1. **Desacoplamento**
- Controllers não conhecem detalhes de implementação
- Use cases orquestram a lógica de negócio
- Adapters podem ser trocados sem afetar controllers

### 2. **Testabilidade**
```python
# Fácil mockar dependências para testes
mock_service = Mock(spec=IWhatsAppService)
usecase = GetChatsUseCase(mock_service)
await usecase.execute()
```

### 3. **Reusabilidade**
```python
# Mesmo use case pode ser usado de múltiplos contextos
# - Controller HTTP
# - WebSocket handler
# - Scheduled task
# - CLI command
```

### 4. **Manutenibilidade**
- Cada use case tem uma responsabilidade única
- Código bem organizado e fácil de encontrar
- Logging consistente em cada camada

### 5. **Escalabilidade**
- Adicionar nova funcionalidade = novo use case
- Não impacta controllers ou adaptadores existentes

## 📁 Estrutura de Diretórios

```
src/
├── application/
│   └── use_cases/
│       ├── __init__.py
│       ├── get_chats.py                    ✨ NOVO
│       ├── get_chats_detailed.py           ✨ NOVO
│       ├── get_chats_with_messages.py      ✨ NOVO
│       ├── get_chat_messages.py            ✨ NOVO
│       ├── get_chat_picture.py             ✨ NOVO
│       ├── get_all_chat_pictures.py
│       ├── send_message.py
│       ├── session_management.py
│       └── webhook_event_handler.py
│
├── presentation/
│   └── controllers/
│       └── chat_controller.py              ✏️ REFATORADO
│
├── domain/
│   ├── interfaces/
│   │   └── whatsapp_service.py             (Define contrato)
│   └── entities/
│       └── chat.py
│
└── infrastructure/
    ├── adapters/
    │   ├── waha_service.py                 (Implementação)
    │   └── waha_client.py
    └── cache/
        └── cache_factory.py
```

## 🔧 Como Adicionar Novo Use Case

### 1. Criar arquivo em `src/application/use_cases/`

```python
# novo_usecase.py
from typing import Dict, Any
from src.domain.interfaces.whatsapp_service import IWhatsAppService
from src.logger import get_logger

logger = get_logger("novo_usecase")

class NovoUseCase:
    def __init__(self, whatsapp_service: IWhatsAppService):
        self.whatsapp_service = whatsapp_service
    
    async def execute(self, **kwargs) -> Any:
        logger.info(f"🔍 Iniciando NovoUseCase")
        try:
            # Sua lógica aqui
            result = await self.whatsapp_service.algum_metodo()
            logger.info(f"✅ NovoUseCase completado")
            return result
        except Exception as e:
            logger.error(f"❌ Erro em NovoUseCase: {str(e)}", exc_info=True)
            raise
```

### 2. Registrar em `chat_controller.py`

```python
# Importar
from src.application.use_cases.novo_usecase import NovoUseCase

# Inicializar
novo_usecase = NovoUseCase(whatsapp_service)

# Usar em endpoint
@router.get("/api/novo")
async def novo_endpoint(...):
    result = await novo_usecase.execute(...)
    return result
```

## 🚀 Próximos Passos

1. **Adicionar mais use cases** conforme necessidade
2. **Criar testes unitários** para cada use case
3. **Implementar SOLID principles** mais rigorosamente
4. **Adicionar validação** em nível de use case
5. **Criar DTO classes** para padronizar respostas

## 📊 Comparação Antes vs Depois

### Antes ❌
```python
# Controller chamava serviço diretamente
@router.get("/api/chats")
async def get_chats_endpoint():
    chats = await whatsapp_service.get_chats()  # Acoplado
    return chats
```

### Depois ✅
```python
# Controller usa use case
@router.get("/api/chats")
async def get_chats_endpoint():
    chats = await get_chats_usecase.execute()  # Desacoplado
    return chats
```

## 📝 Convenções

1. **Naming:** `{Verbo}{Substantivo}UseCase` (ex: GetChatsUseCase)
2. **Método principal:** `async def execute(...)`
3. **Logging:** INFO para sucesso, WARNING para problemas, ERROR para exceções
4. **Tratamento de erro:** Sempre re-lançar após logar
5. **Dependências:** Injetar via construtor

---

✨ Arquitetura limpa, desacoplada e pronta para escalar!
