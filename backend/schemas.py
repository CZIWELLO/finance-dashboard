from pydantic import BaseModel
from datetime import date
from typing import Optional
from database import TransactionType


class TransactionCreate(BaseModel):
    date: date
    amount: float
    category: str
    description: Optional[str] = None
    type: TransactionType


class TransactionRead(TransactionCreate):
    id: int

    class Config:
        from_attributes = True
