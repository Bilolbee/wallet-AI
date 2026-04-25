from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.database import get_db
from app.models.entities import User
from app.schemas.contracts import DashboardOut, DemoRunOut, WeeklyReportOut
from app.services.analytics import build_dashboard, build_weekly_report, check_overspending_alerts, store_weekly_report
from app.services.demo import ensure_demo_planning_setup, seed_demo_transactions_for_user
from app.services.insights import generate_and_store_insights

router = APIRouter(prefix="/demo", tags=["demo"])


@router.post("/run", response_model=DemoRunOut)
def run_demo(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    created_count = seed_demo_transactions_for_user(db, current_user.id)
    setup = ensure_demo_planning_setup(db, current_user.id)
    report = build_weekly_report(db, current_user.id, as_of=datetime.now(timezone.utc))
    store_weekly_report(db, current_user.id, report)
    insights = generate_and_store_insights(db, current_user.id)
    alerts = check_overspending_alerts(db, current_user)
    dashboard = build_dashboard(db, current_user.id)

    return DemoRunOut(
        demo_transactions_created=created_count,
        budgets_created=setup["budgets_created"],
        auto_save_created=setup["auto_save_created"],
        insights_generated=len(insights),
        alerts_triggered=len(alerts),
        weekly_report=WeeklyReportOut(**report),
        dashboard=DashboardOut(**dashboard),
    )
