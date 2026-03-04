from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class TimeAuditMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=datetime.utcnow, onupdate=datetime.utcnow)


class Branch(Base, TimeAuditMixin):
    __tablename__ = "branches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255), unique=True)
    address: Mapped[str] = mapped_column(String(500), default="")
    phone: Mapped[str] = mapped_column(String(32), default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class User(Base, TimeAuditMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(255), default="")
    role: Mapped[str] = mapped_column(String(32), index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    branch_id: Mapped[int | None] = mapped_column(ForeignKey("branches.id"), nullable=True)

    branch = relationship("Branch")


class Customer(Base, TimeAuditMixin):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"), index=True)
    full_name: Mapped[str] = mapped_column(String(255), index=True)
    phone: Mapped[str] = mapped_column(String(32), index=True)
    email: Mapped[str] = mapped_column(String(255), default="")
    address: Mapped[str] = mapped_column(String(500), default="")
    notes: Mapped[str] = mapped_column(Text, default="")

    branch = relationship("Branch")
    pets = relationship("Pet", back_populates="customer", cascade="all,delete")


class Pet(Base, TimeAuditMixin):
    __tablename__ = "pets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"), index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    species: Mapped[str] = mapped_column(String(32), index=True)
    breed: Mapped[str] = mapped_column(String(255), default="")
    sex: Mapped[str] = mapped_column(String(16), default="")
    age_months: Mapped[int] = mapped_column(Integer, default=0)
    weight_kg: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    color: Mapped[str] = mapped_column(String(64), default="")
    microchip_code: Mapped[str] = mapped_column(String(64), default="")
    medical_alerts: Mapped[str] = mapped_column(Text, default="")

    branch = relationship("Branch")
    customer = relationship("Customer", back_populates="pets")
    encounters = relationship("Encounter", back_populates="pet", cascade="all,delete")


class Encounter(Base, TimeAuditMixin):
    __tablename__ = "encounters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"), index=True)
    pet_id: Mapped[int] = mapped_column(ForeignKey("pets.id"), index=True)
    doctor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    visit_type: Mapped[str] = mapped_column(String(64), default="Khám bệnh")
    status: Mapped[str] = mapped_column(String(32), default="OPEN")
    chief_complaint: Mapped[str] = mapped_column(Text, default="")
    subjective: Mapped[str] = mapped_column(Text, default="")
    objective: Mapped[str] = mapped_column(Text, default="")
    assessment: Mapped[str] = mapped_column(Text, default="")
    plan: Mapped[str] = mapped_column(Text, default="")

    branch = relationship("Branch")
    pet = relationship("Pet", back_populates="encounters")
    doctor = relationship("User")
    attachments = relationship("Attachment", back_populates="encounter", cascade="all,delete")
    prescriptions = relationship("Prescription", back_populates="encounter", cascade="all,delete")
    injections = relationship("InjectionPlan", back_populates="encounter", cascade="all,delete")


class Attachment(Base, TimeAuditMixin):
    __tablename__ = "attachments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"), index=True)
    encounter_id: Mapped[int] = mapped_column(ForeignKey("encounters.id"), index=True)
    file_name: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(128), default="application/octet-stream")
    file_size: Mapped[int] = mapped_column(Integer, default=0)
    storage_key: Mapped[str] = mapped_column(String(500), unique=True)
    note: Mapped[str] = mapped_column(Text, default="")

    branch = relationship("Branch")
    encounter = relationship("Encounter", back_populates="attachments")


class InventoryItem(Base, TimeAuditMixin):
    __tablename__ = "inventory_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"), index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    sku: Mapped[str] = mapped_column(String(64), default="", index=True)
    unit: Mapped[str] = mapped_column(String(32), default="unit")
    reorder_level: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    branch = relationship("Branch")
    batches = relationship("InventoryBatch", back_populates="item", cascade="all,delete")


class InventoryBatch(Base, TimeAuditMixin):
    __tablename__ = "inventory_batches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"), index=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("inventory_items.id"), index=True)
    batch_code: Mapped[str] = mapped_column(String(64), index=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    quantity_on_hand: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    cost_price: Mapped[float] = mapped_column(Numeric(12, 2), default=0)

    branch = relationship("Branch")
    item = relationship("InventoryItem", back_populates="batches")
    txns = relationship("InventoryTxn", back_populates="batch", cascade="all,delete")


class InventoryTxn(Base, TimeAuditMixin):
    __tablename__ = "inventory_txns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"), index=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("inventory_items.id"), index=True)
    batch_id: Mapped[int | None] = mapped_column(ForeignKey("inventory_batches.id"), nullable=True)
    txn_type: Mapped[str] = mapped_column(String(32), index=True)
    quantity: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    note: Mapped[str] = mapped_column(String(500), default="")
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    branch = relationship("Branch")
    item = relationship("InventoryItem")
    batch = relationship("InventoryBatch", back_populates="txns")
    user = relationship("User")


class Prescription(Base, TimeAuditMixin):
    __tablename__ = "prescriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"), index=True)
    encounter_id: Mapped[int] = mapped_column(ForeignKey("encounters.id"), index=True)
    doctor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="OPEN")
    note: Mapped[str] = mapped_column(Text, default="")

    branch = relationship("Branch")
    encounter = relationship("Encounter", back_populates="prescriptions")
    doctor = relationship("User")
    items = relationship("PrescriptionItem", back_populates="prescription", cascade="all,delete")


class PrescriptionItem(Base, TimeAuditMixin):
    __tablename__ = "prescription_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"), index=True)
    prescription_id: Mapped[int] = mapped_column(ForeignKey("prescriptions.id"), index=True)
    encounter_id: Mapped[int] = mapped_column(ForeignKey("encounters.id"), index=True)
    inventory_item_id: Mapped[int] = mapped_column(ForeignKey("inventory_items.id"), index=True)
    dosage: Mapped[str] = mapped_column(String(255), default="")
    frequency: Mapped[str] = mapped_column(String(255), default="")
    duration_days: Mapped[int] = mapped_column(Integer, default=0)
    quantity: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    note: Mapped[str] = mapped_column(Text, default="")

    branch = relationship("Branch")
    prescription = relationship("Prescription", back_populates="items")
    encounter = relationship("Encounter")
    inventory_item = relationship("InventoryItem")


class InjectionPlan(Base, TimeAuditMixin):
    __tablename__ = "injection_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"), index=True)
    encounter_id: Mapped[int] = mapped_column(ForeignKey("encounters.id"), index=True)
    inventory_item_id: Mapped[int] = mapped_column(ForeignKey("inventory_items.id"), index=True)
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="PLANNED")
    note: Mapped[str] = mapped_column(Text, default="")
    performed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    performed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)

    branch = relationship("Branch")
    encounter = relationship("Encounter", back_populates="injections")
    inventory_item = relationship("InventoryItem")
    performed_by = relationship("User")


class GroomingService(Base, TimeAuditMixin):
    __tablename__ = "grooming_services"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"), index=True)
    code: Mapped[str] = mapped_column(String(64), index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    category: Mapped[str] = mapped_column(String(64), default="GROOMING")
    duration_minutes: Mapped[int] = mapped_column(Integer, default=30)
    price: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    branch = relationship("Branch")


class GroomingOrder(Base, TimeAuditMixin):
    __tablename__ = "grooming_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"), index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), index=True)
    pet_id: Mapped[int] = mapped_column(ForeignKey("pets.id"), index=True)
    assigned_doctor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="NEW")
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    note: Mapped[str] = mapped_column(Text, default="")

    branch = relationship("Branch")
    customer = relationship("Customer")
    pet = relationship("Pet")
    assigned_doctor = relationship("User")
    items = relationship("GroomingOrderItem", back_populates="order", cascade="all,delete")


class GroomingOrderItem(Base, TimeAuditMixin):
    __tablename__ = "grooming_order_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"), index=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("grooming_orders.id"), index=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("grooming_services.id"), index=True)
    quantity: Mapped[float] = mapped_column(Numeric(12, 2), default=1)
    unit_price: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    line_total: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    note: Mapped[str] = mapped_column(Text, default="")

    branch = relationship("Branch")
    order = relationship("GroomingOrder", back_populates="items")
    service = relationship("GroomingService")


class Invoice(Base, TimeAuditMixin):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"), index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), index=True)
    pet_id: Mapped[int | None] = mapped_column(ForeignKey("pets.id"), nullable=True)
    encounter_id: Mapped[int | None] = mapped_column(ForeignKey("encounters.id"), nullable=True)
    grooming_order_id: Mapped[int | None] = mapped_column(ForeignKey("grooming_orders.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="OPEN")
    subtotal: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    discount_amount: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    total_amount: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    paid_amount: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=datetime.utcnow)
    note: Mapped[str] = mapped_column(Text, default="")
    cashier_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    branch = relationship("Branch")
    customer = relationship("Customer")
    pet = relationship("Pet")
    encounter = relationship("Encounter")
    grooming_order = relationship("GroomingOrder")
    cashier = relationship("User")
    items = relationship("InvoiceItem", back_populates="invoice", cascade="all,delete")
    payments = relationship("InvoicePayment", back_populates="invoice", cascade="all,delete")


class InvoiceItem(Base, TimeAuditMixin):
    __tablename__ = "invoice_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"), index=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoices.id"), index=True)
    source_type: Mapped[str] = mapped_column(String(32), default="MANUAL")
    source_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    description: Mapped[str] = mapped_column(String(500), default="")
    quantity: Mapped[float] = mapped_column(Numeric(12, 2), default=1)
    unit_price: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    line_total: Mapped[float] = mapped_column(Numeric(12, 2), default=0)

    branch = relationship("Branch")
    invoice = relationship("Invoice", back_populates="items")


class InvoicePayment(Base, TimeAuditMixin):
    __tablename__ = "invoice_payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"), index=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoices.id"), index=True)
    payment_method: Mapped[str] = mapped_column(String(32), default="CASH")
    amount: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=datetime.utcnow)
    note: Mapped[str] = mapped_column(String(500), default="")
    cashier_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    branch = relationship("Branch")
    invoice = relationship("Invoice", back_populates="payments")
    cashier = relationship("User")
