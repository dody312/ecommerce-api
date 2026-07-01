from pydantic import BaseModel, EmailStr
from datetime import datetime

# Skema untuk request pembuatan user baru
class UserCreate(BaseModel):
    email: EmailStr
    password: str

# Skema untuk respons user (TIDAK BOLEH MENGEMBALIKAN PASSWORD)
class UserResponse(BaseModel):
    id: str
    email: EmailStr
    created_at: datetime

    class Config:
        from_attributes = True

# Skema untuk JWT Token
class Token(BaseModel):
    access_token: str
    token_type: str

# Skema dasar untuk Produk
class ProductBase(BaseModel):
    sku: str
    name: str
    price: float
    stock: float = 0

# Skema untuk membuat produk baru (mewarisi ProductBase)
class ProductCreate(ProductBase):
    pass

# Skema untuk respons produk (menyembunyikan logika internal, menampilkan iD)
class ProductResponse(ProductBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True