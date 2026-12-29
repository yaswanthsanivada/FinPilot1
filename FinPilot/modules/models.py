"""SQLAlchemy ORM metadata for normalized FinPilot persistence."""
from sqlalchemy import Column, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class Business(Base):
    __tablename__ = "businesses"
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    base_currency = Column(String(16), nullable=False, default="INR")
    created_at = Column(Text)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False)
    display_name = Column(String(255), nullable=False)
    password_hash = Column(Text, nullable=False)
    password_salt = Column(Text, nullable=False)
    is_active = Column(Integer, nullable=False, default=1)
    created_at = Column(Text)


class Membership(Base):
    __tablename__ = "memberships"
    id = Column(Integer, primary_key=True)
    business_id = Column(Integer, ForeignKey("businesses.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    role = Column(String(64), nullable=False)
    __table_args__ = (UniqueConstraint("business_id", "user_id"),)


class Budget(Base):
    __tablename__ = "budgets"
    id = Column(Integer, primary_key=True)
    business_id = Column(Integer, ForeignKey("businesses.id"), nullable=False)
    category = Column(String(255), nullable=False)
    category_type = Column(String(32), nullable=False, default="expense")
    period = Column(String(32), nullable=False)
    budgeted = Column(Float, nullable=False, default=0)
    actual = Column(Float, nullable=False, default=0)
    notes = Column(Text)


class Scenario(Base):
    __tablename__ = "scenarios"
    id = Column(Integer, primary_key=True)
    business_id = Column(Integer, ForeignKey("businesses.id"), nullable=False)
    name = Column(String(255), nullable=False)
    dm = Column(Float, nullable=False)
    dl = Column(Float, nullable=False)
    mo = Column(Float, nullable=False)
    quantity = Column(Float, nullable=False)
    selling_price = Column(Float, nullable=False)
    variable_cost = Column(Float, nullable=False)
    fixed_cost = Column(Float, nullable=False)
    created_at = Column(Text)


class RevenueRecord(Base):
    __tablename__ = "revenue_records"
    id = Column(Integer, primary_key=True)
    business_id = Column(Integer, ForeignKey("businesses.id"), nullable=False)
    period = Column(String(32), nullable=False)
    category = Column(String(255), nullable=False)
    amount = Column(Float, nullable=False)
    quantity = Column(Float, nullable=False, default=0)
    notes = Column(Text)
    created_at = Column(Text)


class ExpenseRecord(Base):
    __tablename__ = "expense_records"
    id = Column(Integer, primary_key=True)
    business_id = Column(Integer, ForeignKey("businesses.id"), nullable=False)
    period = Column(String(32), nullable=False)
    category = Column(String(255), nullable=False)
    amount = Column(Float, nullable=False)
    notes = Column(Text)
    created_at = Column(Text)


class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True)
    business_id = Column(Integer, ForeignKey("businesses.id"), nullable=False)
    name = Column(String(255), nullable=False)
    sku = Column(String(128))
    unit_cost = Column(Float, nullable=False, default=0)
    selling_price = Column(Float, nullable=False, default=0)
    reorder_level = Column(Float, nullable=False, default=0)
    __table_args__ = (UniqueConstraint("business_id", "sku"),)


class InventoryTransaction(Base):
    __tablename__ = "inventory_transactions"
    id = Column(Integer, primary_key=True)
    business_id = Column(Integer, ForeignKey("businesses.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    movement_type = Column(String(32), nullable=False)
    quantity = Column(Float, nullable=False)
    unit_cost = Column(Float, nullable=False, default=0)
    reference = Column(Text)
    period = Column(String(32), nullable=False)
    created_at = Column(Text)


class CashTransaction(Base):
    __tablename__ = "cash_transactions"
    id = Column(Integer, primary_key=True)
    business_id = Column(Integer, ForeignKey("businesses.id"), nullable=False)
    period = Column(String(32), nullable=False)
    category = Column(String(255), nullable=False)
    cash_flow_type = Column(String(32), nullable=False)
    direction = Column(String(16), nullable=False)
    amount = Column(Float, nullable=False)
    counterparty = Column(Text)
    due_date = Column(Text)
    status = Column(String(32), nullable=False, default="recorded")
    notes = Column(Text)
    created_at = Column(Text)


class FinancialAlert(Base):
    __tablename__ = "financial_alerts"
    id = Column(Integer, primary_key=True)
    business_id = Column(Integer, ForeignKey("businesses.id"), nullable=False)
    period = Column(String(32), nullable=False)
    category = Column(String(255), nullable=False)
    issue = Column(Text, nullable=False)
    severity = Column(String(16), nullable=False)
    baseline = Column(Float)
    actual = Column(Float)
    deviation = Column(Float)
    suggested_action = Column(Text, nullable=False)
    resolved = Column(Integer, nullable=False, default=0)
    created_at = Column(Text)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True)
    business_id = Column(Integer, ForeignKey("businesses.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"))
    action = Column(String(255), nullable=False)
    entity_type = Column(String(255), nullable=False)
    entity_id = Column(Integer)
    details = Column(Text)
    created_at = Column(Text)


class SchemaMigration(Base):
    __tablename__ = "schema_migrations"
    version = Column(Integer, primary_key=True)
    applied_at = Column(Text)
