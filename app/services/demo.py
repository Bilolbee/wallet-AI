from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import AutoSaveRule, Budget, Transaction
from app.services.categorization import detect_category


def seed_demo_transactions_for_user(db: Session, user_id: int) -> int:
    now = datetime.now(timezone.utc)
    existing_count = db.scalar(select(Transaction.id).where(Transaction.user_id == user_id).limit(1))
    if existing_count:
        return 0

    demo = [
        ("Salary", Decimal("4200000"), "income", 20),
        ("Korzinka", Decimal("250000"), "expense", 8),
        ("Yandex Go", Decimal("45000"), "expense", 7),
        ("Coffee House", Decimal("35000"), "expense", 7),
        ("Uzum Market", Decimal("420000"), "expense", 6),
        ("Netflix", Decimal("89900"), "expense", 5),
        ("Yandex Go", Decimal("39000"), "expense", 4),
        ("Makro", Decimal("168000"), "expense", 3),
        ("Transfer to friend", Decimal("200000"), "expense", 2),
        ("Yandex Go", Decimal("47000"), "expense", 1),
    ]

    created = 0
    for merchant, amount, tx_type, days_ago in demo:
        db.add(
            Transaction(
                user_id=user_id,
                amount=amount,
                merchant_name=merchant,
                category=detect_category(merchant, tx_type),
                type=tx_type,
                currency="UZS",
                channel="card",
                created_at=now - timedelta(days=days_ago),
            )
        )
        created += 1
    db.commit()
    return created


def ensure_demo_planning_setup(db: Session, user_id: int) -> dict:
    created_budgets = 0
    month_key = datetime.now(timezone.utc).strftime("%Y-%m")

    budget_specs = [("taxi", Decimal("100000")), ("online_shopping", Decimal("250000"))]
    for category, limit in budget_specs:
        existing = db.scalar(
            select(Budget).where(Budget.user_id == user_id, Budget.month_key == month_key, Budget.category == category)
        )
        if not existing:
            db.add(Budget(user_id=user_id, category=category, monthly_limit=limit, spent_amount=0, month_key=month_key))
            created_budgets += 1

    rule = db.scalar(select(AutoSaveRule).where(AutoSaveRule.user_id == user_id))
    auto_save_created = 0
    if not rule:
        db.add(AutoSaveRule(user_id=user_id, percent=10, enabled=True))
        auto_save_created = 1

    db.commit()
    return {"budgets_created": created_budgets, "auto_save_created": auto_save_created}
