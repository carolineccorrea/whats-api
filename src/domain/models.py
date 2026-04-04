from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class Contact:
    """WhatsApp contact information"""

    id: str
    name: Optional[str] = None
    number: Optional[str] = None
    is_business: bool = False
    is_enterprise: bool = False


@dataclass
class Message:
    """WhatsApp message information"""

    id: str
    chat_id: str
    from_me: bool
    timestamp: datetime
    type: str
    content: Dict[str, Any]
    quoted_msg_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class Button:
    """WhatsApp button information"""

    text: str
    id: Optional[str] = None
    url: Optional[str] = None


@dataclass
class Chat:
    """WhatsApp chat information"""

    id: str
    name: Optional[str] = None
    last_message: Optional[Message] = None
    is_group: bool = False
    participants: Optional[List[Contact]] = None
    picture_url: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class SessionInfo:
    """WAHA session information"""

    id: str
    status: str
    qr_code: Optional[str] = None
    connected: bool = False
    timestamp: Optional[datetime] = None
    error: Optional[str] = None


@dataclass
class WebhookEvent:
    """WAHA webhook event information"""

    event_type: str
    timestamp: datetime
    session_id: str
    data: Dict[str, Any]
    raw_data: Dict[str, Any]
