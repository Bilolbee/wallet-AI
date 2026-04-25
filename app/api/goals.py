from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.database import get_db
from app.models.entities import Goal, User
from app.schemas.contracts import GoalIn, GoalOut, GoalTopUpIn

router = APIRouter(prefix="/goals", tags=["goals"])


@router.post("", response_model=GoalOut, status_code=201)
def create_goal(payload: GoalIn, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    goal = Goal(
        user_id=current_user.id,
        title=payload.title,
        target_amount=payload.target_amount,
        saved_amount=Decimal("0"),
        deadline=payload.deadline,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal


@router.get("", response_model=list[GoalOut])
def list_goals(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.scalars(
        select(Goal).where(Goal.user_id == current_user.id).order_by(desc(Goal.created_at))
    ).all()


@router.post("/{goal_id}/top-up", response_model=GoalOut)
def top_up_goal(
    goal_id: int,
    payload: GoalTopUpIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    goal = db.scalar(select(Goal).where(Goal.id == goal_id, Goal.user_id == current_user.id))
    if not goal:
        raise HTTPException(status_code=404, detail="Цель не найдена")
    goal.saved_amount = Decimal(goal.saved_amount) + payload.amount
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal
