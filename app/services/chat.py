from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json

from openai import OpenAI
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.entities import Budget, Goal, Transaction


def _build_context(db: Session, user_id: int) -> dict:
    now = datetime.now(timezone.utc)
    last_30 = now - timedelta(days=30)
    month_key = now.strftime("%Y-%m")

    month_spent = Decimal(
        db.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                Transaction.user_id == user_id,
                Transaction.type == "expense",
                Transaction.created_at >= last_30,
            )
        )
        or 0
    )
    month_income = Decimal(
        db.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                Transaction.user_id == user_id,
                Transaction.type == "income",
                Transaction.created_at >= last_30,
            )
        )
        or 0
    )

    top_categories = db.execute(
        select(Transaction.category, func.coalesce(func.sum(Transaction.amount), 0).label("total"))
        .where(
            Transaction.user_id == user_id,
            Transaction.type == "expense",
            Transaction.created_at >= last_30,
        )
        .group_by(Transaction.category)
        .order_by(desc("total"))
        .limit(3)
    ).all()

    goals = db.scalars(select(Goal).where(Goal.user_id == user_id)).all()
    budgets = db.scalars(select(Budget).where(Budget.user_id == user_id, Budget.month_key == month_key)).all()

    recent_tx = db.scalars(
        select(Transaction)
        .where(Transaction.user_id == user_id)
        .order_by(desc(Transaction.created_at))
        .limit(5)
    ).all()

    return {
        "month_spent_last_30_days": str(month_spent),
        "month_income_last_30_days": str(month_income),
        "savings_potential": str(max(month_income - month_spent, Decimal(0))),
        "top_categories": [{"category": c, "total": str(Decimal(t))} for c, t in top_categories],
        "goals": [
            {
                "title": g.title,
                "target_amount": str(Decimal(g.target_amount)),
                "saved_amount": str(Decimal(g.saved_amount)),
            }
            for g in goals
        ],
        "budgets": [
            {
                "category": b.category,
                "monthly_limit": str(Decimal(b.monthly_limit)),
                "spent_amount": str(Decimal(b.spent_amount)),
            }
            for b in budgets
        ],
        "recent_transactions": [
            {
                "merchant": t.merchant_name,
                "amount": str(Decimal(t.amount)),
                "category": t.category,
                "type": t.type,
            }
            for t in recent_tx
        ],
    }


def _local_reply(message: str, context: dict) -> str:
    lower = message.lower()
    spent = Decimal(context["month_spent_last_30_days"])
    income = Decimal(context["month_income_last_30_days"])
    potential = Decimal(context["savings_potential"])

    if "1 млн" in lower or "1 mln" in lower or "1000000" in lower:
        if potential >= Decimal("1000000"):
            return (
                "У вас есть потенциал откладывать 1 млн в месяц. План: сначала включите автосейв 10%, "
                "затем сократите расходы в двух самых крупных категориях минимум на 15%."
            )
        return (
            "С текущим денежным потоком откладывать 1 млн сложнее. Рекомендация: ограничьте такси и онлайн-покупки, "
            "и включите автосейв по 250k в неделю, чтобы собрать 1 млн за 4 недели."
        )
    if "budget" in lower or "бюджет" in lower:
        return "Установите лимиты по крупным категориям: продукты, такси, онлайн-покупки. Проверяйте их еженедельно."
    if income > 0 and spent > income:
        return "Расходы выше доходов. В первую очередь сократите необязательные категории минимум на 20%."
    return (
        "Для старта попробуйте модель 60/25/15: "
        "60% essentials, 25% wants, 15% savings."
    )


def chat_finance_coach(db: Session, user_id: int, message: str) -> dict:
    context = _build_context(db, user_id)
    if not settings.openai_api_key:
        return {"reply": _local_reply(message, context), "used_context": context}

    try:
        client = OpenAI(api_key=settings.openai_api_key)
        system_prompt = (
            "You are a Russian-speaking personal finance coach. Answer briefly, practical, and numeric in Russian.\n"
            "Use the provided user context, do not invent unavailable data."
        )
        user_prompt = (
            f"User question: {message}\n"
            f"Context JSON: {json.dumps(context, ensure_ascii=False)}\n"
            "Give: 1) diagnosis 2) 3-step plan 3) exact monthly/weekly numbers."
        )
        response = client.responses.create(
            model=settings.openai_model,
            input=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            max_output_tokens=300,
        )
        reply = (response.output_text or "").strip()
        if not reply:
            reply = _local_reply(message, context)
        return {"reply": reply, "used_context": context}
    except Exception:
        return {"reply": _local_reply(message, context), "used_context": context}
