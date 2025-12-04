from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional
from datetime import datetime
from decimal import Decimal


# User Schemas
class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    
    class Config:
        from_attributes = True


# Wallet Schemas
class WalletResponse(BaseModel):
    id: int
    user_id: int
    balance: Decimal
    currency: str
    
    class Config:
        from_attributes = True


# Transaction Schemas
class TransactionCreate(BaseModel):
    receiver_wallet_id: int
    amount: Decimal = Field(gt=0, description="Amount must be greater than 0")


class TransactionResponse(BaseModel):
    id: int
    sender_wallet_id: int
    receiver_wallet_id: int
    amount: Decimal
    status: str
    timestamp: datetime
    idempotency_key: Optional[str] = None
    
    class Config:
        from_attributes = True


# Deposit Schema
class DepositRequest(BaseModel):
    amount: Decimal = Field(gt=0, description="Deposit amount must be greater than 0")


# Transfer Schema
class TransferRequest(BaseModel):
    receiver_username: str = Field(min_length=1, description="Receiver username cannot be empty")
    amount: Decimal = Field(gt=0, description="Transfer amount must be greater than 0")
    idempotency_key: Optional[str] = Field(None, description="Unique key to prevent duplicate transfers")
    
    @field_validator('receiver_username')
    @classmethod
    def validate_receiver_username(cls, v: str) -> str:
        if not v or v.strip() == "":
            raise ValueError("Receiver username cannot be empty or whitespace")
        return v.strip()
