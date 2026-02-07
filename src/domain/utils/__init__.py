"""
Domain utilities
"""

from src.domain.utils.contact_deduplication import (
    ContactDeduplicator,
    extract_phone_number,
    get_contact_phone,
    similarity_ratio,
)

__all__ = [
    "ContactDeduplicator",
    "extract_phone_number",
    "get_contact_phone",
    "similarity_ratio",
]
