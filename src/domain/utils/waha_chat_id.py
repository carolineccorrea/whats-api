"""
Utilitários para chatId no formato esperado pela API WAHA.

A WAHA expõe leitura de mensagens em
``GET /api/{session}/chats/{chatId}/messages`` (vide documentação de Chats).
Este módulo converte identificadores simplificados (ex.: só dígitos do telefone)
para ``chatId`` completo (ex.: ``5511999999999@c.us``).

Referências oficiais:
    - Chats (Get messages, formato chatId):
      https://waha.devlike.pro/docs/how-to/chats/
    - Send messages / convenção ``chatId``:
      https://waha.devlike.pro/docs/how-to/send-messages/
    - Repositório: https://github.com/devlikeapro/waha
"""

from __future__ import annotations


def normalize_waha_chat_id(raw: str) -> str:
    """
    Normaliza telefone ou JID parcial para ``chatId`` usado na URL WAHA ``.../chats/{chatId}/messages``.

    Regras (alinhadas à documentação WAHA):
        - Apenas dígitos (opcional ``+`` no início): anexa ``@c.us`` (contato individual).
        - Já contém ``@``: devolve o id; se termina com ``@s.whatsapp.net``, troca por ``@c.us``.
        - Grupos e outros JIDs: passam retroativamente se o sufixo for conhecido; caso contrário,
          ainda repassamos a string (compatível com evoluções do motor WAHA).

    Args:
        raw: Valor vindo do path (já URL-decoded), ex. ``5521999999996`` ou ``5521999999996%c.us``.

    Returns:
        chatId para repassar ao caso de uso / cliente WAHA.

    Raises:
        ValueError: Se string vazia ou não for possível interpretar como chatId.
    """
    s = (raw or "").strip()
    if not s:
        raise ValueError("Identificador de chat vazio.")

    if "@" in s:
        if s.endswith("@s.whatsapp.net"):
            return s.removesuffix("@s.whatsapp.net") + "@c.us"
        return s

    digits = s.lstrip("+")
    if digits.isdigit():
        return f"{digits}@c.us"

    raise ValueError(
        "Informe apenas dígitos (DDI+número, sem espaços) ou um chatId completo "
        "como 5511999999999@c.us ou 120363...@g.us."
    )
