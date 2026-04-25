from datetime import datetime, timezone

from sqlalchemy import select

from app.db.database import SessionLocal
from app.models.entities import User
from app.services.analytics import build_weekly_report, store_weekly_report
from app.services.insights import generate_and_store_insights


def weekly_batch_job() -> None:
    db = SessionLocal()
    try:
        users = db.scalars(select(User)).all()
        for user in users:
            report_data = build_weekly_report(db, user.id, as_of=datetime.now(timezone.utc))
            store_weekly_report(db, user.id, report_data)
            generate_and_store_insights(db, user.id)
    finally:
        db.close()
