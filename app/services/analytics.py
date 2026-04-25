from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import and_, case, desc, func, select
from sqlalchemy.orm import Session

from app.models.entities import Alert, Budget, Goal, Transaction, User, WeeklyReport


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


def get_week_start(dt: datetime) -> date:
    return (dt - timedelta(days=dt.weekday())).date()


def date_bounds_for_week(target: datetime) -> tuple[datetime, datetime]:
    start = datetime.combine(get_week_start(target), time.min, tzinfo=timezone.utc)
    end = start + timedelta(days=7)
    return start, end


def month_key_from_datetime(dt: datetime) -> str:
    return dt.strftime("%Y-%m")


def monthly_spending(db: Session, user_id: int, month_key: str) -> Decimal:
    start = datetime.strptime(f"{month_key}-01", "%Y-%m-%d").replace(tzinfo=timezone.utc)
    if start.month == 12:
        end = datetime(start.year + 1, 1, 1, tzinfo=timezone.utc)
    else:
        end = datetime(start.year, start.month + 1, 1, tzinfo=timezone.utc)

    q = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
        Transaction.user_id == user_id,
        Transaction.type == "expense",
        Transaction.created_at >= start,
        Transaction.created_at < end,
    )
    return Decimal(db.scalar(q) or 0)


def category_breakdown(db: Session, user_id: int, start: datetime, end: datetime) -> dict[str, Decimal]:
    q = (
        select(Transaction.category, func.coalesce(func.sum(Transaction.amount), 0))
        .where(
            Transaction.user_id == user_id,
            Transaction.type == "expense",
            Transaction.created_at >= start,
            Transaction.created_at < end,
        )
        .group_by(Transaction.category)
    )
    result = {}
    for category, total in db.execute(q).all():
        result[category] = Decimal(total or 0)
    return result


def build_weekly_report(db: Session, user_id: int, as_of: Optional[datetime] = None) -> dict[str, Any]:
    now = as_of or datetime.now(timezone.utc)
    start, end = date_bounds_for_week(now)
    prev_start = start - timedelta(days=7)
    prev_end = start

    current_spent = Decimal(
        db.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                Transaction.user_id == user_id,
                Transaction.type == "expense",
                Transaction.created_at >= start,
                Transaction.created_at < end,
            )
        )
        or 0
    )
    previous_spent = Decimal(
        db.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                Transaction.user_id == user_id,
                Transaction.type == "expense",
                Transaction.created_at >= prev_start,
                Transaction.created_at < prev_end,
            )
        )
        or 0
    )

    if previous_spent == 0:
        change_percent = 100.0 if current_spent > 0 else 0.0
    else:
        change_percent = float(((current_spent - previous_spent) / previous_spent) * 100)

    breakdown = category_breakdown(db, user_id, start, end)
    return {
        "week_start": start.date(),
        "total_spent": current_spent,
        "previous_week_spent": previous_spent,
        "change_percent": round(change_percent, 2),
        "category_breakdown": breakdown,
        "generated_at": datetime.now(timezone.utc),
    }


def store_weekly_report(db: Session, user_id: int, report_data: dict[str, Any]) -> WeeklyReport:
    existing = db.scalar(
        select(WeeklyReport).where(WeeklyReport.user_id == user_id, WeeklyReport.week_start == report_data["week_start"])
    )
    payload = {
        "total_spent": str(report_data["total_spent"]),
        "previous_week_spent": str(report_data["previous_week_spent"]),
        "change_percent": report_data["change_percent"],
        "category_breakdown": {k: str(v) for k, v in report_data["category_breakdown"].items()},
        "generated_at": report_data["generated_at"].isoformat(),
    }
    if existing:
        existing.summary_json = payload
        db.add(existing)
        db.commit()
        db.refresh(existing)
        return existing

    report = WeeklyReport(user_id=user_id, week_start=report_data["week_start"], summary_json=payload)
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def build_dashboard(db: Session, user_id: int) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    month_key = month_key_from_datetime(now)
    month_spent = monthly_spending(db, user_id, month_key)

    income_sum = Decimal(
        db.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                Transaction.user_id == user_id,
                Transaction.type == "income",
            )
        )
        or 0
    )
    expense_sum = Decimal(
        db.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                Transaction.user_id == user_id,
                Transaction.type == "expense",
            )
        )
        or 0
    )
    total_balance = income_sum - expense_sum

    goals = db.scalars(select(Goal).where(Goal.user_id == user_id)).all()
    target_total = sum((Decimal(g.target_amount) for g in goals), Decimal(0))
    saved_total = sum((Decimal(g.saved_amount) for g in goals), Decimal(0))
    savings_progress = float((saved_total / target_total) * 100) if target_total > 0 else 0.0

    four_weeks_ago = now - timedelta(days=28)
    rows = db.execute(
        select(
            func.date(Transaction.created_at).label("day"),
            func.coalesce(
                func.sum(case((Transaction.type == "expense", Transaction.amount), else_=0)),
                0,
            ).label("spent"),
        )
        .where(Transaction.user_id == user_id, Transaction.created_at >= four_weeks_ago)
        .group_by(func.date(Transaction.created_at))
        .order_by(func.date(Transaction.created_at))
    ).all()
    daily_map = defaultdict(Decimal)
    for day, spent in rows:
        daily_map[str(day)] = Decimal(spent or 0)
    trend = [{"date": d, "spent": v} for d, v in daily_map.items()]

    recent = db.scalars(
        select(Transaction)
        .where(Transaction.user_id == user_id)
        .order_by(desc(Transaction.created_at))
        .limit(5)
    ).all()

    ai_tip = "Чтобы снизить расходы, установите лимит на такси на эту неделю."
    return {
        "total_balance": total_balance,
        "this_month_spent": month_spent,
        "savings_progress_percent": round(savings_progress, 2),
        "weekly_trend": trend,
        "recent_transactions": recent,
        "ai_tip": ai_tip,
    }


def check_overspending_alerts(db: Session, user: User) -> list[Alert]:
    now = datetime.now(timezone.utc)
    month_key = month_key_from_datetime(now)
    month_start = datetime.strptime(f"{month_key}-01", "%Y-%m-%d").replace(tzinfo=timezone.utc)
    if month_start.month == 12:
        month_end = datetime(month_start.year + 1, 1, 1, tzinfo=timezone.utc)
    else:
        month_end = datetime(month_start.year, month_start.month + 1, 1, tzinfo=timezone.utc)

    budgets = db.scalars(
        select(Budget).where(Budget.user_id == user.id, Budget.month_key == month_key)
    ).all()
    alerts: list[Alert] = []
    for budget in budgets:
        spent = Decimal(
            db.scalar(
                select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                    Transaction.user_id == user.id,
                    Transaction.type == "expense",
                    Transaction.category == budget.category,
                    Transaction.created_at >= month_start,
                    Transaction.created_at < month_end,
                )
            )
            or 0
        )
        budget.spent_amount = spent
        if spent > Decimal(budget.monthly_limit):
            alert = Alert(
                user_id=user.id,
                alert_type="overspending",
                message=f"Превышен лимит по категории {_ru_category(budget.category)}: {spent} / {budget.monthly_limit}",
                threshold_value=Decimal(budget.monthly_limit),
                current_value=spent,
            )
            db.add(alert)
            alerts.append(alert)
    db.commit()
    return alerts
