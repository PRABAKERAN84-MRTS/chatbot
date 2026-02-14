from dataclasses import dataclass


@dataclass
class User:
    id: int
    username: str
    password_hash: str
    created_at: str


@dataclass
class Expense:
    id: int
    user_id: int
    date: str
    amount: float
    category: str
    payment_method: str
    notes: str
    vendor: str
    tags: str
    recurring_frequency: str
    next_due_date: str
    created_at: str
    updated_at: str


@dataclass
class CategoryBudget:
    id: int
    user_id: int
    name: str
    monthly_budget: float
