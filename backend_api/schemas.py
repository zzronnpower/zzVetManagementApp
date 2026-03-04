from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class PageMeta(BaseModel):
    page: int
    page_size: int
    total: int
    total_pages: int


class PagedResult(BaseModel):
    items: list
    page: int
    page_size: int
    total: int
    total_pages: int


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class MeResponse(BaseModel):
    id: int
    role: str
    branch_id: int | None


class BranchCreate(BaseModel):
    code: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=255)
    address: str = ""
    phone: str = ""


class BranchUpdate(BaseModel):
    code: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=255)
    address: str = ""
    phone: str = ""
    is_active: bool = True


class BranchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    address: str
    phone: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class CustomerCreate(BaseModel):
    branch_id: int
    full_name: str
    phone: str
    email: str = ""
    address: str = ""
    notes: str = ""


class CustomerUpdate(BaseModel):
    branch_id: int
    full_name: str
    phone: str
    email: str = ""
    address: str = ""
    notes: str = ""


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    branch_id: int
    full_name: str
    phone: str
    email: str
    address: str
    notes: str
    created_at: datetime
    updated_at: datetime


class PetCreate(BaseModel):
    branch_id: int
    customer_id: int
    name: str
    species: str
    breed: str = ""
    sex: str = ""
    age_months: int = 0
    weight_kg: float = 0
    color: str = ""
    medical_alerts: str = ""


class PetUpdate(BaseModel):
    branch_id: int
    customer_id: int
    name: str
    species: str
    breed: str = ""
    sex: str = ""
    age_months: int = 0
    weight_kg: float = 0
    color: str = ""
    medical_alerts: str = ""


class PetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    branch_id: int
    customer_id: int
    name: str
    species: str
    breed: str
    sex: str
    age_months: int
    weight_kg: float
    color: str
    medical_alerts: str
    created_at: datetime
    updated_at: datetime


class InventoryItemCreate(BaseModel):
    branch_id: int
    name: str
    sku: str = ""
    unit: str = "unit"
    reorder_level: float = 0


class InventoryItemUpdate(BaseModel):
    branch_id: int
    name: str
    sku: str = ""
    unit: str = "unit"
    reorder_level: float = 0
    is_active: bool = True


class InventoryItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    branch_id: int
    name: str
    sku: str
    unit: str
    reorder_level: float
    is_active: bool
    created_at: datetime
    updated_at: datetime


class InventoryBatchCreate(BaseModel):
    item_id: int
    batch_code: str
    expiry_date: date | None = None
    quantity_on_hand: float
    cost_price: float = 0
    note: str = ""


class InventoryBatchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    branch_id: int
    item_id: int
    batch_code: str
    expiry_date: date | None
    quantity_on_hand: float
    cost_price: float
    created_at: datetime
    updated_at: datetime


class InventoryIssueCreate(BaseModel):
    batch_id: int
    quantity: float
    note: str = ""


class InventoryTxnOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    branch_id: int
    item_id: int
    batch_id: int | None
    txn_type: str
    quantity: float
    note: str
    user_id: int | None
    created_at: datetime
    updated_at: datetime


class EncounterCreate(BaseModel):
    branch_id: int
    pet_id: int
    doctor_id: int | None = None
    visit_type: str = "Khám bệnh"
    chief_complaint: str = ""
    subjective: str = ""
    objective: str = ""
    assessment: str = ""
    plan: str = ""


class EncounterUpdate(BaseModel):
    doctor_id: int | None = None
    visit_type: str = "Khám bệnh"
    status: str = "OPEN"
    chief_complaint: str = ""
    subjective: str = ""
    objective: str = ""
    assessment: str = ""
    plan: str = ""


class EncounterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    branch_id: int
    pet_id: int
    doctor_id: int | None
    visit_type: str
    status: str
    chief_complaint: str
    subjective: str
    objective: str
    assessment: str
    plan: str
    created_at: datetime
    updated_at: datetime


class GroomingServiceCreate(BaseModel):
    branch_id: int
    code: str
    name: str
    category: str = "GROOMING"
    duration_minutes: int = 30
    price: float = 0


class GroomingServiceUpdate(BaseModel):
    branch_id: int
    code: str
    name: str
    category: str = "GROOMING"
    duration_minutes: int = 30
    price: float = 0
    is_active: bool = True


class GroomingServiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    branch_id: int
    code: str
    name: str
    category: str
    duration_minutes: int
    price: float
    is_active: bool
    created_at: datetime
    updated_at: datetime


class GroomingOrderCreate(BaseModel):
    branch_id: int
    customer_id: int
    pet_id: int
    assigned_doctor_id: int | None = None
    scheduled_at: datetime | None = None
    note: str = ""


class GroomingOrderUpdateStatus(BaseModel):
    status: str


class GroomingOrderItemCreate(BaseModel):
    service_id: int
    quantity: float = 1
    unit_price: float = 0
    note: str = ""


class GroomingOrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    branch_id: int
    customer_id: int
    pet_id: int
    assigned_doctor_id: int | None
    status: str
    scheduled_at: datetime | None
    started_at: datetime | None
    completed_at: datetime | None
    note: str
    created_at: datetime
    updated_at: datetime


class InvoiceManualCreate(BaseModel):
    branch_id: int
    customer_id: int
    pet_id: int | None = None
    description: str
    quantity: float = 1
    unit_price: float
    discount_amount: float = 0
    note: str = ""


class InvoiceFromEncounterCreate(BaseModel):
    encounter_id: int
    discount_amount: float = 0
    note: str = ""


class InvoiceFromGroomingCreate(BaseModel):
    grooming_order_id: int
    discount_amount: float = 0
    note: str = ""


class InvoicePaymentCreate(BaseModel):
    amount: float
    note: str = ""


class InvoiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    branch_id: int
    customer_id: int
    pet_id: int | None
    encounter_id: int | None
    grooming_order_id: int | None
    status: str
    subtotal: float
    discount_amount: float
    total_amount: float
    paid_amount: float
    issued_at: datetime
    note: str
    cashier_id: int | None
    created_at: datetime
    updated_at: datetime


class PrescriptionItemCreate(BaseModel):
    inventory_item_id: int
    dosage: str = ""
    frequency: str = ""
    duration_days: int = 0
    quantity: float
    note: str = ""


class PrescriptionItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    branch_id: int
    prescription_id: int
    encounter_id: int
    inventory_item_id: int
    dosage: str
    frequency: str
    duration_days: int
    quantity: float
    note: str
    created_at: datetime
    updated_at: datetime


class InjectionPlanCreate(BaseModel):
    inventory_item_id: int
    scheduled_at: datetime | None = None
    note: str = ""


class InjectionPerformPayload(BaseModel):
    performed_quantity: float = 0
    note: str = ""


class InjectionCancelPayload(BaseModel):
    note: str = ""


class InjectionPlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    branch_id: int
    encounter_id: int
    inventory_item_id: int
    scheduled_at: datetime | None
    status: str
    note: str
    performed_by_id: int | None
    performed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class AttachmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    branch_id: int
    encounter_id: int
    file_name: str
    mime_type: str
    file_size: int
    storage_key: str
    note: str
    created_at: datetime
    updated_at: datetime
