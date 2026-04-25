from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.api.deps import get_admin_user, get_current_user
from app.db.database import get_db
from app.models.entities import AIInsight, Alert, Transaction, User, WeeklyReport
from app.schemas.contracts import AIInsightOut, AdminStatsOut, AlertOut, DashboardOut, WeeklyReportOut
from app.services.analytics import build_dashboard, build_weekly_report, check_overspending_alerts, store_weekly_report
from app.services.insights import generate_and_store_insights

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/dashboard", response_model=DashboardOut)
def dashboard(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    data = build_dashboard(db, current_user.id)
    return DashboardOut(**data)


@router.get("/weekly-report", response_model=WeeklyReportOut)
def weekly_report(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    report = build_weekly_report(db, current_user.id, as_of=datetime.now(timezone.utc))
    return WeeklyReportOut(**report)


@router.post("/weekly-report/generate", response_model=WeeklyReportOut)
def generate_weekly_report(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    report = build_weekly_report(db, current_user.id, as_of=datetime.now(timezone.utc))
    store_weekly_report(db, current_user.id, report)
    return WeeklyReportOut(**report)


@router.post("/insights/generate", response_model=list[AIInsightOut])
def generate_insights(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    insights = generate_and_store_insights(db, current_user.id)
    return insights


@router.get("/insights", response_model=list[AIInsightOut])
def list_insights(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.scalars(
        select(AIInsight).where(AIInsight.user_id == current_user.id).order_by(desc(AIInsight.created_at)).limit(20)
    ).all()


@router.post("/alerts/check", response_model=list[AlertOut])
def check_alerts(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    alerts = check_overspending_alerts(db, current_user)
    return alerts


@router.get("/alerts", response_model=list[AlertOut])
def list_alerts(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.scalars(select(Alert).where(Alert.user_id == current_user.id).order_by(desc(Alert.triggered_at))).all()


@router.get("/alerts/history")
def alert_history(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rows = db.scalars(
        select(Alert).where(Alert.user_id == current_user.id).order_by(desc(Alert.triggered_at)).limit(100)
    ).all()
    return [
        {
            "id": row.id,
            "type": row.alert_type,
            "message": row.message,
            "triggered_at": row.triggered_at.isoformat() if row.triggered_at else None,
            "resolved_at": row.resolved_at.isoformat() if row.resolved_at else None,
            "status": "resolved" if row.resolved_at else "active",
        }
        for row in rows
    ]


@router.get("/admin/stats", response_model=AdminStatsOut)
def admin_stats(db: Session = Depends(get_db), admin_user: User = Depends(get_admin_user)):
    _ = admin_user
    seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)
    total_users = db.scalar(select(func.count(User.id))) or 0
    active_users = (
        db.scalar(select(func.count(func.distinct(Transaction.user_id))).where(Transaction.created_at >= seven_days_ago))
        or 0
    )
    total_transactions = db.scalar(select(func.count(Transaction.id))) or 0
    generated_reports = db.scalar(select(func.count(WeeklyReport.id))) or 0

    top_rows = db.execute(
        select(Transaction.category, func.coalesce(func.sum(Transaction.amount), 0).label("total"))
        .where(Transaction.type == "expense")
        .group_by(Transaction.category)
        .order_by(desc("total"))
        .limit(5)
    ).all()
    top_categories = [{"category": c, "total": Decimal(total)} for c, total in top_rows]

    return AdminStatsOut(
        total_users=int(total_users),
        active_users_last_7_days=int(active_users),
        total_transactions=int(total_transactions),
        top_spending_categories=top_categories,
        generated_reports=int(generated_reports),
    )
