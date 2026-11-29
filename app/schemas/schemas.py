from pydantic import BaseModel, EmailStr
from typing import Optional

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    email: str
    company_name: Optional[str] = None

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    company_name: Optional[str] = None

class KeywordCreate(BaseModel):
    user_id: int
    term: str
    level: str = "Alta"
    category: str = "Marca"

class KeywordUpdate(BaseModel):
    term: str
    level: str
    category: str = "Marca"
    is_active: bool = True