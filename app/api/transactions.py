from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.database import get_db
from app.models.entities import Transaction, User
from app.schemas.contracts import TransactionIn, TransactionOut
from app.services.categorization import detect_category

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.post("", response_model=TransactionOut, status_code=201)
def create_transaction(
    payload: TransactionIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    category = payload.category or detect_category(payload.merchant_name, payload.type)
    tx = Transaction(
        user_id=current_user.id,
        amount=payload.amount,
        merchant_name=payload.merchant_name,
        category=category,
        type=payload.type,
        currency=payload.currency,
        channel=payload.channel,
        external_id=payload.external_id,
        created_at=payload.created_at or datetime.now(timezone.utc),
    )
    db.add(tx)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Транзакция с таким external_id уже существует") from exc
    db.refresh(tx)
    return tx


@router.get("", response_model=list[TransactionOut])
def list_transactions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    limit: int = Query(default=50, ge=1, le=200),
    category: Optional[str] = None,
):
    q = select(Transaction).where(Transaction.user_id == current_user.id)
    if category:
        q = q.where(Transaction.category == category)
    rows = db.scalars(q.order_by(desc(Transaction.created_at)).limit(limit)).all()
    return rows


@router.post("/import-demo", response_model=list[TransactionOut], status_code=201)
def import_demo_transactions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    now = datetime.now(timezone.utc)
    demo = [
        ("Korzinka", 125000, "expense", 1),
        ("Yandex Go", 42000, "expense", 2),
        ("Uzum Market", 310000, "expense", 3),
        ("Coffee House", 28000, "expense", 4),
        ("Salary", 4200000, "income", 6),
        ("Yandex Go", 39000, "expense", 7),
        ("Netflix", 89900, "expense", 8),
        ("Makro", 180000, "expense", 10),
        ("Transfer to friend", 150000, "expense", 12),
    ]
    created = []
    for merchant, amount, tx_type, days_ago in demo:
        tx = Transaction(
            user_id=current_user.id,
            amount=amount,
            merchant_name=merchant,
            category=detect_category(merchant, tx_type),
            type=tx_type,
            currency="UZS",
            created_at=now - timedelta(days=days_ago),
        )
        db.add(tx)
        created.append(tx)

    db.commit()
    for tx in created:
        db.refresh(tx)
    return created
