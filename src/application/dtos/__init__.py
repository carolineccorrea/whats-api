"""
DTOs (Data Transfer Objects) para requisições de chats
Responsabilidade: Validação centralizada de entrada/saída de dados
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class GetChatsRequest(BaseModel):
    """DTO para requisição GET /api/chats"""
    session: str = Field(default="default", description="Sessão WhatsApp")
    sort_by: Optional[str] = Field(
        default=None,
        description="Critério: smart, timestamp, unread, name, pinned",
        examples=["smart"]
    )
    order: str = Field(
        default="desc",
        description="Direção: asc ou desc",
        examples=["desc"]
    )

    class Config:
        example = {
            "session": "default",
            "sort_by": "smart",
            "order": "desc"
        }


class GetChatsDetailedRequest(BaseModel):
    """DTO para requisição GET /api/chats com detalhes"""
    session: str = Field(default="default", description="Sessão WhatsApp")
    sort_by: str = Field(
        default="smart",
        description="Critério: smart, timestamp, unread, name, pinned"
    )
    order: str = Field(default="desc", description="Direção: asc ou desc")

    class Config:
        example = {
            "session": "default",
            "sort_by": "smart",
            "order": "desc"
        }


class GetChatsWithMessagesRequest(BaseModel):
    """DTO para requisição GET /api/chats/with-messages"""
    session: str = Field(default="default", description="Sessão WhatsApp")
    page: int = Field(default=0, ge=0, description="Página (0-based)")
    page_size: int = Field(
        default=20,
        ge=1,
        le=100,
        description="Chats por página (1-100)"
    )
    sort_by: str = Field(
        default="smart",
        description="smart, timestamp, unread, name, pinned"
    )
    order: str = Field(default="desc", description="asc ou desc")
    message_count: int = Field(
        default=5,
        ge=1,
        le=50,
        description="Mensagens por chat (1-50)"
    )

    class Config:
        example = {
            "session": "default",
            "page": 0,
            "page_size": 20,
            "sort_by": "smart",
            "order": "desc",
            "message_count": 5
        }


class GetChatMessagesRequest(BaseModel):
    """DTO para requisição GET /api/chats/{chat_id}/messages"""
    session: str = Field(default="default", description="Sessão WhatsApp")
    chat_id: str = Field(..., description="ID do chat")
    limit: int = Field(default=100, ge=1, le=500, description="Limite de mensagens")

    class Config:
        example = {
            "session": "default",
            "chat_id": "5521987654321@c.us",
            "limit": 100
        }


class GetChatPictureRequest(BaseModel):
    """DTO para requisição GET /api/chats/{chat_id}/picture"""
    session: str = Field(default="default", description="Sessão WhatsApp")
    chat_id: str = Field(..., description="ID do chat")

    class Config:
        example = {
            "session": "default",
            "chat_id": "5521987654321@c.us"
        }


# Response DTOs
class PaginationResponse(BaseModel):
    """Informações de paginação"""
    page: int
    page_size: int
    total_chats: int
    total_pages: int
    has_next: bool
    has_previous: bool
    message_count_per_chat: Optional[int] = None


class ChatResponse(BaseModel):
    """Resposta com dados de um chat"""
    status: str = Field(..., examples=["success", "error"])
    data: List[Dict[str, Any]] = Field(default_factory=list)
    error: Optional[str] = None
    error_type: Optional[str] = None
    suggestion: Optional[str] = None
    message: Optional[str] = None
    count: Optional[int] = None
    sort_by: Optional[str] = None
    order: Optional[str] = None


class ChatWithMessagesResponse(BaseModel):
    """Resposta de chats com mensagens"""
    status: str = Field(..., examples=["success", "error"])
    data: List[Dict[str, Any]] = Field(default_factory=list)
    error: Optional[str] = None
    error_type: Optional[str] = None
    suggestion: Optional[str] = None
    pagination: PaginationResponse
    sort_by: Optional[str] = None
    order: Optional[str] = None


class ErrorResponse(BaseModel):
    """Resposta padrão de erro"""
    status: str = "error"
    error: str
    error_type: str
    suggestion: Optional[str] = None
    data: List = Field(default_factory=list)
