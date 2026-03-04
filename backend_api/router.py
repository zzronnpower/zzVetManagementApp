from datetime import datetime
from math import ceil
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import false, func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import (
    Attachment,
    Branch,
    Customer,
    Encounter,
    GroomingOrder,
    GroomingOrderItem,
    GroomingService,
    InjectionPlan,
    Invoice,
    InvoiceItem,
    InvoicePayment,
    InventoryBatch,
    InventoryItem,
    InventoryTxn,
    Pet,
    Prescription,
    PrescriptionItem,
    User,
)
from app.security import verify_password

from .deps import CurrentUser, enforce_branch_scope, get_current_user, require_roles
from .schemas import (
    BranchCreate,
    BranchOut,
    BranchUpdate,
    CustomerCreate,
    CustomerOut,
    CustomerUpdate,
    EncounterCreate,
    EncounterOut,
    EncounterUpdate,
    AttachmentOut,
    GroomingOrderCreate,
    GroomingOrderItemCreate,
    GroomingOrderOut,
    GroomingOrderUpdateStatus,
    GroomingServiceCreate,
    GroomingServiceOut,
    GroomingServiceUpdate,
    InvoiceFromEncounterCreate,
    InvoiceFromGroomingCreate,
    InvoiceManualCreate,
    InvoiceOut,
    InvoicePaymentCreate,
    InjectionCancelPayload,
    InjectionPerformPayload,
    InjectionPlanCreate,
    InjectionPlanOut,
    InventoryItemCreate,
    InventoryBatchCreate,
    InventoryBatchOut,
    InventoryIssueCreate,
    InventoryItemOut,
    InventoryItemUpdate,
    InventoryTxnOut,
    LoginRequest,
    MeResponse,
    PetCreate,
    PetOut,
    PetUpdate,
    PrescriptionItemCreate,
    PrescriptionItemOut,
    TokenResponse,
)
from .security import create_access_token, create_refresh_token


router = APIRouter(prefix="/api/v1", tags=["api-v1"])
UPLOAD_ROOT = Path("/app/uploads")
UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)


def _page(total: int, page: int, page_size: int) -> dict:
    total_pages = max(1, ceil(total / page_size)) if page_size > 0 else 1
    return {
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": total_pages,
    }


def _allowed_scope(user: CurrentUser):
    if user.role == "ADMIN":
        return None
    if user.branch_id is None:
        return []
    return [int(user.branch_id)]


def _query_int(value: str) -> int | None:
    raw = (value or "").strip()
    if not raw or not raw.isdigit():
        return None
    return int(raw)


def _validate_doctor_for_branch(db: Session, doctor_id: int | None, branch_id: int) -> int | None:
    if doctor_id is None:
        return None
    doctor = db.get(User, int(doctor_id))
    if doctor is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy bác sĩ")
    if doctor.role not in {"DOCTOR", "ADMIN"}:
        raise HTTPException(status_code=400, detail="Người được chọn không thuộc vai trò bác sĩ")
    if doctor.branch_id is not None and int(doctor.branch_id) != int(branch_id):
        raise HTTPException(status_code=400, detail="Bác sĩ không thuộc chi nhánh đã chọn")
    return doctor.id


def _recalculate_invoice(invoice: Invoice) -> None:
    subtotal = sum(float(item.line_total) for item in invoice.items)
    discount_amount = max(0.0, float(invoice.discount_amount or 0))
    total_amount = max(0.0, subtotal - discount_amount)
    paid_amount = sum(float(p.amount) for p in invoice.payments)
    invoice.subtotal = subtotal
    invoice.total_amount = total_amount
    invoice.paid_amount = paid_amount
    if paid_amount <= 0:
        invoice.status = "OPEN"
    elif paid_amount < total_amount:
        invoice.status = "PARTIAL"
    else:
        invoice.status = "PAID"


@router.post("/auth/login", response_model=TokenResponse)
def api_login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == payload.username, User.is_active.is_(True)))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Đăng nhập thất bại")
    return TokenResponse(
        access_token=create_access_token(user.id, user.role, user.branch_id),
        refresh_token=create_refresh_token(user.id),
    )


@router.get("/auth/me", response_model=MeResponse)
def api_me(user: CurrentUser = Depends(get_current_user)):
    return MeResponse(id=user.id, role=user.role, branch_id=user.branch_id)


@router.get("/branches")
def api_list_branches(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q_name: str = Query(""),
    q_code: str = Query(""),
    q_phone: str = Query(""),
    q_address: str = Query(""),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    q = select(Branch)
    c = select(func.count(Branch.id))
    if q_name.strip():
        q = q.where(Branch.name.ilike(f"%{q_name.strip()}%"))
        c = c.where(Branch.name.ilike(f"%{q_name.strip()}%"))
    if q_code.strip():
        q = q.where(Branch.code.ilike(f"%{q_code.strip()}%"))
        c = c.where(Branch.code.ilike(f"%{q_code.strip()}%"))
    if q_phone.strip():
        q = q.where(Branch.phone.ilike(f"%{q_phone.strip()}%"))
        c = c.where(Branch.phone.ilike(f"%{q_phone.strip()}%"))
    if q_address.strip():
        q = q.where(Branch.address.ilike(f"%{q_address.strip()}%"))
        c = c.where(Branch.address.ilike(f"%{q_address.strip()}%"))

    total = int(db.scalar(c) or 0)
    meta = _page(total, page, page_size)
    items = db.scalars(q.order_by(Branch.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {**meta, "items": [BranchOut.model_validate(i) for i in items]}


@router.post("/branches", response_model=BranchOut)
def api_create_branch(
    payload: BranchCreate,
    db: Session = Depends(get_db),
    _user: CurrentUser = Depends(require_roles(["ADMIN"])),
):
    dup = db.scalar(select(Branch).where(Branch.code == payload.code))
    if dup:
        raise HTTPException(status_code=400, detail="Mã chi nhánh đã tồn tại")
    row = Branch(code=payload.code.strip(), name=payload.name.strip(), address=payload.address.strip(), phone=payload.phone.strip(), is_active=True)
    db.add(row)
    db.commit()
    db.refresh(row)
    return BranchOut.model_validate(row)


@router.put("/branches/{branch_id}", response_model=BranchOut)
def api_update_branch(
    branch_id: int,
    payload: BranchUpdate,
    db: Session = Depends(get_db),
    _user: CurrentUser = Depends(require_roles(["ADMIN"])),
):
    row = db.get(Branch, branch_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy chi nhánh")
    row.code = payload.code.strip()
    row.name = payload.name.strip()
    row.address = payload.address.strip()
    row.phone = payload.phone.strip()
    row.is_active = payload.is_active
    db.commit()
    db.refresh(row)
    return BranchOut.model_validate(row)


@router.delete("/branches/{branch_id}")
def api_delete_branch(
    branch_id: int,
    db: Session = Depends(get_db),
    _user: CurrentUser = Depends(require_roles(["ADMIN"])),
):
    row = db.get(Branch, branch_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy chi nhánh")
    db.delete(row)
    db.commit()
    return {"ok": True}


@router.get("/customers")
def api_list_customers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q_name: str = Query(""),
    q_phone: str = Query(""),
    q_email: str = Query(""),
    q_address: str = Query(""),
    q_branch_id: str = Query(""),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    q = select(Customer)
    c = select(func.count(Customer.id))
    allowed = _allowed_scope(user)
    if allowed is not None:
        if not allowed:
            q = q.where(false())
            c = c.where(false())
        else:
            q = q.where(Customer.branch_id.in_(allowed))
            c = c.where(Customer.branch_id.in_(allowed))
    branch_filter_id = _query_int(q_branch_id)
    if branch_filter_id is not None:
        q = q.where(Customer.branch_id == branch_filter_id)
        c = c.where(Customer.branch_id == branch_filter_id)
    if q_name.strip():
        q = q.where(Customer.full_name.ilike(f"%{q_name.strip()}%"))
        c = c.where(Customer.full_name.ilike(f"%{q_name.strip()}%"))
    if q_phone.strip():
        q = q.where(Customer.phone.ilike(f"%{q_phone.strip()}%"))
        c = c.where(Customer.phone.ilike(f"%{q_phone.strip()}%"))
    if q_email.strip():
        q = q.where(Customer.email.ilike(f"%{q_email.strip()}%"))
        c = c.where(Customer.email.ilike(f"%{q_email.strip()}%"))
    if q_address.strip():
        q = q.where(Customer.address.ilike(f"%{q_address.strip()}%"))
        c = c.where(Customer.address.ilike(f"%{q_address.strip()}%"))

    total = int(db.scalar(c) or 0)
    meta = _page(total, page, page_size)
    items = db.scalars(q.order_by(Customer.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {**meta, "items": [CustomerOut.model_validate(i) for i in items]}


@router.post("/customers", response_model=CustomerOut)
def api_create_customer(
    payload: CustomerCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    enforce_branch_scope(user, payload.branch_id)
    row = Customer(
        branch_id=payload.branch_id,
        full_name=payload.full_name.strip(),
        phone=payload.phone.strip(),
        email=payload.email.strip(),
        address=payload.address.strip(),
        notes=payload.notes,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return CustomerOut.model_validate(row)


@router.put("/customers/{customer_id}", response_model=CustomerOut)
def api_update_customer(
    customer_id: int,
    payload: CustomerUpdate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    row = db.get(Customer, customer_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy khách hàng")
    enforce_branch_scope(user, row.branch_id)
    enforce_branch_scope(user, payload.branch_id)
    row.branch_id = payload.branch_id
    row.full_name = payload.full_name.strip()
    row.phone = payload.phone.strip()
    row.email = payload.email.strip()
    row.address = payload.address.strip()
    row.notes = payload.notes
    db.commit()
    db.refresh(row)
    return CustomerOut.model_validate(row)


@router.delete("/customers/{customer_id}")
def api_delete_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    row = db.get(Customer, customer_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy khách hàng")
    enforce_branch_scope(user, row.branch_id)
    db.delete(row)
    db.commit()
    return {"ok": True}


@router.get("/pets")
def api_list_pets(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q_name: str = Query(""),
    q_species: str = Query(""),
    q_breed: str = Query(""),
    q_owner_name: str = Query(""),
    q_owner_phone: str = Query(""),
    q_branch_id: str = Query(""),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    q = select(Pet).join(Customer, Customer.id == Pet.customer_id)
    c = select(func.count(Pet.id)).join(Customer, Customer.id == Pet.customer_id)
    allowed = _allowed_scope(user)
    if allowed is not None:
        if not allowed:
            q = q.where(false())
            c = c.where(false())
        else:
            q = q.where(Pet.branch_id.in_(allowed))
            c = c.where(Pet.branch_id.in_(allowed))
    branch_filter_id = _query_int(q_branch_id)
    if branch_filter_id is not None:
        q = q.where(Pet.branch_id == branch_filter_id)
        c = c.where(Pet.branch_id == branch_filter_id)
    if q_name.strip():
        q = q.where(Pet.name.ilike(f"%{q_name.strip()}%"))
        c = c.where(Pet.name.ilike(f"%{q_name.strip()}%"))
    if q_species.strip() in {"cho", "meo"}:
        q = q.where(Pet.species == q_species.strip())
        c = c.where(Pet.species == q_species.strip())
    if q_breed.strip():
        q = q.where(Pet.breed.ilike(f"%{q_breed.strip()}%"))
        c = c.where(Pet.breed.ilike(f"%{q_breed.strip()}%"))
    if q_owner_name.strip():
        q = q.where(Customer.full_name.ilike(f"%{q_owner_name.strip()}%"))
        c = c.where(Customer.full_name.ilike(f"%{q_owner_name.strip()}%"))
    if q_owner_phone.strip():
        q = q.where(Customer.phone.ilike(f"%{q_owner_phone.strip()}%"))
        c = c.where(Customer.phone.ilike(f"%{q_owner_phone.strip()}%"))

    total = int(db.scalar(c) or 0)
    meta = _page(total, page, page_size)
    items = db.scalars(q.order_by(Pet.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {**meta, "items": [PetOut.model_validate(i) for i in items]}


@router.post("/pets", response_model=PetOut)
def api_create_pet(
    payload: PetCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    if payload.species not in {"cho", "meo"}:
        raise HTTPException(status_code=400, detail="Loài chỉ hỗ trợ chó hoặc mèo")
    enforce_branch_scope(user, payload.branch_id)
    customer = db.get(Customer, payload.customer_id)
    if customer is None or int(customer.branch_id) != int(payload.branch_id):
        raise HTTPException(status_code=400, detail="Khách hàng không thuộc chi nhánh đã chọn")
    row = Pet(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return PetOut.model_validate(row)


@router.put("/pets/{pet_id}", response_model=PetOut)
def api_update_pet(
    pet_id: int,
    payload: PetUpdate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    row = db.get(Pet, pet_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy thú cưng")
    enforce_branch_scope(user, row.branch_id)
    enforce_branch_scope(user, payload.branch_id)
    customer = db.get(Customer, payload.customer_id)
    if customer is None or int(customer.branch_id) != int(payload.branch_id):
        raise HTTPException(status_code=400, detail="Khách hàng không thuộc chi nhánh đã chọn")
    for k, v in payload.model_dump().items():
        setattr(row, k, v)
    db.commit()
    db.refresh(row)
    return PetOut.model_validate(row)


@router.delete("/pets/{pet_id}")
def api_delete_pet(
    pet_id: int,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    row = db.get(Pet, pet_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy thú cưng")
    enforce_branch_scope(user, row.branch_id)
    db.delete(row)
    db.commit()
    return {"ok": True}


@router.get("/encounters")
def api_list_encounters(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q_id: str = Query(""),
    q_pet_name: str = Query(""),
    q_owner_name: str = Query(""),
    q_owner_phone: str = Query(""),
    q_doctor_name: str = Query(""),
    q_status: str = Query(""),
    q_visit_type: str = Query(""),
    q_branch_id: str = Query(""),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    q = (
        select(Encounter)
        .join(Pet, Pet.id == Encounter.pet_id)
        .join(Customer, Customer.id == Pet.customer_id)
        .join(User, User.id == Encounter.doctor_id, isouter=True)
    )
    c = (
        select(func.count(Encounter.id))
        .join(Pet, Pet.id == Encounter.pet_id)
        .join(Customer, Customer.id == Pet.customer_id)
        .join(User, User.id == Encounter.doctor_id, isouter=True)
    )

    allowed = _allowed_scope(user)
    if allowed is not None:
        if not allowed:
            q = q.where(false())
            c = c.where(false())
        else:
            q = q.where(Encounter.branch_id.in_(allowed))
            c = c.where(Encounter.branch_id.in_(allowed))

    if q_id.strip().isdigit():
        target_id = int(q_id.strip())
        q = q.where(Encounter.id == target_id)
        c = c.where(Encounter.id == target_id)
    if q_pet_name.strip():
        q = q.where(Pet.name.ilike(f"%{q_pet_name.strip()}%"))
        c = c.where(Pet.name.ilike(f"%{q_pet_name.strip()}%"))
    if q_owner_name.strip():
        q = q.where(Customer.full_name.ilike(f"%{q_owner_name.strip()}%"))
        c = c.where(Customer.full_name.ilike(f"%{q_owner_name.strip()}%"))
    if q_owner_phone.strip():
        q = q.where(Customer.phone.ilike(f"%{q_owner_phone.strip()}%"))
        c = c.where(Customer.phone.ilike(f"%{q_owner_phone.strip()}%"))
    if q_doctor_name.strip():
        q = q.where(User.full_name.ilike(f"%{q_doctor_name.strip()}%"))
        c = c.where(User.full_name.ilike(f"%{q_doctor_name.strip()}%"))
    if q_status.strip() in {"OPEN", "CLOSED"}:
        q = q.where(Encounter.status == q_status.strip())
        c = c.where(Encounter.status == q_status.strip())
    if q_visit_type.strip():
        q = q.where(Encounter.visit_type.ilike(f"%{q_visit_type.strip()}%"))
        c = c.where(Encounter.visit_type.ilike(f"%{q_visit_type.strip()}%"))
    branch_filter_id = _query_int(q_branch_id)
    if branch_filter_id is not None:
        q = q.where(Encounter.branch_id == branch_filter_id)
        c = c.where(Encounter.branch_id == branch_filter_id)

    total = int(db.scalar(c) or 0)
    meta = _page(total, page, page_size)
    items = db.scalars(q.order_by(Encounter.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {**meta, "items": [EncounterOut.model_validate(i) for i in items]}


@router.post("/encounters", response_model=EncounterOut)
def api_create_encounter(
    payload: EncounterCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["DOCTOR", "ADMIN"])),
):
    enforce_branch_scope(user, payload.branch_id)
    pet = db.get(Pet, payload.pet_id)
    if pet is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy thú cưng")
    if int(pet.branch_id) != int(payload.branch_id):
        raise HTTPException(status_code=400, detail="Thú cưng không thuộc chi nhánh đã chọn")
    doctor_id = _validate_doctor_for_branch(db, payload.doctor_id, payload.branch_id)

    row = Encounter(
        branch_id=payload.branch_id,
        pet_id=payload.pet_id,
        doctor_id=doctor_id,
        visit_type=payload.visit_type.strip(),
        chief_complaint=payload.chief_complaint,
        subjective=payload.subjective,
        objective=payload.objective,
        assessment=payload.assessment,
        plan=payload.plan,
        status="OPEN",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return EncounterOut.model_validate(row)


@router.put("/encounters/{encounter_id}", response_model=EncounterOut)
def api_update_encounter(
    encounter_id: int,
    payload: EncounterUpdate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["DOCTOR", "ADMIN"])),
):
    row = db.get(Encounter, encounter_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ khám")
    enforce_branch_scope(user, row.branch_id)
    if payload.status not in {"OPEN", "CLOSED"}:
        raise HTTPException(status_code=400, detail="Trạng thái hồ sơ không hợp lệ")
    row.doctor_id = _validate_doctor_for_branch(db, payload.doctor_id, row.branch_id)
    row.visit_type = payload.visit_type.strip()
    row.status = payload.status
    row.chief_complaint = payload.chief_complaint
    row.subjective = payload.subjective
    row.objective = payload.objective
    row.assessment = payload.assessment
    row.plan = payload.plan
    db.commit()
    db.refresh(row)
    return EncounterOut.model_validate(row)


@router.delete("/encounters/{encounter_id}")
def api_delete_encounter(
    encounter_id: int,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["DOCTOR", "ADMIN"])),
):
    row = db.get(Encounter, encounter_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ khám")
    enforce_branch_scope(user, row.branch_id)
    db.delete(row)
    db.commit()
    return {"ok": True}


@router.get("/encounters/{encounter_id}/prescriptions/items")
def api_list_prescription_items(
    encounter_id: int,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    encounter = db.get(Encounter, encounter_id)
    if encounter is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ khám")
    enforce_branch_scope(user, encounter.branch_id)
    items = db.scalars(select(PrescriptionItem).where(PrescriptionItem.encounter_id == encounter.id).order_by(PrescriptionItem.id.desc())).all()
    return {"items": [PrescriptionItemOut.model_validate(i) for i in items]}


@router.post("/encounters/{encounter_id}/prescriptions/items", response_model=PrescriptionItemOut)
def api_add_prescription_item(
    encounter_id: int,
    payload: PrescriptionItemCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["DOCTOR", "ADMIN"])),
):
    encounter = db.get(Encounter, encounter_id)
    if encounter is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ khám")
    enforce_branch_scope(user, encounter.branch_id)
    item = db.get(InventoryItem, payload.inventory_item_id)
    if item is None or int(item.branch_id) != int(encounter.branch_id):
        raise HTTPException(status_code=400, detail="Thuốc/vật tư không hợp lệ cho chi nhánh")
    if float(payload.quantity) <= 0:
        raise HTTPException(status_code=400, detail="Số lượng phải lớn hơn 0")

    prescription = db.scalar(
        select(Prescription)
        .where(Prescription.encounter_id == encounter.id, Prescription.status == "OPEN")
        .order_by(Prescription.id.desc())
    )
    if prescription is None:
        prescription = Prescription(
            branch_id=encounter.branch_id,
            encounter_id=encounter.id,
            doctor_id=encounter.doctor_id,
            status="OPEN",
            note="",
        )
        db.add(prescription)
        db.flush()

    row = PrescriptionItem(
        branch_id=encounter.branch_id,
        prescription_id=prescription.id,
        encounter_id=encounter.id,
        inventory_item_id=item.id,
        dosage=payload.dosage,
        frequency=payload.frequency,
        duration_days=int(payload.duration_days or 0),
        quantity=float(payload.quantity),
        note=payload.note,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return PrescriptionItemOut.model_validate(row)


@router.post("/prescriptions/{prescription_id}/close")
def api_close_prescription(
    prescription_id: int,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["DOCTOR", "ADMIN"])),
):
    row = db.get(Prescription, prescription_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn thuốc")
    enforce_branch_scope(user, row.branch_id)
    row.status = "CLOSED"
    db.commit()
    return {"ok": True}


@router.post("/prescriptions/{prescription_id}/reopen")
def api_reopen_prescription(
    prescription_id: int,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["DOCTOR", "ADMIN"])),
):
    row = db.get(Prescription, prescription_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn thuốc")
    enforce_branch_scope(user, row.branch_id)
    row.status = "OPEN"
    db.commit()
    return {"ok": True}


@router.get("/encounters/{encounter_id}/injections")
def api_list_injections(
    encounter_id: int,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    encounter = db.get(Encounter, encounter_id)
    if encounter is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ khám")
    enforce_branch_scope(user, encounter.branch_id)
    items = db.scalars(select(InjectionPlan).where(InjectionPlan.encounter_id == encounter.id).order_by(InjectionPlan.id.desc())).all()
    return {"items": [InjectionPlanOut.model_validate(i) for i in items]}


@router.post("/encounters/{encounter_id}/injections", response_model=InjectionPlanOut)
def api_add_injection(
    encounter_id: int,
    payload: InjectionPlanCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["DOCTOR", "ADMIN"])),
):
    encounter = db.get(Encounter, encounter_id)
    if encounter is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ khám")
    enforce_branch_scope(user, encounter.branch_id)
    item = db.get(InventoryItem, payload.inventory_item_id)
    if item is None or int(item.branch_id) != int(encounter.branch_id):
        raise HTTPException(status_code=400, detail="Thuốc chích không hợp lệ")
    row = InjectionPlan(
        branch_id=encounter.branch_id,
        encounter_id=encounter.id,
        inventory_item_id=item.id,
        scheduled_at=payload.scheduled_at,
        status="PLANNED",
        note=payload.note,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return InjectionPlanOut.model_validate(row)


@router.post("/injections/{injection_id}/perform", response_model=InjectionPlanOut)
def api_perform_injection(
    injection_id: int,
    payload: InjectionPerformPayload,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["DOCTOR", "ADMIN"])),
):
    row = db.get(InjectionPlan, injection_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy y lệnh chích")
    enforce_branch_scope(user, row.branch_id)
    if row.status == "DONE":
        raise HTTPException(status_code=400, detail="Y lệnh đã được thực hiện")
    if row.status == "CANCELLED":
        raise HTTPException(status_code=400, detail="Y lệnh đã bị hủy")
    row.status = "DONE"
    row.performed_at = datetime.utcnow()
    row.performed_by_id = user.id
    if payload.note:
        row.note = f"{row.note}\n{payload.note}".strip()
    db.commit()
    db.refresh(row)
    return InjectionPlanOut.model_validate(row)


@router.post("/injections/{injection_id}/cancel", response_model=InjectionPlanOut)
def api_cancel_injection(
    injection_id: int,
    payload: InjectionCancelPayload,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["DOCTOR", "ADMIN"])),
):
    row = db.get(InjectionPlan, injection_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy y lệnh chích")
    enforce_branch_scope(user, row.branch_id)
    if row.status == "DONE":
        raise HTTPException(status_code=400, detail="Không thể hủy y lệnh đã thực hiện")
    row.status = "CANCELLED"
    if payload.note:
        row.note = f"{row.note}\n{payload.note}".strip()
    db.commit()
    db.refresh(row)
    return InjectionPlanOut.model_validate(row)


@router.get("/encounters/{encounter_id}/attachments")
def api_list_attachments(
    encounter_id: int,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    encounter = db.get(Encounter, encounter_id)
    if encounter is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ khám")
    enforce_branch_scope(user, encounter.branch_id)
    items = db.scalars(select(Attachment).where(Attachment.encounter_id == encounter.id).order_by(Attachment.id.desc())).all()
    return {
        "items": [
            {**AttachmentOut.model_validate(i).model_dump(), "file_url": f"/uploads/{i.storage_key}"}
            for i in items
        ]
    }


@router.post("/encounters/{encounter_id}/attachments")
async def api_upload_attachment(
    encounter_id: int,
    note: str = Form(""),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["DOCTOR", "ADMIN"])),
):
    encounter = db.get(Encounter, encounter_id)
    if encounter is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ khám")
    enforce_branch_scope(user, encounter.branch_id)

    content = await file.read()
    max_size_bytes = settings.max_upload_mb * 1024 * 1024
    if len(content) > max_size_bytes:
        raise HTTPException(status_code=400, detail=f"Tệp quá lớn. Tối đa {settings.max_upload_mb}MB")

    safe_name = (file.filename or "upload.bin").replace("/", "_").replace("..", "_")
    storage_key = f"encounter_{encounter_id}_{int(datetime.utcnow().timestamp() * 1000)}_{safe_name}"
    dest = UPLOAD_ROOT / storage_key
    dest.write_bytes(content)
    row = Attachment(
        branch_id=encounter.branch_id,
        encounter_id=encounter.id,
        file_name=safe_name,
        mime_type=file.content_type or "application/octet-stream",
        file_size=len(content),
        storage_key=storage_key,
        note=note,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {**AttachmentOut.model_validate(row).model_dump(), "file_url": f"/uploads/{row.storage_key}"}


@router.delete("/attachments/{attachment_id}")
def api_delete_attachment(
    attachment_id: int,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["DOCTOR", "ADMIN"])),
):
    row = db.get(Attachment, attachment_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy tệp đính kèm")
    enforce_branch_scope(user, row.branch_id)
    file_path = UPLOAD_ROOT / row.storage_key
    if file_path.exists():
        file_path.unlink()
    db.delete(row)
    db.commit()
    return {"ok": True}


@router.get("/inventory/items")
def api_list_inventory_items(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q_name: str = Query(""),
    q_sku: str = Query(""),
    q_branch_id: str = Query(""),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    q = select(InventoryItem)
    c = select(func.count(InventoryItem.id))
    allowed = _allowed_scope(user)
    if allowed is not None:
        if not allowed:
            q = q.where(false())
            c = c.where(false())
        else:
            q = q.where(InventoryItem.branch_id.in_(allowed))
            c = c.where(InventoryItem.branch_id.in_(allowed))
    branch_filter_id = _query_int(q_branch_id)
    if branch_filter_id is not None:
        q = q.where(InventoryItem.branch_id == branch_filter_id)
        c = c.where(InventoryItem.branch_id == branch_filter_id)
    if q_name.strip():
        q = q.where(InventoryItem.name.ilike(f"%{q_name.strip()}%"))
        c = c.where(InventoryItem.name.ilike(f"%{q_name.strip()}%"))
    if q_sku.strip():
        q = q.where(InventoryItem.sku.ilike(f"%{q_sku.strip()}%"))
        c = c.where(InventoryItem.sku.ilike(f"%{q_sku.strip()}%"))

    total = int(db.scalar(c) or 0)
    meta = _page(total, page, page_size)
    items = db.scalars(q.order_by(InventoryItem.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {**meta, "items": [InventoryItemOut.model_validate(i) for i in items]}


@router.post("/inventory/items", response_model=InventoryItemOut)
def api_create_inventory_item(
    payload: InventoryItemCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["ADMIN", "INVENTORY_MANAGER"])),
):
    enforce_branch_scope(user, payload.branch_id)
    row = InventoryItem(**payload.model_dump(), is_active=True)
    db.add(row)
    db.commit()
    db.refresh(row)
    return InventoryItemOut.model_validate(row)


@router.put("/inventory/items/{item_id}", response_model=InventoryItemOut)
def api_update_inventory_item(
    item_id: int,
    payload: InventoryItemUpdate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["ADMIN", "INVENTORY_MANAGER"])),
):
    row = db.get(InventoryItem, item_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy mặt hàng")
    enforce_branch_scope(user, row.branch_id)
    enforce_branch_scope(user, payload.branch_id)
    for k, v in payload.model_dump().items():
        setattr(row, k, v)
    db.commit()
    db.refresh(row)
    return InventoryItemOut.model_validate(row)


@router.delete("/inventory/items/{item_id}")
def api_delete_inventory_item(
    item_id: int,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["ADMIN", "INVENTORY_MANAGER"])),
):
    row = db.get(InventoryItem, item_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy mặt hàng")
    enforce_branch_scope(user, row.branch_id)
    db.delete(row)
    db.commit()
    return {"ok": True}


@router.get("/inventory/batches")
def api_list_inventory_batches(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q_item_name: str = Query(""),
    q_batch_code: str = Query(""),
    q_branch_id: str = Query(""),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    q = select(InventoryBatch).join(InventoryItem, InventoryItem.id == InventoryBatch.item_id)
    c = select(func.count(InventoryBatch.id)).join(InventoryItem, InventoryItem.id == InventoryBatch.item_id)
    allowed = _allowed_scope(user)
    if allowed is not None:
        if not allowed:
            q = q.where(false())
            c = c.where(false())
        else:
            q = q.where(InventoryBatch.branch_id.in_(allowed))
            c = c.where(InventoryBatch.branch_id.in_(allowed))
    branch_filter_id = _query_int(q_branch_id)
    if branch_filter_id is not None:
        q = q.where(InventoryBatch.branch_id == branch_filter_id)
        c = c.where(InventoryBatch.branch_id == branch_filter_id)
    if q_item_name.strip():
        q = q.where(InventoryItem.name.ilike(f"%{q_item_name.strip()}%"))
        c = c.where(InventoryItem.name.ilike(f"%{q_item_name.strip()}%"))
    if q_batch_code.strip():
        q = q.where(InventoryBatch.batch_code.ilike(f"%{q_batch_code.strip()}%"))
        c = c.where(InventoryBatch.batch_code.ilike(f"%{q_batch_code.strip()}%"))
    total = int(db.scalar(c) or 0)
    meta = _page(total, page, page_size)
    items = db.scalars(q.order_by(InventoryBatch.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {**meta, "items": [InventoryBatchOut.model_validate(i) for i in items]}


@router.post("/inventory/batches", response_model=InventoryBatchOut)
def api_receive_inventory_batch(
    payload: InventoryBatchCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["ADMIN", "INVENTORY_MANAGER"])),
):
    item = db.get(InventoryItem, payload.item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy mặt hàng")
    enforce_branch_scope(user, item.branch_id)
    if float(payload.quantity_on_hand) <= 0:
        raise HTTPException(status_code=400, detail="Số lượng nhập phải lớn hơn 0")

    row = InventoryBatch(
        branch_id=item.branch_id,
        item_id=item.id,
        batch_code=payload.batch_code.strip(),
        expiry_date=payload.expiry_date,
        quantity_on_hand=float(payload.quantity_on_hand),
        cost_price=max(0.0, float(payload.cost_price or 0)),
    )
    db.add(row)
    db.flush()
    db.add(
        InventoryTxn(
            branch_id=item.branch_id,
            item_id=item.id,
            batch_id=row.id,
            txn_type="IN",
            quantity=float(payload.quantity_on_hand),
            note=payload.note,
            user_id=user.id,
        )
    )
    db.commit()
    db.refresh(row)
    return InventoryBatchOut.model_validate(row)


@router.get("/inventory/txns")
def api_list_inventory_txns(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q_item_name: str = Query(""),
    q_txn_type: str = Query(""),
    q_note: str = Query(""),
    q_branch_id: str = Query(""),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    q = select(InventoryTxn).join(InventoryItem, InventoryItem.id == InventoryTxn.item_id)
    c = select(func.count(InventoryTxn.id)).join(InventoryItem, InventoryItem.id == InventoryTxn.item_id)
    allowed = _allowed_scope(user)
    if allowed is not None:
        if not allowed:
            q = q.where(false())
            c = c.where(false())
        else:
            q = q.where(InventoryTxn.branch_id.in_(allowed))
            c = c.where(InventoryTxn.branch_id.in_(allowed))
    branch_filter_id = _query_int(q_branch_id)
    if branch_filter_id is not None:
        q = q.where(InventoryTxn.branch_id == branch_filter_id)
        c = c.where(InventoryTxn.branch_id == branch_filter_id)
    if q_item_name.strip():
        q = q.where(InventoryItem.name.ilike(f"%{q_item_name.strip()}%"))
        c = c.where(InventoryItem.name.ilike(f"%{q_item_name.strip()}%"))
    if q_txn_type.strip():
        q = q.where(InventoryTxn.txn_type.ilike(f"%{q_txn_type.strip()}%"))
        c = c.where(InventoryTxn.txn_type.ilike(f"%{q_txn_type.strip()}%"))
    if q_note.strip():
        q = q.where(InventoryTxn.note.ilike(f"%{q_note.strip()}%"))
        c = c.where(InventoryTxn.note.ilike(f"%{q_note.strip()}%"))
    total = int(db.scalar(c) or 0)
    meta = _page(total, page, page_size)
    items = db.scalars(q.order_by(InventoryTxn.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {**meta, "items": [InventoryTxnOut.model_validate(i) for i in items]}


@router.post("/inventory/txns/issue")
def api_issue_inventory(
    payload: InventoryIssueCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["ADMIN", "INVENTORY_MANAGER"])),
):
    batch = db.get(InventoryBatch, payload.batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy lô hàng")
    enforce_branch_scope(user, batch.branch_id)
    qty = float(payload.quantity or 0)
    if qty <= 0:
        raise HTTPException(status_code=400, detail="Số lượng xuất phải lớn hơn 0")
    if float(batch.quantity_on_hand) < qty:
        raise HTTPException(status_code=400, detail="Tồn kho không đủ")

    batch.quantity_on_hand = float(batch.quantity_on_hand) - qty
    db.add(
        InventoryTxn(
            branch_id=batch.branch_id,
            item_id=batch.item_id,
            batch_id=batch.id,
            txn_type="OUT",
            quantity=qty,
            note=payload.note,
            user_id=user.id,
        )
    )
    db.commit()
    db.refresh(batch)
    return {"ok": True, "batch_id": batch.id, "quantity_on_hand": float(batch.quantity_on_hand)}


@router.get("/grooming/services")
def api_list_grooming_services(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q_name: str = Query(""),
    q_code: str = Query(""),
    q_branch_id: str = Query(""),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    q = select(GroomingService)
    c = select(func.count(GroomingService.id))
    allowed = _allowed_scope(user)
    if allowed is not None:
        if not allowed:
            q = q.where(false())
            c = c.where(false())
        else:
            q = q.where(GroomingService.branch_id.in_(allowed))
            c = c.where(GroomingService.branch_id.in_(allowed))
    branch_filter_id = _query_int(q_branch_id)
    if branch_filter_id is not None:
        q = q.where(GroomingService.branch_id == branch_filter_id)
        c = c.where(GroomingService.branch_id == branch_filter_id)
    if q_name.strip():
        q = q.where(GroomingService.name.ilike(f"%{q_name.strip()}%"))
        c = c.where(GroomingService.name.ilike(f"%{q_name.strip()}%"))
    if q_code.strip():
        q = q.where(GroomingService.code.ilike(f"%{q_code.strip()}%"))
        c = c.where(GroomingService.code.ilike(f"%{q_code.strip()}%"))

    total = int(db.scalar(c) or 0)
    meta = _page(total, page, page_size)
    items = db.scalars(q.order_by(GroomingService.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {**meta, "items": [GroomingServiceOut.model_validate(i) for i in items]}


@router.post("/grooming/services", response_model=GroomingServiceOut)
def api_create_grooming_service(
    payload: GroomingServiceCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["ADMIN", "INVENTORY_MANAGER"])),
):
    enforce_branch_scope(user, payload.branch_id)
    row = GroomingService(
        branch_id=payload.branch_id,
        code=payload.code.strip(),
        name=payload.name.strip(),
        category=payload.category.strip() or "GROOMING",
        duration_minutes=max(5, int(payload.duration_minutes or 30)),
        price=max(0.0, float(payload.price or 0)),
        is_active=True,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return GroomingServiceOut.model_validate(row)


@router.put("/grooming/services/{service_id}", response_model=GroomingServiceOut)
def api_update_grooming_service(
    service_id: int,
    payload: GroomingServiceUpdate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["ADMIN", "INVENTORY_MANAGER"])),
):
    row = db.get(GroomingService, service_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy dịch vụ")
    enforce_branch_scope(user, row.branch_id)
    enforce_branch_scope(user, payload.branch_id)
    row.branch_id = payload.branch_id
    row.code = payload.code.strip()
    row.name = payload.name.strip()
    row.category = payload.category.strip() or "GROOMING"
    row.duration_minutes = max(5, int(payload.duration_minutes or 30))
    row.price = max(0.0, float(payload.price or 0))
    row.is_active = payload.is_active
    db.commit()
    db.refresh(row)
    return GroomingServiceOut.model_validate(row)


@router.delete("/grooming/services/{service_id}")
def api_delete_grooming_service(
    service_id: int,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["ADMIN", "INVENTORY_MANAGER"])),
):
    row = db.get(GroomingService, service_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy dịch vụ")
    enforce_branch_scope(user, row.branch_id)
    in_use = (db.scalar(select(func.count(GroomingOrderItem.id)).where(GroomingOrderItem.service_id == row.id)) or 0) > 0
    if in_use:
        row.is_active = False
    else:
        db.delete(row)
    db.commit()
    return {"ok": True}


@router.get("/grooming/orders")
def api_list_grooming_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q_status: str = Query(""),
    q_pet_name: str = Query(""),
    q_customer_name: str = Query(""),
    q_branch_id: str = Query(""),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    q = select(GroomingOrder).join(Pet, Pet.id == GroomingOrder.pet_id).join(Customer, Customer.id == GroomingOrder.customer_id)
    c = select(func.count(GroomingOrder.id)).join(Pet, Pet.id == GroomingOrder.pet_id).join(Customer, Customer.id == GroomingOrder.customer_id)
    allowed = _allowed_scope(user)
    if allowed is not None:
        if not allowed:
            q = q.where(false())
            c = c.where(false())
        else:
            q = q.where(GroomingOrder.branch_id.in_(allowed))
            c = c.where(GroomingOrder.branch_id.in_(allowed))
    branch_filter_id = _query_int(q_branch_id)
    if branch_filter_id is not None:
        q = q.where(GroomingOrder.branch_id == branch_filter_id)
        c = c.where(GroomingOrder.branch_id == branch_filter_id)
    if q_status.strip() in {"NEW", "IN_PROGRESS", "DONE", "CANCELLED"}:
        q = q.where(GroomingOrder.status == q_status.strip())
        c = c.where(GroomingOrder.status == q_status.strip())
    if q_pet_name.strip():
        q = q.where(Pet.name.ilike(f"%{q_pet_name.strip()}%"))
        c = c.where(Pet.name.ilike(f"%{q_pet_name.strip()}%"))
    if q_customer_name.strip():
        q = q.where(Customer.full_name.ilike(f"%{q_customer_name.strip()}%"))
        c = c.where(Customer.full_name.ilike(f"%{q_customer_name.strip()}%"))
    total = int(db.scalar(c) or 0)
    meta = _page(total, page, page_size)
    items = db.scalars(q.order_by(GroomingOrder.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {**meta, "items": [GroomingOrderOut.model_validate(i) for i in items]}


@router.post("/grooming/orders", response_model=GroomingOrderOut)
def api_create_grooming_order(
    payload: GroomingOrderCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["DOCTOR", "ADMIN"])),
):
    enforce_branch_scope(user, payload.branch_id)
    customer = db.get(Customer, payload.customer_id)
    pet = db.get(Pet, payload.pet_id)
    if customer is None or pet is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy khách hàng hoặc thú cưng")
    if int(customer.branch_id) != int(payload.branch_id) or int(pet.branch_id) != int(payload.branch_id):
        raise HTTPException(status_code=400, detail="Dữ liệu không thuộc chi nhánh đã chọn")
    doctor_id = _validate_doctor_for_branch(db, payload.assigned_doctor_id, payload.branch_id)
    row = GroomingOrder(
        branch_id=payload.branch_id,
        customer_id=payload.customer_id,
        pet_id=payload.pet_id,
        assigned_doctor_id=doctor_id,
        status="NEW",
        scheduled_at=payload.scheduled_at,
        note=payload.note,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return GroomingOrderOut.model_validate(row)


@router.post("/grooming/orders/{order_id}/items")
def api_add_grooming_order_item(
    order_id: int,
    payload: GroomingOrderItemCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["DOCTOR", "ADMIN"])),
):
    order = db.get(GroomingOrder, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu grooming")
    enforce_branch_scope(user, order.branch_id)
    if order.status in {"DONE", "CANCELLED"}:
        raise HTTPException(status_code=400, detail="Phiếu đã kết thúc, không thể thêm dịch vụ")
    service = db.get(GroomingService, payload.service_id)
    if service is None or int(service.branch_id) != int(order.branch_id):
        raise HTTPException(status_code=400, detail="Dịch vụ không hợp lệ")
    qty = max(0.1, float(payload.quantity or 1))
    price = float(payload.unit_price) if float(payload.unit_price or 0) > 0 else float(service.price)
    row = GroomingOrderItem(
        branch_id=order.branch_id,
        order_id=order.id,
        service_id=service.id,
        quantity=qty,
        unit_price=price,
        line_total=qty * price,
        note=payload.note,
    )
    db.add(row)
    db.commit()
    return {"ok": True, "order_id": order.id}


@router.put("/grooming/orders/{order_id}/status", response_model=GroomingOrderOut)
def api_update_grooming_order_status(
    order_id: int,
    payload: GroomingOrderUpdateStatus,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["DOCTOR", "ADMIN"])),
):
    row = db.get(GroomingOrder, order_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu grooming")
    enforce_branch_scope(user, row.branch_id)
    if payload.status not in {"NEW", "IN_PROGRESS", "DONE", "CANCELLED"}:
        raise HTTPException(status_code=400, detail="Trạng thái grooming không hợp lệ")
    row.status = payload.status
    now = datetime.utcnow()
    if payload.status == "IN_PROGRESS" and row.started_at is None:
        row.started_at = now
    if payload.status == "DONE":
        row.completed_at = now
    db.commit()
    db.refresh(row)
    return GroomingOrderOut.model_validate(row)


@router.get("/billing/invoices")
def api_list_invoices(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q_invoice_id: str = Query(""),
    q_customer_name: str = Query(""),
    q_pet_name: str = Query(""),
    q_status: str = Query(""),
    q_branch_id: str = Query(""),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["ADMIN", "INVENTORY_MANAGER", "DOCTOR"])),
):
    q = select(Invoice).join(Customer, Customer.id == Invoice.customer_id).join(Pet, Pet.id == Invoice.pet_id, isouter=True)
    c = select(func.count(Invoice.id)).join(Customer, Customer.id == Invoice.customer_id).join(Pet, Pet.id == Invoice.pet_id, isouter=True)
    allowed = _allowed_scope(user)
    if allowed is not None:
        if not allowed:
            q = q.where(false())
            c = c.where(false())
        else:
            q = q.where(Invoice.branch_id.in_(allowed))
            c = c.where(Invoice.branch_id.in_(allowed))
    branch_filter_id = _query_int(q_branch_id)
    if branch_filter_id is not None:
        q = q.where(Invoice.branch_id == branch_filter_id)
        c = c.where(Invoice.branch_id == branch_filter_id)
    if q_invoice_id.strip().isdigit():
        target_id = int(q_invoice_id.strip())
        q = q.where(Invoice.id == target_id)
        c = c.where(Invoice.id == target_id)
    if q_customer_name.strip():
        q = q.where(Customer.full_name.ilike(f"%{q_customer_name.strip()}%"))
        c = c.where(Customer.full_name.ilike(f"%{q_customer_name.strip()}%"))
    if q_pet_name.strip():
        q = q.where(Pet.name.ilike(f"%{q_pet_name.strip()}%"))
        c = c.where(Pet.name.ilike(f"%{q_pet_name.strip()}%"))
    if q_status.strip() in {"OPEN", "PARTIAL", "PAID", "CANCELLED"}:
        q = q.where(Invoice.status == q_status.strip())
        c = c.where(Invoice.status == q_status.strip())
    total = int(db.scalar(c) or 0)
    meta = _page(total, page, page_size)
    items = db.scalars(q.order_by(Invoice.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {**meta, "items": [InvoiceOut.model_validate(i) for i in items]}


@router.post("/billing/invoices/manual", response_model=InvoiceOut)
def api_create_manual_invoice(
    payload: InvoiceManualCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["ADMIN", "INVENTORY_MANAGER"])),
):
    enforce_branch_scope(user, payload.branch_id)
    customer = db.get(Customer, payload.customer_id)
    if customer is None or int(customer.branch_id) != int(payload.branch_id):
        raise HTTPException(status_code=400, detail="Khách hàng không thuộc chi nhánh đã chọn")
    if payload.pet_id is not None:
        pet = db.get(Pet, payload.pet_id)
        if pet is None or int(pet.branch_id) != int(payload.branch_id):
            raise HTTPException(status_code=400, detail="Thú cưng không thuộc chi nhánh đã chọn")
    qty = max(0.1, float(payload.quantity or 1))
    price = max(0.0, float(payload.unit_price or 0))
    row = Invoice(
        branch_id=payload.branch_id,
        customer_id=payload.customer_id,
        pet_id=payload.pet_id,
        status="OPEN",
        discount_amount=max(0.0, float(payload.discount_amount or 0)),
        note=payload.note,
        cashier_id=user.id,
    )
    db.add(row)
    db.flush()
    db.add(
        InvoiceItem(
            branch_id=payload.branch_id,
            invoice_id=row.id,
            source_type="MANUAL",
            source_id=None,
            description=payload.description,
            quantity=qty,
            unit_price=price,
            line_total=qty * price,
        )
    )
    db.flush()
    db.refresh(row)
    _recalculate_invoice(row)
    db.commit()
    db.refresh(row)
    return InvoiceOut.model_validate(row)


@router.post("/billing/invoices/from-encounter", response_model=InvoiceOut)
def api_create_invoice_from_encounter(
    payload: InvoiceFromEncounterCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["ADMIN", "INVENTORY_MANAGER", "DOCTOR"])),
):
    encounter = db.get(Encounter, payload.encounter_id)
    if encounter is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ khám")
    enforce_branch_scope(user, encounter.branch_id)
    pet = encounter.pet
    if pet is None:
        raise HTTPException(status_code=400, detail="Hồ sơ khám chưa gắn thú cưng")
    customer = pet.customer
    if customer is None:
        raise HTTPException(status_code=400, detail="Thú cưng chưa có chủ nuôi")
    existing = db.scalar(select(Invoice).where(Invoice.encounter_id == encounter.id, Invoice.status != "CANCELLED"))
    if existing is not None:
        raise HTTPException(status_code=400, detail="Hồ sơ khám đã có hóa đơn")

    row = Invoice(
        branch_id=encounter.branch_id,
        customer_id=customer.id,
        pet_id=pet.id,
        encounter_id=encounter.id,
        status="OPEN",
        discount_amount=max(0.0, float(payload.discount_amount or 0)),
        note=payload.note,
        cashier_id=user.id,
    )
    db.add(row)
    db.flush()

    prescriptions = db.scalars(select(Prescription).where(Prescription.encounter_id == encounter.id)).all()
    for prescription in prescriptions:
        for item in prescription.items:
            qty = float(item.quantity)
            if qty <= 0:
                continue
            unit_price = 10000.0
            db.add(
                InvoiceItem(
                    branch_id=encounter.branch_id,
                    invoice_id=row.id,
                    source_type="PRESCRIPTION",
                    source_id=item.id,
                    description=f"Thuốc: {item.inventory_item.name if item.inventory_item else 'N/A'}",
                    quantity=qty,
                    unit_price=unit_price,
                    line_total=qty * unit_price,
                )
            )
    consultation_fee = 120000.0
    db.add(
        InvoiceItem(
            branch_id=encounter.branch_id,
            invoice_id=row.id,
            source_type="ENCOUNTER",
            source_id=encounter.id,
            description=f"Phí khám: {encounter.visit_type}",
            quantity=1,
            unit_price=consultation_fee,
            line_total=consultation_fee,
        )
    )
    db.flush()
    db.refresh(row)
    _recalculate_invoice(row)
    db.commit()
    db.refresh(row)
    return InvoiceOut.model_validate(row)


@router.post("/billing/invoices/from-grooming", response_model=InvoiceOut)
def api_create_invoice_from_grooming(
    payload: InvoiceFromGroomingCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["ADMIN", "INVENTORY_MANAGER", "DOCTOR"])),
):
    order = db.get(GroomingOrder, payload.grooming_order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu grooming")
    enforce_branch_scope(user, order.branch_id)
    if order.status != "DONE":
        raise HTTPException(status_code=400, detail="Chỉ lập hóa đơn cho phiếu grooming đã hoàn tất")
    existing = db.scalar(select(Invoice).where(Invoice.grooming_order_id == order.id, Invoice.status != "CANCELLED"))
    if existing is not None:
        raise HTTPException(status_code=400, detail="Phiếu grooming đã có hóa đơn")

    row = Invoice(
        branch_id=order.branch_id,
        customer_id=order.customer_id,
        pet_id=order.pet_id,
        grooming_order_id=order.id,
        status="OPEN",
        discount_amount=max(0.0, float(payload.discount_amount or 0)),
        note=payload.note,
        cashier_id=user.id,
    )
    db.add(row)
    db.flush()
    for item in order.items:
        qty = float(item.quantity)
        unit_price = float(item.unit_price)
        db.add(
            InvoiceItem(
                branch_id=order.branch_id,
                invoice_id=row.id,
                source_type="GROOMING",
                source_id=item.id,
                description=f"Grooming: {item.service.name if item.service else 'Dịch vụ'}",
                quantity=qty,
                unit_price=unit_price,
                line_total=qty * unit_price,
            )
        )
    db.flush()
    db.refresh(row)
    _recalculate_invoice(row)
    db.commit()
    db.refresh(row)
    return InvoiceOut.model_validate(row)


@router.post("/billing/invoices/{invoice_id}/payments", response_model=InvoiceOut)
def api_add_invoice_payment(
    invoice_id: int,
    payload: InvoicePaymentCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["ADMIN", "INVENTORY_MANAGER"])),
):
    row = db.get(Invoice, invoice_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hóa đơn")
    enforce_branch_scope(user, row.branch_id)
    if row.status == "CANCELLED":
        raise HTTPException(status_code=400, detail="Hóa đơn đã hủy")
    pay_amount = float(payload.amount or 0)
    if pay_amount <= 0:
        raise HTTPException(status_code=400, detail="Số tiền thu phải lớn hơn 0")
    remaining = max(0.0, float(row.total_amount) - float(row.paid_amount))
    if pay_amount > remaining:
        raise HTTPException(status_code=400, detail="Số tiền thu vượt quá số tiền còn lại")

    db.add(
        InvoicePayment(
            branch_id=row.branch_id,
            invoice_id=row.id,
            payment_method="CASH",
            amount=pay_amount,
            note=payload.note,
            cashier_id=user.id,
        )
    )
    db.flush()
    db.refresh(row)
    _recalculate_invoice(row)
    db.commit()
    db.refresh(row)
    return InvoiceOut.model_validate(row)


@router.post("/billing/invoices/{invoice_id}/cancel", response_model=InvoiceOut)
def api_cancel_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(["ADMIN", "INVENTORY_MANAGER"])),
):
    row = db.get(Invoice, invoice_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hóa đơn")
    enforce_branch_scope(user, row.branch_id)
    if float(row.paid_amount) > 0:
        raise HTTPException(status_code=400, detail="Không thể hủy hóa đơn đã thu tiền")
    row.status = "CANCELLED"
    db.commit()
    db.refresh(row)
    return InvoiceOut.model_validate(row)
