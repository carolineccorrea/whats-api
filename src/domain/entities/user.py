"""
Entidade User para o sistema de autenticação
"""

from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class PyObjectId(ObjectId):
    @classmethod
    def __get_pydantic_core_schema__(cls, source_type, handler):
        from pydantic_core import core_schema

        return core_schema.no_info_after_validator_function(
            cls.validate,
            core_schema.str_schema(),
            serialization=core_schema.to_string_ser_schema(),
        )

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid objectid")
        return ObjectId(v)


class User(BaseModel):
    """Modelo de usuário do sistema"""

    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr = Field(...)
    password: str = Field(..., min_length=6)
    company_id: Optional[str] = Field(None, max_length=100)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str},
        json_schema_extra={
            "example": {
                "name": "João Silva",
                "email": "joao@example.com",
                "password": "senha123",
                "company_id": "empresa_abc",
            }
        },
    )


class UserCreate(BaseModel):
    """Schema para criação de usuário"""

    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6)
    company_id: Optional[str] = Field(None, max_length=100)


class UserUpdate(BaseModel):
    """Schema para atualização de usuário"""

    name: Optional[str] = Field(None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    password: Optional[str] = Field(None, min_length=6)
    company_id: Optional[str] = Field(None, max_length=100)
    is_active: Optional[bool] = None


class UserInDB(User):
    """Usuário como armazenado no banco de dados"""

    hashed_password: str


class UserResponse(BaseModel):
    """Resposta de usuário (sem senha)"""

    id: str = Field(alias="_id")
    name: str
    email: EmailStr
    company_id: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(populate_by_name=True)


class UserLogin(BaseModel):
    """Schema para login de usuário"""

    email: EmailStr
    password: str


class Token(BaseModel):
    """Schema para token de acesso"""

    access_token: str
    token_type: str


class TokenData(BaseModel):
    """Dados do token"""

    email: Optional[str] = None
