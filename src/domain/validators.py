from typing import Optional, Dict, Any, List
from src.domain.errors import ValidationError
import re

class MessageValidator:
    @staticmethod
    def validate_chat_id(chat_id: str) -> None:
        """Validate WhatsApp chat ID format"""
        if not chat_id:
            raise ValidationError("Chat ID is required", "chat_id", chat_id)
        
        # Chat ID should be in format: number@c.us or number-group@g.us
        if not re.match(r'^\d+@[cg]\.us$', chat_id):
            raise ValidationError(
                "Invalid chat ID format. Expected: number@c.us or number-group@g.us",
                "chat_id",
                chat_id
            )

    @staticmethod
    def validate_text_message(text: str) -> None:
        """Validate text message content"""
        if not text or not text.strip():
            raise ValidationError("Message text is required", "text", text)
        
        if len(text) > 4096:  # WhatsApp text message limit
            raise ValidationError(
                "Message text exceeds maximum length of 4096 characters",
                "text",
                f"Length: {len(text)}"
            )

    @staticmethod
    def validate_button_message(data: Dict[str, Any]) -> None:
        """Validate button message data"""
        if not data.get("body") and not data.get("message"):
            raise ValidationError(
                "Button message requires body or message text",
                "body/message",
                None
            )

        buttons = data.get("buttons", [])
        if not isinstance(buttons, list):
            raise ValidationError("Buttons must be a list", "buttons", buttons)

        if len(buttons) > 3:  # WhatsApp button limit
            raise ValidationError(
                "Maximum of 3 buttons allowed",
                "buttons",
                f"Count: {len(buttons)}"
            )

class SessionValidator:
    @staticmethod
    def validate_session_name(name: str) -> None:
        """Validate session name format"""
        if not name:
            raise ValidationError("Session name is required", "name", name)
        
        if not re.match(r'^[a-zA-Z0-9_-]+$', name):
            raise ValidationError(
                "Session name can only contain letters, numbers, underscores and hyphens",
                "name",
                name
            )

        if len(name) > 32:
            raise ValidationError(
                "Session name cannot exceed 32 characters",
                "name",
                name
            )

class WebhookValidator:
    @staticmethod
    def validate_webhook_event(data: Dict[str, Any]) -> None:
        """Validate webhook event data"""
        required_fields = ["event", "timestamp", "session"]
        for field in required_fields:
            if field not in data:
                raise ValidationError(
                    f"Missing required field: {field}",
                    field,
                    None
                )