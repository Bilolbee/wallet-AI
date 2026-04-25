from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select

from app.core.security import get_password_hash
from app.db.database import Base, SessionLocal, engine
from app.models.entities import AutoSaveRule, Budget, Goal, Transaction, User
from app.services.categorization import detect_category


def run_seed() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.phone == "+998901234567"))
        if not user:
            user = User(
                full_name="Demo User",
                phone="+998901234567",
                password_hash=get_password_hash("demo1234"),
                salary_date=5,
                is_admin=True,
            )
            db.add(user)
            db.commit()
            db.refresh(user)

        has_tx = db.scalar(select(Transaction.id).where(Transaction.user_id == user.id))
        if not has_tx:
            now = datetime.now(timezone.utc)
            sample = [
                ("Salary", Decimal("4200000"), "income", 20),
                ("Korzinka", Decimal("250000"), "expense", 6),
                ("Yandex Go", Decimal("43000"), "expense", 5),
                ("Yandex Go", Decimal("39000"), "expense", 4),
                ("Uzum Market", Decimal("310000"), "expense", 3),
                ("Coffee House", Decimal("28000"), "expense", 2),
                ("Makro", Decimal("178000"), "expense", 1),
            ]
            for merchant, amount, tx_type, days_ago in sample:
                tx = Transaction(
                    user_id=user.id,
                    amount=amount,
                    merchant_name=merchant,
                    category=detect_category(merchant, tx_type),
                    type=tx_type,
                    currency="UZS",
                    created_at=now - timedelta(days=days_ago),
                )
                db.add(tx)
            db.commit()

        has_goal = db.scalar(select(Goal.id).where(Goal.user_id == user.id))
        if not has_goal:
            db.add(
                Goal(
                    user_id=user.id,
                    title="iPhone",
                    target_amount=Decimal("12000000"),
                    saved_amount=Decimal("2500000"),
                    deadline=(datetime.now(timezone.utc) + timedelta(days=180)).date(),
                )
            )
            db.commit()

        has_budget = db.scalar(select(Budget.id).where(Budget.user_id == user.id))
        if not has_budget:
            month_key = datetime.now(timezone.utc).strftime("%Y-%m")
            db.add(Budget(user_id=user.id, category="taxi", monthly_limit=Decimal("250000"), month_key=month_key))
            db.add(Budget(user_id=user.id, category="online_shopping", monthly_limit=Decimal("500000"), month_key=month_key))
            db.commit()

        has_rule = db.scalar(select(AutoSaveRule.id).where(AutoSaveRule.user_id == user.id))
        if not has_rule:
            db.add(AutoSaveRule(user_id=user.id, percent=10, enabled=True))
            db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
    print("Seed completed")
