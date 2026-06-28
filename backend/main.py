import io
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date

from database import get_db, init_db, Transaction, TransactionType
from schemas import TransactionCreate, TransactionRead
from categorizer import categorize
from utils.csv_parser import parse_revolut_csv


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(title="Finance Dashboard API", lifespan=lifespan)


@app.get("/transactions", response_model=List[TransactionRead])
def list_transactions(
    type: Optional[str] = None,
    category: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(Transaction)
    if type:
        query = query.filter(Transaction.type == type)
    if category:
        query = query.filter(Transaction.category == category)
    if search:
        query = query.filter(Transaction.description.ilike(f"%{search}%"))
    return query.order_by(Transaction.date.desc()).all()


@app.post("/transactions", response_model=TransactionRead, status_code=201)
def create_transaction(payload: TransactionCreate, db: Session = Depends(get_db)):
    tx = Transaction(**payload.model_dump())
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx


@app.get("/transactions/{tx_id}", response_model=TransactionRead)
def get_transaction(tx_id: int, db: Session = Depends(get_db)):
    tx = db.query(Transaction).filter(Transaction.id == tx_id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return tx


@app.put("/transactions/{tx_id}", response_model=TransactionRead)
def update_transaction(
    tx_id: int, payload: TransactionCreate, db: Session = Depends(get_db)
):
    tx = db.query(Transaction).filter(Transaction.id == tx_id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    for field, value in payload.model_dump().items():
        setattr(tx, field, value)
    db.commit()
    db.refresh(tx)
    return tx


@app.delete("/transactions/{tx_id}", status_code=204)
def delete_transaction(tx_id: int, db: Session = Depends(get_db)):
    tx = db.query(Transaction).filter(Transaction.id == tx_id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    db.delete(tx)
    db.commit()


class N8nPayload(BaseModel):
    tx_date: Optional[date] = Field(None, alias="date")
    amount: float
    description: str
    category: Optional[str] = None
    type: TransactionType

    model_config = {"populate_by_name": True}


@app.post("/webhook/n8n", response_model=TransactionRead, status_code=201)
def webhook_n8n(payload: N8nPayload, db: Session = Depends(get_db)):
    tx = Transaction(
        date=payload.tx_date or date.today(),
        amount=abs(payload.amount),
        category=payload.category or categorize(payload.description),
        description=payload.description,
        type=payload.type,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx


@app.post("/import/csv")
async def import_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are accepted.")

    content = await file.read()
    fh = io.StringIO(content.decode("utf-8-sig"))

    try:
        rows = parse_revolut_csv(fh)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    for row in rows:
        db.add(Transaction(**row))
    db.commit()

    return {"imported": len(rows), "filename": file.filename}


@app.get("/summary")
def summary(db: Session = Depends(get_db)):
    transactions = db.query(Transaction).all()
    income = sum(t.amount for t in transactions if t.type == "income")
    expenses = sum(t.amount for t in transactions if t.type == "expense")
    return {
        "total_income": income,
        "total_expenses": expenses,
        "balance": income - expenses,
        "transaction_count": len(transactions),
    }
