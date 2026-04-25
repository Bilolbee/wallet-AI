from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Optional

from openai import OpenAI
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.entities import AIInsight, Transaction


CATEGORY_RU = {
    "taxi": "такси",
    "cafe": "кафе",
    "grocery": "продукты",
    "online_shopping": "онлайн-покупки",
    "subscription": "подписки",
    "transfer": "переводы",
    "salary": "зарплата",
    "income": "доход",
    "other": "прочее",
    "savings": "накопления",
}


def _ru_category(category: str) -> str:
    return CATEGORY_RU.get(category, category)


def _rule_based_insights(db: Session, user_id: int) -> list[str]:
    now = datetime.now(timezone.utc)
    last_30 = now - timedelta(days=30)
    last_10 = now - timedelta(days=10)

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

    tips: list[str] = []
    if top_categories:
        c, total = top_categories[0]
        tips.append(
            f"За последние 30 дней самая затратная категория: {_ru_category(c)} ({Decimal(total):.2f} UZS)."
        )
        if c == "taxi":
            tips.append("Расходы на такси высокие. При частичном переходе на общественный транспорт можно заметно экономить каждый месяц.")

    small_spends = Decimal(
        db.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                Transaction.user_id == user_id,
                Transaction.type == "expense",
                Transaction.created_at >= last_10,
                Transaction.amount <= 50000,
            )
        )
        or 0
    )
    if small_spends > 0:
        tips.append(f"За последние 10 дней мелкие расходы составили {small_spends:.2f} UZS.")

    if not tips:
        tips.append("Расходы стабильны. Продолжайте в том же темпе и направляйте минимум 10% в накопления.")
    return tips


def _llm_refine_text(raw_tips: list[str]) -> Optional[str]:
    if not settings.openai_api_key:
        return None
    try:
        client = OpenAI(api_key=settings.openai_api_key)
        prompt = (
            "You are a personal finance coach. Rewrite these tips into concise weekly guidance in Russian.\n"
            + "\n".join(f"- {tip}" for tip in raw_tips)
        )
        response = client.responses.create(
            model=settings.openai_model,
            input=prompt,
            max_output_tokens=180,
        )
        return (response.output_text or "").strip() or None
    except Exception:
        return None


def generate_and_store_insights(db: Session, user_id: int) -> list[AIInsight]:
    raw_tips = _rule_based_insights(db, user_id)
    llm_tip = _llm_refine_text(raw_tips)

    messages = [llm_tip] if llm_tip else raw_tips
    saved: list[AIInsight] = []
    for message in messages:
        insight = AIInsight(user_id=user_id, message=message, type="spending", confidence=85 if llm_tip else 75)
        db.add(insight)
        saved.append(insight)
    db.commit()
    for insight in saved:
        db.refresh(insight)
    return saved
