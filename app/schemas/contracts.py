from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserRegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=5, max_length=30)
    password: str = Field(min_length=6, max_length=64)
    salary_date: Optional[int] = Field(default=None, ge=1, le=31)


class UserLoginIn(BaseModel):
    phone: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    phone: str
    salary_date: Optional[int]
    is_admin: bool
    created_at: datetime


class TransactionIn(BaseModel):
    amount: Decimal = Field(gt=0)
    merchant_name: str = ""
    category: Optional[str] = None
    type: str = "expense"
    currency: str = "UZS"
    channel: Optional[str] = None
    external_id: Optional[str] = None
    created_at: Optional[datetime] = None


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    amount: Decimal
    merchant_name: str
    category: str
    type: str
    currency: str
    channel: Optional[str]
    external_id: Optional[str]
    created_at: datetime


class GoalIn(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    target_amount: Decimal = Field(gt=0)
    deadline: Optional[date] = None


class GoalTopUpIn(BaseModel):
    amount: Decimal = Field(gt=0)


class GoalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    target_amount: Decimal
    saved_amount: Decimal
    deadline: Optional[date]
    created_at: datetime


class BudgetIn(BaseModel):
    category: str
    monthly_limit: Decimal = Field(gt=0)
    month_key: str = Field(description="Format: YYYY-MM")


class BudgetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category: str
    monthly_limit: Decimal
    spent_amount: Decimal
    month_key: str


class AutoSaveRuleIn(BaseModel):
    percent: int = Field(ge=1, le=100)
    enabled: bool = True


class AutoSaveRuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    percent: int
    enabled: bool
    created_at: datetime


class SalaryPlanIn(BaseModel):
    salary_amount: Decimal = Field(gt=0)
    savings_percent: int = Field(default=20, ge=0, le=100)
    essentials_percent: int = Field(default=30, ge=0, le=100)
    emergency_percent: int = Field(default=10, ge=0, le=100)
    create_income_transaction: bool = True


class SalaryPlanOut(BaseModel):
    salary_amount: Decimal
    savings_amount: Decimal
    essentials_amount: Decimal
    emergency_amount: Decimal
    free_amount: Decimal
    auto_saved_amount: Decimal


class WeeklyReportOut(BaseModel):
    week_start: date
    total_spent: Decimal
    previous_week_spent: Decimal
    change_percent: float
    category_breakdown: dict[str, Decimal]
    generated_at: datetime


class AIInsightOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    message: str
    type: str
    confidence: int
    created_at: datetime


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    alert_type: str
    message: str
    threshold_value: Optional[Decimal]
    current_value: Optional[Decimal]
    triggered_at: datetime
    resolved_at: Optional[datetime]


class DashboardOut(BaseModel):
    total_balance: Decimal
    this_month_spent: Decimal
    savings_progress_percent: float
    weekly_trend: list[dict[str, Any]]
    recent_transactions: list[TransactionOut]
    ai_tip: str


class AdminStatsOut(BaseModel):
    total_users: int
    active_users_last_7_days: int
    total_transactions: int
    top_spending_categories: list[dict[str, Any]]
    generated_reports: int


class ChatIn(BaseModel):
    message: str = Field(min_length=2, max_length=500)


class ChatOut(BaseModel):
    reply: str
    used_context: dict[str, Any]


class DemoRunOut(BaseModel):
    demo_transactions_created: int
    budgets_created: int
    auto_save_created: int
    insights_generated: int
    alerts_triggered: int
    weekly_report: WeeklyReportOut
    dashboard: DashboardOut
