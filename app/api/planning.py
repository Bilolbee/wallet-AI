from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.database import get_db
from app.models.entities import AutoSaveRule, Budget, User
from app.schemas.contracts import (
    AutoSaveRuleIn,
    AutoSaveRuleOut,
    BudgetIn,
    BudgetOut,
    SalaryPlanIn,
    SalaryPlanOut,
)
from app.services.salary import apply_salary_plan

router = APIRouter(prefix="/planning", tags=["planning"])


@router.post("/budgets", response_model=BudgetOut, status_code=201)
def create_budget(payload: BudgetIn, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    budget = Budget(
        user_id=current_user.id,
        category=payload.category,
        monthly_limit=payload.monthly_limit,
        month_key=payload.month_key,
        spent_amount=0,
    )
    db.add(budget)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Бюджет для этой категории и месяца уже существует") from exc
    db.refresh(budget)
    return budget


@router.get("/budgets", response_model=list[BudgetOut])
def list_budgets(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.scalars(
        select(Budget).where(Budget.user_id == current_user.id).order_by(desc(Budget.created_at))
    ).all()


@router.post("/auto-save", response_model=AutoSaveRuleOut, status_code=201)
def set_auto_save_rule(
    payload: AutoSaveRuleIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = db.scalar(select(AutoSaveRule).where(AutoSaveRule.user_id == current_user.id))
    if existing:
        existing.percent = payload.percent
        existing.enabled = payload.enabled
        db.add(existing)
        db.commit()
        db.refresh(existing)
        return existing

    rule = AutoSaveRule(user_id=current_user.id, percent=payload.percent, enabled=payload.enabled)
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.get("/auto-save", response_model=Optional[AutoSaveRuleOut])
def get_auto_save_rule(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.scalar(select(AutoSaveRule).where(AutoSaveRule.user_id == current_user.id))


@router.post("/salary-mode", response_model=SalaryPlanOut)
def salary_mode(payload: SalaryPlanIn, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        data = apply_salary_plan(
            db=db,
            user_id=current_user.id,
            salary_amount=payload.salary_amount,
            savings_percent=payload.savings_percent,
            essentials_percent=payload.essentials_percent,
            emergency_percent=payload.emergency_percent,
            create_income_transaction=payload.create_income_transaction,
        )
        return SalaryPlanOut(**data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
