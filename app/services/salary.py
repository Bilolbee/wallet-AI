from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.entities import AutoSaveRule, Transaction


def apply_salary_plan(
    db: Session,
    user_id: int,
    salary_amount: Decimal,
    savings_percent: int,
    essentials_percent: int,
    emergency_percent: int,
    create_income_transaction: bool = True,
) -> dict:
    total_defined = savings_percent + essentials_percent + emergency_percent
    if total_defined > 100:
        raise ValueError("Сумма процентов не должна превышать 100.")

    savings_amount = (salary_amount * Decimal(savings_percent)) / Decimal(100)
    essentials_amount = (salary_amount * Decimal(essentials_percent)) / Decimal(100)
    emergency_amount = (salary_amount * Decimal(emergency_percent)) / Decimal(100)
    free_amount = salary_amount - savings_amount - essentials_amount - emergency_amount

    auto_rule = db.query(AutoSaveRule).filter(AutoSaveRule.user_id == user_id, AutoSaveRule.enabled.is_(True)).first()
    auto_saved_amount = Decimal(0)
    if auto_rule:
        auto_saved_amount = (salary_amount * Decimal(auto_rule.percent)) / Decimal(100)

    if create_income_transaction:
        income_tx = Transaction(
            user_id=user_id,
            amount=salary_amount,
            merchant_name="Salary",
            category="salary",
            type="income",
            currency="UZS",
            created_at=datetime.now(timezone.utc),
        )
        db.add(income_tx)

    if auto_saved_amount > 0:
        auto_save_tx = Transaction(
            user_id=user_id,
            amount=auto_saved_amount,
            merchant_name="Auto Save",
            category="savings",
            type="expense",
            currency="UZS",
            channel="internal",
            created_at=datetime.now(timezone.utc),
        )
        db.add(auto_save_tx)

    db.commit()

    return {
        "salary_amount": salary_amount,
        "savings_amount": savings_amount,
        "essentials_amount": essentials_amount,
        "emergency_amount": emergency_amount,
        "free_amount": free_amount,
        "auto_saved_amount": auto_saved_amount,
    }
