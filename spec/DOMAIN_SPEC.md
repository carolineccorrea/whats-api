# WPP API — Domain Model Specification

> **Versão**: 2.2.0  
> **Última revisão**: 2026-05-23  
> **Status**: Aprovado  

---

## 1. Visão Geral do Domínio

O domínio do WPP API é estruturado ao redor de **mensagens WhatsApp** mediadas por sessões. O modelo de domínio é intencional e deliberadamente **fino** — a lógica de negócio real (protocolo WhatsApp, criptografia, conexão) é delegada ao WAHA. O domínio deste sistema define contratos, tipos e regras de validação.

---

## 2. Entidades e Value Objects

### 2.1 `Contact`
```
Contact
├── id: str            # chatId completo (ex: "5521999@c.us")
├── name: str?         # Nome de exibição
├── number: str?       # Apenas dígitos
├── is_business: bool  # Conta comercial
└── is_enterprise: bool
```
**Invariantes**:
- `id` deve terminar em `@c.us` ou `@g.us` após normalização.
- `number` deve conter apenas dígitos (0-9).

### 2.2 `Message`
```
Message
├── id: str               # ID único da mensagem
├── chat_id: str          # chatId do remetente/destinatário
├── from_me: bool         # Enviado pelo usuário autenticado?
├── timestamp: datetime   # UTC
├── type: str             # "chat", "image", "audio", "video", "document", "location"
├── content: Dict         # Conteúdo específico do tipo
├── quoted_msg_id: str?   # ID da mensagem citada
└── metadata: Dict?       # Dados extras do WAHA
```
**Invariantes**:
- `id` não pode ser vazio.
- `timestamp` deve ser UTC.
- `type` deve ser um dos valores permitidos.

### 2.3 `Button`
```
Button
├── text: str    # Texto exibido no botão (obrigatório)
├── id: str?     # ID para callbacks
└── url: str?    # URL para botões de link
```
**Invariantes**:
- `text` não pode ser vazio.
- Uma mensagem pode conter no máximo **3 botões** (limite do WhatsApp).

### 2.4 `Chat`
```
Chat
├── id: str               # chatId
├── name: str?            # Nome/título do chat
├── last_message: Message?
├── is_group: bool
├── participants: List[Contact]?
├── picture_url: str?
└── metadata: Dict?
```

### 2.5 `SessionInfo`
```
SessionInfo
├── id: str             # Nome da sessão (ex: "default")
├── status: str         # "STARTING" | "SCAN_QR_CODE" | "WORKING" | "STOPPED" | "FAILED"
├── qr_code: str?       # Base64 PNG (disponível apenas no status SCAN_QR_CODE)
├── connected: bool
├── timestamp: datetime?
└── error: str?
```
**Invariantes**:
- `id` deve corresponder ao regex `^[a-zA-Z0-9_-]+$`.
- `id` não pode exceder 32 caracteres.

### 2.6 `WebhookEvent`
```
WebhookEvent
├── event_type: str    # "message" | "message.status" | "session.status" | ...
├── timestamp: datetime
├── session_id: str
├── data: Dict         # Payload processado
└── raw_data: Dict     # Payload bruto do WAHA
```
**Invariantes**:
- `event_type` não pode ser vazio.
- `session_id` não pode ser vazio.
- O payload deve conter os campos obrigatórios conforme `event_type`.

---

## 3. Interfaces (Contratos de Domínio)

Todas as interfaces residem em `src/domain/interfaces/` e são implementadas pela camada de infraestrutura.

### 3.1 `IWhatsAppService`
Operações de leitura sobre chats e contatos.

```python
class IWhatsAppService(Protocol):
    async def get_chats(session: str) -> List[Chat]
    async def get_chat_picture(session: str, chat_id: str) -> str | None
    async def get_all_chat_pictures(session: str) -> Dict[str, str]
    async def get_chats_with_messages(session: str) -> List[Chat]
    async def get_chats_detailed(session: str) -> List[Chat]
    async def get_contact_history(session: str, contact_id: str) -> List[Message]
    async def get_contacts_data(session: str, contact_ids: List[str]) -> List[Contact]
```

### 3.2 `IMessageService`
Operações de envio de mensagens.

```python
class IMessageService(Protocol):
    async def send_text(session: str, chat_id: str, text: str) -> Dict
    async def send_image(session: str, chat_id: str, image_data: Dict) -> Dict
    async def send_file(session: str, chat_id: str, file_data: Dict) -> Dict
    async def send_voice(session: str, chat_id: str, voice_data: Dict) -> Dict
    async def send_video(session: str, chat_id: str, video_data: Dict) -> Dict
    async def send_location(session: str, location_data: Dict) -> Dict
    async def send_contact(session: str, contact_data: Dict) -> Dict
    async def send_link(session: str, link_data: Dict) -> Dict
    async def send_buttons(session: str, button_data: Dict) -> Dict
    async def send_list(session: str, list_data: Dict) -> Dict
```

### 3.3 `ISessionService`
Controle de sessões WAHA.

```python
class ISessionService(Protocol):
    async def start_session(session: str) -> SessionInfo
    async def stop_session(session: str) -> None
    async def get_session_status(session: str) -> SessionInfo
    async def list_sessions() -> List[SessionInfo]
```

### 3.4 `ISessionInitializer`
Bootstrap de sessão com configuração de webhook.

```python
class ISessionInitializer(Protocol):
    async def initialize(session: str, webhook_url: str) -> SessionInfo
```

### 3.5 `ICacheService`
Cache genérico chave-valor com TTL.

```python
class ICacheService(Protocol):
    async def get(key: str) -> Any | None
    async def set(key: str, value: Any, ttl: int = 300) -> None
    async def delete(key: str) -> None
    async def exists(key: str) -> bool
    async def health() -> Dict
    async def stats() -> Dict
```

### 3.6 `IMessageCacheRepository`
Cache especializado para mensagens de webhook.

```python
class IMessageCacheRepository(Protocol):
    async def store_message(message: Dict) -> None
    async def get_messages(limit: int = 100) -> List[Dict]
    async def clear() -> None
```

### 3.7 `IWebSocketManager`
Distribuição de eventos para clientes conectados.

```python
class IWebSocketManager(Protocol):
    async def connect(websocket: WebSocket, client_id: str) -> None
    async def disconnect(client_id: str) -> None
    async def broadcast_json(data: Dict) -> None
    async def send_to_client(client_id: str, data: Dict) -> None
```

### 3.8 `IUserRepository`
Persistência de usuários para autenticação.

```python
class IUserRepository(Protocol):
    async def find_by_username(username: str) -> User | None
    async def create(user: User) -> User
    async def find_by_id(user_id: str) -> User | None
```

### 3.9 `IAuthService`
Geração e validação de tokens.

```python
class IAuthService(Protocol):
    def create_access_token(data: Dict) -> str
    def verify_token(token: str) -> Dict
```

---

## 4. Erros de Domínio

```
WAHAError (base)
├── status_code: int
├── message: str
└── details: Dict

├── WAHASessionError     — problemas com sessão
├── WAHAMessageError     — falha no envio/recebimento
├── WAHAChatError        — operação em chat falhou
├── WAHAConnectionError  — WAHA inacessível
└── ValidationError      — entrada inválida (status 400)
    ├── field: str
    └── value: Any
```

---

## 5. Regras de Validação

### 5.1 `MessageValidator`

| Regra | Condição |
|---|---|
| `chat_id` obrigatório | Não pode ser vazio |
| `chat_id` formato | Deve corresponder a `^\d+@[cg]\.us$` |
| `text` obrigatório | Não pode ser vazio ou apenas espaços |
| `text` tamanho máximo | ≤ 4096 caracteres |
| `buttons` tipo | Deve ser lista |
| `buttons` quantidade | ≤ 3 itens |

### 5.2 `SessionValidator`

| Regra | Condição |
|---|---|
| `name` obrigatório | Não pode ser vazio |
| `name` formato | Deve corresponder a `^[a-zA-Z0-9_-]+$` |
| `name` tamanho máximo | ≤ 32 caracteres |

### 5.3 `WebhookValidator`

| Regra | Condição |
|---|---|
| Campos obrigatórios | `event`, `timestamp`, `session` devem estar presentes |

---

## 6. Normalização de chatId

O domínio define a seguinte regra de normalização (implementada em `src/domain/utils/waha_chat_id.py`):

```
Entrada           →  Saída
"5521999"         →  "5521999@c.us"
"5521999@c.us"    →  "5521999@c.us"  (sem alteração)
"5521999@g.us"    →  "5521999@g.us"  (sem alteração)
"5521999@s.whatsapp.net" → "5521999@c.us"
```

**Algoritmo**:
1. Remove espaços e caracteres não-numéricos do prefixo.
2. Se já tem sufixo `@g.us`, preserva.
3. Se tem `@s.whatsapp.net`, substitui por `@c.us`.
4. Se não tem sufixo, adiciona `@c.us`.
