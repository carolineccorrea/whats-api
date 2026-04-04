from dataclasses import dataclass
from typing import Optional


@dataclass
class Chat:
    id: str
    name: Optional[str] = None
    picture: Optional[dict] = None
