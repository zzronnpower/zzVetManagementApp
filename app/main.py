import time
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import false, func, select
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from .config import settings
from .database import Base, SessionLocal, engine, get_db
from .models import (
    Attachment,
    Branch,
    Customer,
    Encounter,
    InjectionPlan,
    Invoice,
    InvoiceItem,
    InvoicePayment,
    InventoryBatch,
    InventoryItem,
    InventoryTxn,
    GroomingOrder,
    GroomingOrderItem,
    GroomingService,
    Pet,
    Prescription,
    PrescriptionItem,
    User,
)
from .seed import seed_initial_data
from .security import verify_password
from backend_api.router import router as api_v1_router


UPLOAD_ROOT = Path("/app/uploads")
UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CHATLOG_FULL_PATH = PROJECT_ROOT / "CHATLOG_FULL.md"
REPORT_FULL_PATH = PROJECT_ROOT / "REPORT_FULL.md"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(SessionMiddleware, secret_key=settings.secret_key, same_site="lax")
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_ROOT)), name="uploads")
templates = Jinja2Templates(directory="app/templates")
app.include_router(api_v1_router)

ROLE_LABELS = {
    "ADMIN": "Admin",
    "DOCTOR": "Bác sĩ",
    "INVENTORY_MANAGER": "Quản lý kho",
}

SPECIES_LABELS = {
    "cho": "Chó",
    "meo": "Mèo",
}

ENCOUNTER_STATUS_LABELS = {
    "OPEN": "Đang mở",
    "CLOSED": "Đã đóng",
}

INJECTION_STATUS_LABELS = {
    "PLANNED": "Đã lên lịch",
    "DONE": "Đã thực hiện",
    "CANCELLED": "Đã hủy",
}

GROOMING_STATUS_LABELS = {
    "NEW": "Mới tạo",
    "IN_PROGRESS": "Đang thực hiện",
    "DONE": "Hoàn tất",
    "CANCELLED": "Đã hủy",
}

INVOICE_STATUS_LABELS = {
    "OPEN": "Chưa thanh toán",
    "PARTIAL": "Thanh toán một phần",
    "PAID": "Đã thanh toán",
    "CANCELLED": "Đã hủy",
}


def _current_user(request: Request, db: Session) -> Optional[User]:
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    return db.get(User, int(user_id))


def _require_user(request: Request, db: Session) -> User:
    user = _current_user(request, db)
    if user is None:
        raise HTTPException(status_code=401, detail="Bạn chưa đăng nhập")
    return user


def _require_roles(user: User, allowed: list[str]) -> None:
    if user.role not in allowed:
        raise HTTPException(status_code=403, detail="Bạn không có quyền truy cập")


def _scope_branch_ids(user: User) -> Optional[list[int]]:
    if user.role == "ADMIN":
        return None
    if user.branch_id is None:
        return []
    return [int(user.branch_id)]


def _is_branch_allowed(user: User, branch_id: int) -> bool:
    allowed = _scope_branch_ids(user)
    if allowed is None:
        return True
    return int(branch_id) in allowed


def _branches_for_user(user: User, db: Session) -> list[Branch]:
    allowed = _scope_branch_ids(user)
    q = select(Branch).where(Branch.is_active.is_(True))
    if allowed is not None:
        if not allowed:
            return []
        q = q.where(Branch.id.in_(allowed))
    return list(db.scalars(q.order_by(Branch.name.asc())).all())


def _available_batches_fefo(db: Session, branch_id: int, item_id: int) -> list[InventoryBatch]:
    q = (
        select(InventoryBatch)
        .where(
            InventoryBatch.branch_id == branch_id,
            InventoryBatch.item_id == item_id,
            InventoryBatch.quantity_on_hand > 0,
        )
        .order_by(
            InventoryBatch.expiry_date.is_(None),
            InventoryBatch.expiry_date.asc(),
            InventoryBatch.id.asc(),
        )
    )
    return list(db.scalars(q).all())


def _issue_inventory_fefo(
    db: Session,
    branch_id: int,
    item_id: int,
    quantity: float,
    user_id: int | None,
    note: str,
) -> None:
    needed = float(quantity)
    if needed <= 0:
        raise HTTPException(status_code=400, detail="Số lượng phải lớn hơn 0")

    batches = _available_batches_fefo(db, branch_id, item_id)
    total_available = sum(float(b.quantity_on_hand) for b in batches)
    if total_available < needed:
        raise HTTPException(status_code=400, detail="Tồn kho không đủ theo nguyên tắc FEFO")

    for batch in batches:
        if needed <= 0:
            break
        current = float(batch.quantity_on_hand)
        take = min(current, needed)
        if take <= 0:
            continue
        batch.quantity_on_hand = current - take
        db.add(
            InventoryTxn(
                branch_id=branch_id,
                item_id=item_id,
                batch_id=batch.id,
                txn_type="OUT_RX",
                quantity=take,
                note=note,
                user_id=user_id,
            )
        )
        needed -= take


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


def _total_pages(total: int, per_page: int) -> int:
    if total <= 0:
        return 1
    return (total + per_page - 1) // per_page


def _parse_optional_int(value: str) -> int | None:
    raw = (value or "").strip()
    if not raw:
        return None
    if not raw.isdigit():
        return None
    return int(raw)


def _render(request: Request, template_name: str, **ctx: Any) -> HTMLResponse:
    base = {
        "request": request,
        "app_name": settings.app_name,
        "tz": settings.tz,
        "role_labels": ROLE_LABELS,
        "species_labels": SPECIES_LABELS,
        "encounter_status_labels": ENCOUNTER_STATUS_LABELS,
        "injection_status_labels": INJECTION_STATUS_LABELS,
        "grooming_status_labels": GROOMING_STATUS_LABELS,
        "invoice_status_labels": INVOICE_STATUS_LABELS,
        "v2_preferred_nav": settings.v2_preferred_nav,
    }
    base.update(ctx)
    return templates.TemplateResponse(template_name, base)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/chatlog-full", response_class=HTMLResponse)
def chatlog_full_page(request: Request, db: Session = Depends(get_db)):
    user = _require_user(request, db)
    _require_roles(user, ["ADMIN"])
    content = CHATLOG_FULL_PATH.read_text(encoding="utf-8") if CHATLOG_FULL_PATH.exists() else "Chưa có dữ liệu chatlog đầy đủ."
    return _render(request, "chatlog_full.html", user=user, content=content)


@app.get("/report", response_class=HTMLResponse)
def report_page(request: Request, db: Session = Depends(get_db)):
    user = _require_user(request, db)
    _require_roles(user, ["ADMIN"])
    content = REPORT_FULL_PATH.read_text(encoding="utf-8") if REPORT_FULL_PATH.exists() else "Chưa có báo cáo đầy đủ."
    return _render(request, "report.html", user=user, content=content)


@app.get("/v2", response_class=HTMLResponse)
def v2_page(request: Request, db: Session = Depends(get_db)):
    user = _require_user(request, db)
    return _render(request, "v2.html", user=user)


@app.get("/", response_class=HTMLResponse)
def home(request: Request, db: Session = Depends(get_db)):
    user = _current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    return RedirectResponse(url="/dashboard", status_code=302)


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return _render(request, "login.html", error=None)


@app.post("/login", response_class=HTMLResponse)
def login_submit(request: Request, username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == username, User.is_active.is_(True)))
    if user is None or not verify_password(password, user.password_hash):
        return _render(request, "login.html", error="Đăng nhập thất bại")
    request.session["user_id"] = user.id
    return RedirectResponse(url="/dashboard", status_code=302)


@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login", status_code=302)


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    user = _require_user(request, db)
    allowed = _scope_branch_ids(user)

    branch_q = select(func.count(Branch.id))
    customer_q = select(func.count(Customer.id))
    pet_q = select(func.count(Pet.id))
    encounter_q = select(func.count(Encounter.id)).where(Encounter.status == "OPEN")
    grooming_q = select(func.count(GroomingOrder.id)).where(GroomingOrder.status.in_(["NEW", "IN_PROGRESS"]))
    invoice_q = select(func.count(Invoice.id)).where(Invoice.status.in_(["OPEN", "PARTIAL"]))
    if allowed is not None:
        if not allowed:
            branch_q = branch_q.where(false())
            customer_q = customer_q.where(false())
            pet_q = pet_q.where(false())
            encounter_q = encounter_q.where(false())
            grooming_q = grooming_q.where(false())
            invoice_q = invoice_q.where(false())
        else:
            branch_q = branch_q.where(Branch.id.in_(allowed))
            customer_q = customer_q.where(Customer.branch_id.in_(allowed))
            pet_q = pet_q.where(Pet.branch_id.in_(allowed))
            encounter_q = encounter_q.where(Encounter.branch_id.in_(allowed))
            grooming_q = grooming_q.where(GroomingOrder.branch_id.in_(allowed))
            invoice_q = invoice_q.where(Invoice.branch_id.in_(allowed))
    branch_count = db.scalar(branch_q) or 0
    customer_count = db.scalar(customer_q) or 0
    pet_count = db.scalar(pet_q) or 0
    encounter_open_count = db.scalar(encounter_q) or 0
    grooming_open_count = db.scalar(grooming_q) or 0
    invoice_open_count = db.scalar(invoice_q) or 0

    low_stock_q = (
        select(func.count(InventoryBatch.id))
        .join(InventoryItem, InventoryItem.id == InventoryBatch.item_id)
        .where(InventoryBatch.quantity_on_hand <= InventoryItem.reorder_level)
    )
    expiring_q = select(func.count(InventoryBatch.id)).where(
        InventoryBatch.expiry_date.is_not(None),
        InventoryBatch.expiry_date <= (date.today() + timedelta(days=30)),
    )
    if allowed is not None:
        if not allowed:
            low_stock_q = low_stock_q.where(false())
            expiring_q = expiring_q.where(false())
        else:
            low_stock_q = low_stock_q.where(InventoryBatch.branch_id.in_(allowed))
            expiring_q = expiring_q.where(InventoryBatch.branch_id.in_(allowed))

    low_stock_count = db.scalar(low_stock_q) or 0
    expiring_count = db.scalar(expiring_q) or 0

    branch_list_q = select(Branch)
    if allowed is not None:
        if not allowed:
            branch_list_q = branch_list_q.where(false())
        else:
            branch_list_q = branch_list_q.where(Branch.id.in_(allowed))
    branches = db.scalars(branch_list_q.order_by(Branch.id.asc())).all()
    return _render(
        request,
        "dashboard.html",
        user=user,
        metrics={
            "branches": branch_count,
            "customers": customer_count,
            "pets": pet_count,
            "encounters_open": encounter_open_count,
            "grooming_open": grooming_open_count,
            "invoices_open": invoice_open_count,
            "low_stock": low_stock_count,
            "expiring_batches": expiring_count,
        },
        branches=branches,
    )


@app.get("/branches", response_class=HTMLResponse)
def branches_page(
    request: Request,
    page: int = Query(1, ge=1),
    q_name: str = Query(""),
    q_code: str = Query(""),
    q_phone: str = Query(""),
    q_address: str = Query(""),
    edit_id: int | None = Query(None),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["ADMIN"])
    per_page = 20

    branch_q = select(Branch)
    count_q = select(func.count(Branch.id))
    if q_name.strip():
        branch_q = branch_q.where(Branch.name.ilike(f"%{q_name.strip()}%"))
        count_q = count_q.where(Branch.name.ilike(f"%{q_name.strip()}%"))
    if q_code.strip():
        branch_q = branch_q.where(Branch.code.ilike(f"%{q_code.strip()}%"))
        count_q = count_q.where(Branch.code.ilike(f"%{q_code.strip()}%"))
    if q_phone.strip():
        branch_q = branch_q.where(Branch.phone.ilike(f"%{q_phone.strip()}%"))
        count_q = count_q.where(Branch.phone.ilike(f"%{q_phone.strip()}%"))
    if q_address.strip():
        branch_q = branch_q.where(Branch.address.ilike(f"%{q_address.strip()}%"))
        count_q = count_q.where(Branch.address.ilike(f"%{q_address.strip()}%"))

    total = int(db.scalar(count_q) or 0)
    total_pages = _total_pages(total, per_page)
    if page > total_pages:
        page = total_pages
    offset = (page - 1) * per_page
    branches = db.scalars(branch_q.order_by(Branch.id.desc()).offset(offset).limit(per_page)).all()
    edit_branch = db.get(Branch, int(edit_id)) if edit_id else None
    return _render(
        request,
        "branches.html",
        user=user,
        branches=branches,
        edit_branch=edit_branch,
        filters={"q_name": q_name, "q_code": q_code, "q_phone": q_phone, "q_address": q_address},
        pagination={"page": page, "total_pages": total_pages, "total": total, "per_page": per_page},
    )


@app.post("/branches")
def branches_create(
    request: Request,
    name: str = Form(...),
    code: str = Form(...),
    address: str = Form(""),
    phone: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["ADMIN"])
    exists = db.scalar(select(Branch).where(Branch.name == name))
    if exists:
        raise HTTPException(status_code=400, detail="Chi nhánh đã tồn tại")
    db.add(Branch(name=name, code=code, address=address, phone=phone, is_active=True))
    db.commit()
    return RedirectResponse(url="/branches", status_code=302)


@app.post("/branches/{branch_id}/update")
def branches_update(
    branch_id: int,
    request: Request,
    name: str = Form(...),
    code: str = Form(...),
    address: str = Form(""),
    phone: str = Form(""),
    is_active: str = Form("1"),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["ADMIN"])
    branch = db.get(Branch, branch_id)
    if branch is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy chi nhánh")
    duplicate = db.scalar(select(Branch).where(Branch.id != branch_id, Branch.code == code))
    if duplicate is not None:
        raise HTTPException(status_code=400, detail="Mã chi nhánh đã tồn tại")
    branch.name = name.strip()
    branch.code = code.strip()
    branch.address = address.strip()
    branch.phone = phone.strip()
    branch.is_active = is_active == "1"
    db.commit()
    return RedirectResponse(url="/branches", status_code=302)


@app.post("/branches/{branch_id}/delete")
def branches_delete(branch_id: int, request: Request, db: Session = Depends(get_db)):
    user = _require_user(request, db)
    _require_roles(user, ["ADMIN"])
    branch = db.get(Branch, branch_id)
    if branch is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy chi nhánh")
    has_data = (
        (db.scalar(select(func.count(Customer.id)).where(Customer.branch_id == branch_id)) or 0) > 0
        or (db.scalar(select(func.count(Pet.id)).where(Pet.branch_id == branch_id)) or 0) > 0
        or (db.scalar(select(func.count(Encounter.id)).where(Encounter.branch_id == branch_id)) or 0) > 0
    )
    if has_data:
        branch.is_active = False
    else:
        db.delete(branch)
    db.commit()
    return RedirectResponse(url="/branches", status_code=302)


@app.get("/customers", response_class=HTMLResponse)
def customers_page(
    request: Request,
    page: int = Query(1, ge=1),
    q_name: str = Query(""),
    q_phone: str = Query(""),
    q_email: str = Query(""),
    q_address: str = Query(""),
    q_branch_id: str = Query(""),
    edit_id: int | None = Query(None),
    db: Session = Depends(get_db),
): 
    user = _require_user(request, db)
    allowed = _scope_branch_ids(user)
    branch_filter_id = _parse_optional_int(q_branch_id)
    per_page = 20
    customer_q = select(Customer)
    count_q = select(func.count(Customer.id))
    if allowed is not None:
        if not allowed:
            customer_q = customer_q.where(false())
            count_q = count_q.where(false())
        else:
            customer_q = customer_q.where(Customer.branch_id.in_(allowed))
            count_q = count_q.where(Customer.branch_id.in_(allowed))
    if q_name.strip():
        customer_q = customer_q.where(Customer.full_name.ilike(f"%{q_name.strip()}%"))
        count_q = count_q.where(Customer.full_name.ilike(f"%{q_name.strip()}%"))
    if q_phone.strip():
        customer_q = customer_q.where(Customer.phone.ilike(f"%{q_phone.strip()}%"))
        count_q = count_q.where(Customer.phone.ilike(f"%{q_phone.strip()}%"))
    if q_email.strip():
        customer_q = customer_q.where(Customer.email.ilike(f"%{q_email.strip()}%"))
        count_q = count_q.where(Customer.email.ilike(f"%{q_email.strip()}%"))
    if q_address.strip():
        customer_q = customer_q.where(Customer.address.ilike(f"%{q_address.strip()}%"))
        count_q = count_q.where(Customer.address.ilike(f"%{q_address.strip()}%"))
    if branch_filter_id is not None:
        customer_q = customer_q.where(Customer.branch_id == branch_filter_id)
        count_q = count_q.where(Customer.branch_id == branch_filter_id)

    total = int(db.scalar(count_q) or 0)
    total_pages = _total_pages(total, per_page)
    if page > total_pages:
        page = total_pages
    offset = (page - 1) * per_page
    customers = db.scalars(customer_q.order_by(Customer.id.desc()).offset(offset).limit(per_page)).all()
    branches = _branches_for_user(user, db)
    edit_customer = db.get(Customer, int(edit_id)) if edit_id else None
    if edit_customer is not None and not _is_branch_allowed(user, int(edit_customer.branch_id)):
        edit_customer = None
    return _render(
        request,
        "customers.html",
        user=user,
        customers=customers,
        branches=branches,
        edit_customer=edit_customer,
        filters={
            "q_name": q_name,
            "q_phone": q_phone,
            "q_email": q_email,
            "q_address": q_address,
            "q_branch_id": branch_filter_id,
        },
        pagination={"page": page, "total_pages": total_pages, "total": total, "per_page": per_page},
    )


@app.post("/customers")
def customers_create(
    request: Request,
    branch_id: int = Form(...),
    full_name: str = Form(...),
    phone: str = Form(...),
    email: str = Form(""),
    address: str = Form(""),
    notes: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    if not _is_branch_allowed(user, branch_id):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    db.add(Customer(branch_id=branch_id, full_name=full_name, phone=phone, email=email, address=address, notes=notes))
    db.commit()
    return RedirectResponse(url="/customers", status_code=302)


@app.post("/customers/{customer_id}/update")
def customers_update(
    customer_id: int,
    request: Request,
    branch_id: int = Form(...),
    full_name: str = Form(...),
    phone: str = Form(...),
    email: str = Form(""),
    address: str = Form(""),
    notes: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    if not _is_branch_allowed(user, branch_id):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy khách hàng")
    if not _is_branch_allowed(user, int(customer.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    customer.branch_id = branch_id
    customer.full_name = full_name.strip()
    customer.phone = phone.strip()
    customer.email = email.strip()
    customer.address = address.strip()
    customer.notes = notes
    db.commit()
    return RedirectResponse(url="/customers", status_code=302)


@app.post("/customers/{customer_id}/delete")
def customers_delete(customer_id: int, request: Request, db: Session = Depends(get_db)):
    user = _require_user(request, db)
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy khách hàng")
    if not _is_branch_allowed(user, int(customer.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    db.delete(customer)
    db.commit()
    return RedirectResponse(url="/customers", status_code=302)


@app.get("/pets", response_class=HTMLResponse)
def pets_page(
    request: Request,
    page: int = Query(1, ge=1),
    q_name: str = Query(""),
    q_species: str = Query(""),
    q_breed: str = Query(""),
    q_owner_name: str = Query(""),
    q_owner_phone: str = Query(""),
    q_branch_id: str = Query(""),
    edit_id: int | None = Query(None),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    allowed = _scope_branch_ids(user)
    branch_filter_id = _parse_optional_int(q_branch_id)
    per_page = 20
    pet_q = select(Pet).join(Customer, Customer.id == Pet.customer_id)
    count_q = select(func.count(Pet.id)).join(Customer, Customer.id == Pet.customer_id)
    customer_q = select(Customer)
    if allowed is not None:
        if not allowed:
            pet_q = pet_q.where(false())
            count_q = count_q.where(false())
            customer_q = customer_q.where(false())
        else:
            pet_q = pet_q.where(Pet.branch_id.in_(allowed))
            count_q = count_q.where(Pet.branch_id.in_(allowed))
            customer_q = customer_q.where(Customer.branch_id.in_(allowed))
    if q_name.strip():
        pet_q = pet_q.where(Pet.name.ilike(f"%{q_name.strip()}%"))
        count_q = count_q.where(Pet.name.ilike(f"%{q_name.strip()}%"))
    if q_species.strip() in {"cho", "meo"}:
        pet_q = pet_q.where(Pet.species == q_species.strip())
        count_q = count_q.where(Pet.species == q_species.strip())
    if q_breed.strip():
        pet_q = pet_q.where(Pet.breed.ilike(f"%{q_breed.strip()}%"))
        count_q = count_q.where(Pet.breed.ilike(f"%{q_breed.strip()}%"))
    if q_owner_name.strip():
        pet_q = pet_q.where(Customer.full_name.ilike(f"%{q_owner_name.strip()}%"))
        count_q = count_q.where(Customer.full_name.ilike(f"%{q_owner_name.strip()}%"))
    if q_owner_phone.strip():
        pet_q = pet_q.where(Customer.phone.ilike(f"%{q_owner_phone.strip()}%"))
        count_q = count_q.where(Customer.phone.ilike(f"%{q_owner_phone.strip()}%"))
    if branch_filter_id is not None:
        pet_q = pet_q.where(Pet.branch_id == branch_filter_id)
        count_q = count_q.where(Pet.branch_id == branch_filter_id)

    total = int(db.scalar(count_q) or 0)
    total_pages = _total_pages(total, per_page)
    if page > total_pages:
        page = total_pages
    offset = (page - 1) * per_page
    pets = db.scalars(pet_q.order_by(Pet.id.desc()).offset(offset).limit(per_page)).all()
    customers = db.scalars(customer_q.order_by(Customer.full_name.asc()).limit(500)).all()
    branches = _branches_for_user(user, db)
    edit_pet = db.get(Pet, int(edit_id)) if edit_id else None
    if edit_pet is not None and not _is_branch_allowed(user, int(edit_pet.branch_id)):
        edit_pet = None
    return _render(
        request,
        "pets.html",
        user=user,
        pets=pets,
        customers=customers,
        branches=branches,
        edit_pet=edit_pet,
        filters={
            "q_name": q_name,
            "q_species": q_species,
            "q_breed": q_breed,
            "q_owner_name": q_owner_name,
            "q_owner_phone": q_owner_phone,
            "q_branch_id": branch_filter_id,
        },
        pagination={"page": page, "total_pages": total_pages, "total": total, "per_page": per_page},
    )


@app.post("/pets")
def pets_create(
    request: Request,
    branch_id: int = Form(...),
    customer_id: int = Form(...),
    name: str = Form(...),
    species: str = Form(...),
    breed: str = Form(""),
    sex: str = Form(""),
    age_months: int = Form(0),
    weight_kg: float = Form(0),
    color: str = Form(""),
    medical_alerts: str = Form(""),
    db: Session = Depends(get_db),
): 
    user = _require_user(request, db)
    if species not in {"cho", "meo"}:
        raise HTTPException(status_code=400, detail="Loài chỉ hỗ trợ chó hoặc mèo")
    if not _is_branch_allowed(user, branch_id):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")

    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy khách hàng")
    if int(customer.branch_id) != int(branch_id):
        raise HTTPException(status_code=400, detail="Khách hàng không thuộc chi nhánh đã chọn")
    db.add(
        Pet(
            branch_id=branch_id,
            customer_id=customer_id,
            name=name,
            species=species,
            breed=breed,
            sex=sex,
            age_months=age_months,
            weight_kg=weight_kg,
            color=color,
            medical_alerts=medical_alerts,
        )
    )
    db.commit()
    return RedirectResponse(url="/pets", status_code=302)


@app.post("/pets/{pet_id}/update")
def pets_update(
    pet_id: int,
    request: Request,
    branch_id: int = Form(...),
    customer_id: int = Form(...),
    name: str = Form(...),
    species: str = Form(...),
    breed: str = Form(""),
    sex: str = Form(""),
    age_months: int = Form(0),
    weight_kg: float = Form(0),
    color: str = Form(""),
    medical_alerts: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    if species not in {"cho", "meo"}:
        raise HTTPException(status_code=400, detail="Loài chỉ hỗ trợ chó hoặc mèo")
    pet = db.get(Pet, pet_id)
    if pet is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy thú cưng")
    if not _is_branch_allowed(user, int(pet.branch_id)) or not _is_branch_allowed(user, branch_id):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    customer = db.get(Customer, customer_id)
    if customer is None or int(customer.branch_id) != int(branch_id):
        raise HTTPException(status_code=400, detail="Khách hàng không thuộc chi nhánh đã chọn")
    pet.branch_id = branch_id
    pet.customer_id = customer_id
    pet.name = name.strip()
    pet.species = species
    pet.breed = breed.strip()
    pet.sex = sex.strip()
    pet.age_months = age_months
    pet.weight_kg = weight_kg
    pet.color = color.strip()
    pet.medical_alerts = medical_alerts
    db.commit()
    return RedirectResponse(url="/pets", status_code=302)


@app.post("/pets/{pet_id}/delete")
def pets_delete(pet_id: int, request: Request, db: Session = Depends(get_db)):
    user = _require_user(request, db)
    pet = db.get(Pet, pet_id)
    if pet is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy thú cưng")
    if not _is_branch_allowed(user, int(pet.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    db.delete(pet)
    db.commit()
    return RedirectResponse(url="/pets", status_code=302)


@app.get("/encounters", response_class=HTMLResponse)
def encounters_page(
    request: Request,
    page: int = Query(1, ge=1),
    q_id: str = Query(""),
    q_pet_name: str = Query(""),
    q_owner_name: str = Query(""),
    q_owner_phone: str = Query(""),
    q_doctor_name: str = Query(""),
    q_status: str = Query(""),
    q_visit_type: str = Query(""),
    q_branch_id: str = Query(""),
    edit_id: int | None = Query(None),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    allowed = _scope_branch_ids(user)
    branch_filter_id = _parse_optional_int(q_branch_id)
    per_page = 20
    encounter_q = (
        select(Encounter)
        .join(Pet, Pet.id == Encounter.pet_id)
        .join(Customer, Customer.id == Pet.customer_id)
        .join(User, User.id == Encounter.doctor_id, isouter=True)
    )
    count_q = (
        select(func.count(Encounter.id))
        .join(Pet, Pet.id == Encounter.pet_id)
        .join(Customer, Customer.id == Pet.customer_id)
        .join(User, User.id == Encounter.doctor_id, isouter=True)
    )
    pet_q = select(Pet)
    doctor_q = select(User).where(User.role.in_(["DOCTOR", "ADMIN"]), User.is_active.is_(True))
    inventory_item_q = select(InventoryItem)
    batch_q = select(InventoryBatch)
    if allowed is not None:
        if not allowed:
            encounter_q = encounter_q.where(false())
            count_q = count_q.where(false())
            pet_q = pet_q.where(false())
            doctor_q = doctor_q.where(false())
            inventory_item_q = inventory_item_q.where(false())
            batch_q = batch_q.where(false())
        else:
            encounter_q = encounter_q.where(Encounter.branch_id.in_(allowed))
            count_q = count_q.where(Encounter.branch_id.in_(allowed))
            pet_q = pet_q.where(Pet.branch_id.in_(allowed))
            doctor_q = doctor_q.where(User.branch_id.in_(allowed))
            inventory_item_q = inventory_item_q.where(InventoryItem.branch_id.in_(allowed))
            batch_q = batch_q.where(InventoryBatch.branch_id.in_(allowed))

    if q_id.strip().isdigit():
        encounter_q = encounter_q.where(Encounter.id == int(q_id.strip()))
        count_q = count_q.where(Encounter.id == int(q_id.strip()))
    if q_pet_name.strip():
        encounter_q = encounter_q.where(Pet.name.ilike(f"%{q_pet_name.strip()}%"))
        count_q = count_q.where(Pet.name.ilike(f"%{q_pet_name.strip()}%"))
    if q_owner_name.strip():
        encounter_q = encounter_q.where(Customer.full_name.ilike(f"%{q_owner_name.strip()}%"))
        count_q = count_q.where(Customer.full_name.ilike(f"%{q_owner_name.strip()}%"))
    if q_owner_phone.strip():
        encounter_q = encounter_q.where(Customer.phone.ilike(f"%{q_owner_phone.strip()}%"))
        count_q = count_q.where(Customer.phone.ilike(f"%{q_owner_phone.strip()}%"))
    if q_doctor_name.strip():
        encounter_q = encounter_q.where(User.full_name.ilike(f"%{q_doctor_name.strip()}%"))
        count_q = count_q.where(User.full_name.ilike(f"%{q_doctor_name.strip()}%"))
    if q_status.strip() in {"OPEN", "CLOSED"}:
        encounter_q = encounter_q.where(Encounter.status == q_status.strip())
        count_q = count_q.where(Encounter.status == q_status.strip())
    if q_visit_type.strip():
        encounter_q = encounter_q.where(Encounter.visit_type.ilike(f"%{q_visit_type.strip()}%"))
        count_q = count_q.where(Encounter.visit_type.ilike(f"%{q_visit_type.strip()}%"))
    if branch_filter_id is not None:
        encounter_q = encounter_q.where(Encounter.branch_id == branch_filter_id)
        count_q = count_q.where(Encounter.branch_id == branch_filter_id)

    total = int(db.scalar(count_q) or 0)
    total_pages = _total_pages(total, per_page)
    if page > total_pages:
        page = total_pages
    offset = (page - 1) * per_page

    encounters = db.scalars(encounter_q.order_by(Encounter.id.desc()).offset(offset).limit(per_page)).all()
    pets = db.scalars(pet_q.order_by(Pet.name.asc()).limit(500)).all()
    branches = _branches_for_user(user, db)
    doctors = db.scalars(doctor_q.order_by(User.full_name.asc())).all()
    inventory_items = db.scalars(inventory_item_q.order_by(InventoryItem.name.asc()).limit(500)).all()
    inventory_batches = db.scalars(batch_q.order_by(InventoryBatch.id.desc()).limit(800)).all()
    edit_encounter = db.get(Encounter, int(edit_id)) if edit_id else None
    if edit_encounter is not None and not _is_branch_allowed(user, int(edit_encounter.branch_id)):
        edit_encounter = None
    return _render(
        request,
        "encounters.html",
        user=user,
        encounters=encounters,
        pets=pets,
        branches=branches,
        doctors=doctors,
        inventory_items=inventory_items,
        inventory_batches=inventory_batches,
        edit_encounter=edit_encounter,
        filters={
            "q_id": q_id,
            "q_pet_name": q_pet_name,
            "q_owner_name": q_owner_name,
            "q_owner_phone": q_owner_phone,
            "q_doctor_name": q_doctor_name,
            "q_status": q_status,
            "q_visit_type": q_visit_type,
            "q_branch_id": branch_filter_id,
        },
        pagination={"page": page, "total_pages": total_pages, "total": total, "per_page": per_page},
        max_upload_mb=settings.max_upload_mb,
    )


@app.post("/encounters")
def encounter_create(
    request: Request,
    branch_id: int = Form(...),
    pet_id: int = Form(...),
    doctor_id: int = Form(...),
    visit_type: str = Form("Khám bệnh"),
    chief_complaint: str = Form(""),
    subjective: str = Form(""),
    objective: str = Form(""),
    assessment: str = Form(""),
    plan: str = Form(""),
    db: Session = Depends(get_db),
): 
    user = _require_user(request, db)
    if not _is_branch_allowed(user, branch_id):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    pet = db.get(Pet, pet_id)
    if pet is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy thú cưng")
    if int(pet.branch_id) != int(branch_id):
        raise HTTPException(status_code=400, detail="Thú cưng không thuộc chi nhánh đã chọn")
    doctor = db.get(User, doctor_id)
    if doctor is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy bác sĩ")
    if doctor.role not in {"DOCTOR", "ADMIN"}:
        raise HTTPException(status_code=400, detail="Người được chọn không thuộc vai trò bác sĩ")
    if doctor.branch_id is not None and int(doctor.branch_id) != int(branch_id):
        raise HTTPException(status_code=400, detail="Bác sĩ không thuộc chi nhánh đã chọn")

    encounter = Encounter(
        branch_id=branch_id,
        pet_id=pet_id,
        doctor_id=doctor_id,
        visit_type=visit_type,
        chief_complaint=chief_complaint,
        subjective=subjective,
        objective=objective,
        assessment=assessment,
        plan=plan,
        status="OPEN",
    )
    db.add(encounter)
    db.commit()
    return RedirectResponse(url="/encounters", status_code=302)


@app.post("/encounters/{encounter_id}/update")
def encounter_update(
    encounter_id: int,
    request: Request,
    doctor_id: int = Form(...),
    visit_type: str = Form("Khám bệnh"),
    status: str = Form("OPEN"),
    chief_complaint: str = Form(""),
    subjective: str = Form(""),
    objective: str = Form(""),
    assessment: str = Form(""),
    plan: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["DOCTOR", "ADMIN"])
    encounter = db.get(Encounter, encounter_id)
    if encounter is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ khám")
    if not _is_branch_allowed(user, int(encounter.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    doctor = db.get(User, doctor_id)
    if doctor is None or doctor.role not in {"DOCTOR", "ADMIN"}:
        raise HTTPException(status_code=400, detail="Bác sĩ không hợp lệ")
    if doctor.branch_id is not None and int(doctor.branch_id) != int(encounter.branch_id):
        raise HTTPException(status_code=400, detail="Bác sĩ không thuộc chi nhánh đã chọn")
    if status not in {"OPEN", "CLOSED"}:
        raise HTTPException(status_code=400, detail="Trạng thái hồ sơ không hợp lệ")
    encounter.doctor_id = doctor_id
    encounter.visit_type = visit_type.strip()
    encounter.status = status
    encounter.chief_complaint = chief_complaint
    encounter.subjective = subjective
    encounter.objective = objective
    encounter.assessment = assessment
    encounter.plan = plan
    db.commit()
    return RedirectResponse(url="/encounters", status_code=302)


@app.post("/encounters/{encounter_id}/delete")
def encounter_delete(encounter_id: int, request: Request, db: Session = Depends(get_db)):
    user = _require_user(request, db)
    _require_roles(user, ["DOCTOR", "ADMIN"])
    encounter = db.get(Encounter, encounter_id)
    if encounter is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ khám")
    if not _is_branch_allowed(user, int(encounter.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    db.delete(encounter)
    db.commit()
    return RedirectResponse(url="/encounters", status_code=302)


@app.post("/encounters/{encounter_id}/attachments")
async def upload_attachment(
    encounter_id: int,
    request: Request,
    note: str = Form(""),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["DOCTOR", "ADMIN"])

    encounter = db.get(Encounter, encounter_id)
    if encounter is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ khám")
    if not _is_branch_allowed(user, int(encounter.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")

    content = await file.read()
    max_size_bytes = settings.max_upload_mb * 1024 * 1024
    if len(content) > max_size_bytes:
        raise HTTPException(status_code=400, detail=f"Tệp quá lớn. Tối đa {settings.max_upload_mb}MB")

    safe_name = (file.filename or "upload.bin").replace("/", "_").replace("..", "_")
    storage_key = f"encounter_{encounter_id}_{int(time.time() * 1000)}_{safe_name}"
    dest = UPLOAD_ROOT / storage_key
    dest.write_bytes(content)

    db.add(
        Attachment(
            branch_id=encounter.branch_id,
            encounter_id=encounter_id,
            file_name=safe_name,
            mime_type=file.content_type or "application/octet-stream",
            file_size=len(content),
            storage_key=storage_key,
            note=note,
        )
    )
    db.commit()
    return RedirectResponse(url="/encounters", status_code=302)


@app.get("/inventory", response_class=HTMLResponse)
def inventory_page(
    request: Request,
    item_page: int = Query(1, ge=1),
    batch_page: int = Query(1, ge=1),
    txn_page: int = Query(1, ge=1),
    q_item_name: str = Query(""),
    q_item_sku: str = Query(""),
    q_batch_code: str = Query(""),
    q_txn_type: str = Query(""),
    q_txn_note: str = Query(""),
    edit_item_id: int | None = Query(None),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["INVENTORY_MANAGER", "ADMIN"])
    if not settings.legacy_inventory_enabled:
        return RedirectResponse(url="/v2#v2-inventory", status_code=302)
    allowed = _scope_branch_ids(user)
    per_page = 20

    item_q = select(InventoryItem)
    batch_q = select(InventoryBatch)
    txn_q = select(InventoryTxn)
    item_count_q = select(func.count(InventoryItem.id))
    batch_count_q = select(func.count(InventoryBatch.id))
    txn_count_q = select(func.count(InventoryTxn.id))
    if allowed is not None:
        if not allowed:
            item_q = item_q.where(false())
            batch_q = batch_q.where(false())
            txn_q = txn_q.where(false())
            item_count_q = item_count_q.where(false())
            batch_count_q = batch_count_q.where(false())
            txn_count_q = txn_count_q.where(false())
        else:
            item_q = item_q.where(InventoryItem.branch_id.in_(allowed))
            batch_q = batch_q.where(InventoryBatch.branch_id.in_(allowed))
            txn_q = txn_q.where(InventoryTxn.branch_id.in_(allowed))
            item_count_q = item_count_q.where(InventoryItem.branch_id.in_(allowed))
            batch_count_q = batch_count_q.where(InventoryBatch.branch_id.in_(allowed))
            txn_count_q = txn_count_q.where(InventoryTxn.branch_id.in_(allowed))

    if q_item_name.strip():
        item_q = item_q.where(InventoryItem.name.ilike(f"%{q_item_name.strip()}%"))
        item_count_q = item_count_q.where(InventoryItem.name.ilike(f"%{q_item_name.strip()}%"))
        batch_q = batch_q.join(InventoryItem, InventoryItem.id == InventoryBatch.item_id).where(
            InventoryItem.name.ilike(f"%{q_item_name.strip()}%")
        )
        batch_count_q = batch_count_q.join(InventoryItem, InventoryItem.id == InventoryBatch.item_id).where(
            InventoryItem.name.ilike(f"%{q_item_name.strip()}%")
        )
        txn_q = txn_q.join(InventoryItem, InventoryItem.id == InventoryTxn.item_id).where(
            InventoryItem.name.ilike(f"%{q_item_name.strip()}%")
        )
        txn_count_q = txn_count_q.join(InventoryItem, InventoryItem.id == InventoryTxn.item_id).where(
            InventoryItem.name.ilike(f"%{q_item_name.strip()}%")
        )
    if q_item_sku.strip():
        item_q = item_q.where(InventoryItem.sku.ilike(f"%{q_item_sku.strip()}%"))
        item_count_q = item_count_q.where(InventoryItem.sku.ilike(f"%{q_item_sku.strip()}%"))
    if q_batch_code.strip():
        batch_q = batch_q.where(InventoryBatch.batch_code.ilike(f"%{q_batch_code.strip()}%"))
        batch_count_q = batch_count_q.where(InventoryBatch.batch_code.ilike(f"%{q_batch_code.strip()}%"))
    if q_txn_type.strip():
        txn_q = txn_q.where(InventoryTxn.txn_type.ilike(f"%{q_txn_type.strip()}%"))
        txn_count_q = txn_count_q.where(InventoryTxn.txn_type.ilike(f"%{q_txn_type.strip()}%"))
    if q_txn_note.strip():
        txn_q = txn_q.where(InventoryTxn.note.ilike(f"%{q_txn_note.strip()}%"))
        txn_count_q = txn_count_q.where(InventoryTxn.note.ilike(f"%{q_txn_note.strip()}%"))

    item_total = int(db.scalar(item_count_q) or 0)
    batch_total = int(db.scalar(batch_count_q) or 0)
    txn_total = int(db.scalar(txn_count_q) or 0)
    item_total_pages = _total_pages(item_total, per_page)
    batch_total_pages = _total_pages(batch_total, per_page)
    txn_total_pages = _total_pages(txn_total, per_page)

    if item_page > item_total_pages:
        item_page = item_total_pages
    if batch_page > batch_total_pages:
        batch_page = batch_total_pages
    if txn_page > txn_total_pages:
        txn_page = txn_total_pages

    item_offset = (item_page - 1) * per_page
    batch_offset = (batch_page - 1) * per_page
    txn_offset = (txn_page - 1) * per_page

    items = db.scalars(item_q.order_by(InventoryItem.id.desc()).offset(item_offset).limit(per_page)).all()
    batches = db.scalars(batch_q.order_by(InventoryBatch.id.desc()).offset(batch_offset).limit(per_page)).all()
    txns = db.scalars(txn_q.order_by(InventoryTxn.id.desc()).offset(txn_offset).limit(per_page)).all()
    branches = _branches_for_user(user, db)
    edit_item = db.get(InventoryItem, int(edit_item_id)) if edit_item_id else None
    if edit_item is not None and not _is_branch_allowed(user, int(edit_item.branch_id)):
        edit_item = None
    return _render(
        request,
        "inventory.html",
        user=user,
        items=items,
        edit_item=edit_item,
        batches=batches,
        txns=txns,
        branches=branches,
        filters={
            "q_item_name": q_item_name,
            "q_item_sku": q_item_sku,
            "q_batch_code": q_batch_code,
            "q_txn_type": q_txn_type,
            "q_txn_note": q_txn_note,
        },
        pagination={
            "item_page": item_page,
            "item_total_pages": item_total_pages,
            "item_total": item_total,
            "batch_page": batch_page,
            "batch_total_pages": batch_total_pages,
            "batch_total": batch_total,
            "txn_page": txn_page,
            "txn_total_pages": txn_total_pages,
            "txn_total": txn_total,
            "per_page": per_page,
        },
    )


@app.post("/inventory/items")
def inventory_create_item(
    request: Request,
    branch_id: int = Form(...),
    name: str = Form(...),
    sku: str = Form(""),
    unit: str = Form("unit"),
    reorder_level: float = Form(0),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["INVENTORY_MANAGER", "ADMIN"])
    if not _is_branch_allowed(user, branch_id):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    db.add(
        InventoryItem(
            branch_id=branch_id,
            name=name,
            sku=sku,
            unit=unit,
            reorder_level=reorder_level,
            is_active=True,
        )
    )
    db.commit()
    return RedirectResponse(url="/inventory", status_code=302)


@app.post("/inventory/items/{item_id}/update")
def inventory_update_item(
    item_id: int,
    request: Request,
    branch_id: int = Form(...),
    name: str = Form(...),
    sku: str = Form(""),
    unit: str = Form("unit"),
    reorder_level: float = Form(0),
    is_active: str = Form("1"),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["INVENTORY_MANAGER", "ADMIN"])
    item = db.get(InventoryItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy mặt hàng")
    if not _is_branch_allowed(user, int(item.branch_id)) or not _is_branch_allowed(user, branch_id):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    item.branch_id = branch_id
    item.name = name.strip()
    item.sku = sku.strip()
    item.unit = unit.strip()
    item.reorder_level = reorder_level
    item.is_active = is_active == "1"
    db.commit()
    return RedirectResponse(url="/inventory", status_code=302)


@app.post("/inventory/items/{item_id}/delete")
def inventory_delete_item(item_id: int, request: Request, db: Session = Depends(get_db)):
    user = _require_user(request, db)
    _require_roles(user, ["INVENTORY_MANAGER", "ADMIN"])
    item = db.get(InventoryItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy mặt hàng")
    if not _is_branch_allowed(user, int(item.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    has_batch = (db.scalar(select(func.count(InventoryBatch.id)).where(InventoryBatch.item_id == item_id)) or 0) > 0
    if has_batch:
        item.is_active = False
    else:
        db.delete(item)
    db.commit()
    return RedirectResponse(url="/inventory", status_code=302)


@app.post("/inventory/batches")
def inventory_receive_batch(
    request: Request,
    item_id: int = Form(...),
    batch_code: str = Form(...),
    expiry_date: str = Form(""),
    quantity_on_hand: float = Form(...),
    cost_price: float = Form(0),
    note: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["INVENTORY_MANAGER", "ADMIN"])

    item = db.get(InventoryItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy mặt hàng")
    if not _is_branch_allowed(user, int(item.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")

    expiry_obj = None
    if expiry_date:
        try:
            expiry_obj = date.fromisoformat(expiry_date)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Ngày hết hạn không hợp lệ") from exc

    batch = InventoryBatch(
        branch_id=item.branch_id,
        item_id=item.id,
        batch_code=batch_code,
        expiry_date=expiry_obj,
        quantity_on_hand=quantity_on_hand,
        cost_price=cost_price,
    )
    db.add(batch)
    db.flush()
    db.add(
        InventoryTxn(
            branch_id=item.branch_id,
            item_id=item.id,
            batch_id=batch.id,
            txn_type="IN",
            quantity=quantity_on_hand,
            note=note,
            user_id=user.id,
        )
    )
    db.commit()
    return RedirectResponse(url="/inventory", status_code=302)


@app.post("/inventory/txns/issue")
def inventory_issue_stock(
    request: Request,
    batch_id: int = Form(...),
    quantity: float = Form(...),
    note: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["INVENTORY_MANAGER", "ADMIN"])

    batch = db.get(InventoryBatch, batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy lô hàng")
    if not _is_branch_allowed(user, int(batch.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    if quantity <= 0:
        raise HTTPException(status_code=400, detail="Số lượng phải lớn hơn 0")
    if float(batch.quantity_on_hand) < float(quantity):
        raise HTTPException(status_code=400, detail="Tồn kho không đủ")

    batch.quantity_on_hand = float(batch.quantity_on_hand) - float(quantity)
    db.add(
        InventoryTxn(
            branch_id=batch.branch_id,
            item_id=batch.item_id,
            batch_id=batch.id,
            txn_type="OUT",
            quantity=quantity,
            note=note,
            user_id=user.id,
        )
    )
    db.commit()
    return RedirectResponse(url="/inventory", status_code=302)


@app.post("/encounters/{encounter_id}/prescriptions/items")
def add_prescription_item(
    encounter_id: int,
    request: Request,
    inventory_item_id: int = Form(...),
    dosage: str = Form(""),
    frequency: str = Form(""),
    duration_days: int = Form(0),
    quantity: float = Form(...),
    note: str = Form(""),
    issue_batch_id: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["DOCTOR", "ADMIN"])

    encounter = db.get(Encounter, encounter_id)
    if encounter is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ khám")
    if not _is_branch_allowed(user, int(encounter.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")

    item = db.get(InventoryItem, inventory_item_id)
    if item is None or int(item.branch_id) != int(encounter.branch_id):
        raise HTTPException(status_code=400, detail="Thuốc/vật tư không hợp lệ cho chi nhánh")
    if quantity <= 0:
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

    db.add(
        PrescriptionItem(
            branch_id=encounter.branch_id,
            prescription_id=prescription.id,
            encounter_id=encounter.id,
            inventory_item_id=item.id,
            dosage=dosage,
            frequency=frequency,
            duration_days=duration_days,
            quantity=quantity,
            note=note,
        )
    )

    selected_batch_id = int(issue_batch_id) if issue_batch_id else None
    if selected_batch_id:
        batch = db.get(InventoryBatch, selected_batch_id)
        if batch is None or int(batch.item_id) != int(item.id) or int(batch.branch_id) != int(encounter.branch_id):
            raise HTTPException(status_code=400, detail="Lô xuất không hợp lệ")
        if float(batch.quantity_on_hand) < float(quantity):
            raise HTTPException(status_code=400, detail="Tồn kho lô không đủ")
        batch.quantity_on_hand = float(batch.quantity_on_hand) - float(quantity)
        db.add(
            InventoryTxn(
                branch_id=encounter.branch_id,
                item_id=item.id,
                batch_id=batch.id,
                txn_type="OUT_RX",
                quantity=quantity,
                note=f"Kê đơn từ hồ sơ #{encounter.id}",
                user_id=user.id,
            )
        )
    else:
        _issue_inventory_fefo(
            db=db,
            branch_id=int(encounter.branch_id),
            item_id=int(item.id),
            quantity=float(quantity),
            user_id=user.id,
            note=f"Kê đơn FEFO từ hồ sơ #{encounter.id}",
        )

    db.commit()
    return RedirectResponse(url="/encounters", status_code=302)


@app.post("/prescriptions/{prescription_id}/close")
def close_prescription(prescription_id: int, request: Request, db: Session = Depends(get_db)):
    user = _require_user(request, db)
    _require_roles(user, ["DOCTOR", "ADMIN"])

    prescription = db.get(Prescription, prescription_id)
    if prescription is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn thuốc")
    if not _is_branch_allowed(user, int(prescription.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")

    prescription.status = "CLOSED"
    db.commit()
    return RedirectResponse(url="/encounters", status_code=302)


@app.post("/prescriptions/{prescription_id}/reopen")
def reopen_prescription(prescription_id: int, request: Request, db: Session = Depends(get_db)):
    user = _require_user(request, db)
    _require_roles(user, ["DOCTOR", "ADMIN"])

    prescription = db.get(Prescription, prescription_id)
    if prescription is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn thuốc")
    if not _is_branch_allowed(user, int(prescription.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")

    prescription.status = "OPEN"
    db.commit()
    return RedirectResponse(url="/encounters", status_code=302)


@app.post("/encounters/{encounter_id}/injections")
def add_injection_plan(
    encounter_id: int,
    request: Request,
    inventory_item_id: int = Form(...),
    scheduled_at: str = Form(""),
    note: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["DOCTOR", "ADMIN"])

    encounter = db.get(Encounter, encounter_id)
    if encounter is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ khám")
    if not _is_branch_allowed(user, int(encounter.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")

    item = db.get(InventoryItem, inventory_item_id)
    if item is None or int(item.branch_id) != int(encounter.branch_id):
        raise HTTPException(status_code=400, detail="Thuốc chích không hợp lệ")

    schedule_dt = None
    if scheduled_at:
        try:
            schedule_dt = datetime.fromisoformat(scheduled_at)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Thời gian hẹn chích không hợp lệ") from exc

    db.add(
        InjectionPlan(
            branch_id=encounter.branch_id,
            encounter_id=encounter.id,
            inventory_item_id=item.id,
            scheduled_at=schedule_dt,
            status="PLANNED",
            note=note,
        )
    )
    db.commit()
    return RedirectResponse(url="/encounters", status_code=302)


@app.post("/injections/{injection_id}/perform")
def perform_injection(
    injection_id: int,
    request: Request,
    performed_quantity: float = Form(0),
    issue_batch_id: str = Form(""),
    note: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["DOCTOR", "ADMIN"])

    injection = db.get(InjectionPlan, injection_id)
    if injection is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy y lệnh chích")
    if not _is_branch_allowed(user, int(injection.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    if injection.status == "DONE":
        raise HTTPException(status_code=400, detail="Y lệnh đã được thực hiện")
    if injection.status == "CANCELLED":
        raise HTTPException(status_code=400, detail="Y lệnh đã bị hủy")

    qty = float(performed_quantity or 0)
    selected_batch_id = int(issue_batch_id) if issue_batch_id else None
    if qty > 0:
        if selected_batch_id:
            batch = db.get(InventoryBatch, selected_batch_id)
            if batch is None or int(batch.branch_id) != int(injection.branch_id) or int(batch.item_id) != int(injection.inventory_item_id):
                raise HTTPException(status_code=400, detail="Lô xuất không hợp lệ")
            if float(batch.quantity_on_hand) < qty:
                raise HTTPException(status_code=400, detail="Tồn kho lô không đủ")
            batch.quantity_on_hand = float(batch.quantity_on_hand) - qty
            db.add(
                InventoryTxn(
                    branch_id=injection.branch_id,
                    item_id=injection.inventory_item_id,
                    batch_id=batch.id,
                    txn_type="OUT_INJ",
                    quantity=qty,
                    note=f"Thực hiện y lệnh chích #{injection.id}",
                    user_id=user.id,
                )
            )
        else:
            _issue_inventory_fefo(
                db=db,
                branch_id=int(injection.branch_id),
                item_id=int(injection.inventory_item_id),
                quantity=qty,
                user_id=user.id,
                note=f"Xuất FEFO cho y lệnh chích #{injection.id}",
            )

    injection.status = "DONE"
    injection.performed_at = datetime.utcnow()
    injection.performed_by_id = user.id
    if note:
        injection.note = f"{injection.note}\n{note}".strip()
    db.commit()
    return RedirectResponse(url="/encounters", status_code=302)


@app.post("/injections/{injection_id}/cancel")
def cancel_injection(injection_id: int, request: Request, note: str = Form(""), db: Session = Depends(get_db)):
    user = _require_user(request, db)
    _require_roles(user, ["DOCTOR", "ADMIN"])

    injection = db.get(InjectionPlan, injection_id)
    if injection is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy y lệnh chích")
    if not _is_branch_allowed(user, int(injection.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    if injection.status == "DONE":
        raise HTTPException(status_code=400, detail="Không thể hủy y lệnh đã thực hiện")

    injection.status = "CANCELLED"
    if note:
        injection.note = f"{injection.note}\n{note}".strip()
    db.commit()
    return RedirectResponse(url="/encounters", status_code=302)


@app.get("/grooming", response_class=HTMLResponse)
def grooming_page(
    request: Request,
    service_page: int = Query(1, ge=1),
    order_page: int = Query(1, ge=1),
    q_service_name: str = Query(""),
    q_service_code: str = Query(""),
    q_order_status: str = Query(""),
    q_pet_name: str = Query(""),
    q_customer_name: str = Query(""),
    edit_service_id: int | None = Query(None),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    if not settings.legacy_grooming_enabled:
        return RedirectResponse(url="/v2#v2-grooming", status_code=302)
    allowed = _scope_branch_ids(user)
    per_page = 20

    services_q = select(GroomingService)
    service_count_q = select(func.count(GroomingService.id))
    orders_q = select(GroomingOrder).join(Pet, Pet.id == GroomingOrder.pet_id).join(Customer, Customer.id == GroomingOrder.customer_id)
    order_count_q = (
        select(func.count(GroomingOrder.id))
        .join(Pet, Pet.id == GroomingOrder.pet_id)
        .join(Customer, Customer.id == GroomingOrder.customer_id)
    )
    pet_q = select(Pet)
    customer_q = select(Customer)
    doctor_q = select(User).where(User.role.in_(["DOCTOR", "ADMIN"]), User.is_active.is_(True))
    if allowed is not None:
        if not allowed:
            services_q = services_q.where(false())
            service_count_q = service_count_q.where(false())
            orders_q = orders_q.where(false())
            order_count_q = order_count_q.where(false())
            pet_q = pet_q.where(false())
            customer_q = customer_q.where(false())
            doctor_q = doctor_q.where(false())
        else:
            services_q = services_q.where(GroomingService.branch_id.in_(allowed))
            service_count_q = service_count_q.where(GroomingService.branch_id.in_(allowed))
            orders_q = orders_q.where(GroomingOrder.branch_id.in_(allowed))
            order_count_q = order_count_q.where(GroomingOrder.branch_id.in_(allowed))
            pet_q = pet_q.where(Pet.branch_id.in_(allowed))
            customer_q = customer_q.where(Customer.branch_id.in_(allowed))
            doctor_q = doctor_q.where(User.branch_id.in_(allowed))

    if q_service_name.strip():
        services_q = services_q.where(GroomingService.name.ilike(f"%{q_service_name.strip()}%"))
        service_count_q = service_count_q.where(GroomingService.name.ilike(f"%{q_service_name.strip()}%"))
    if q_service_code.strip():
        services_q = services_q.where(GroomingService.code.ilike(f"%{q_service_code.strip()}%"))
        service_count_q = service_count_q.where(GroomingService.code.ilike(f"%{q_service_code.strip()}%"))
    if q_order_status.strip() in {"NEW", "IN_PROGRESS", "DONE", "CANCELLED"}:
        orders_q = orders_q.where(GroomingOrder.status == q_order_status.strip())
        order_count_q = order_count_q.where(GroomingOrder.status == q_order_status.strip())
    if q_pet_name.strip():
        orders_q = orders_q.where(Pet.name.ilike(f"%{q_pet_name.strip()}%"))
        order_count_q = order_count_q.where(Pet.name.ilike(f"%{q_pet_name.strip()}%"))
    if q_customer_name.strip():
        orders_q = orders_q.where(Customer.full_name.ilike(f"%{q_customer_name.strip()}%"))
        order_count_q = order_count_q.where(Customer.full_name.ilike(f"%{q_customer_name.strip()}%"))

    service_total = int(db.scalar(service_count_q) or 0)
    order_total = int(db.scalar(order_count_q) or 0)
    service_total_pages = _total_pages(service_total, per_page)
    order_total_pages = _total_pages(order_total, per_page)
    if service_page > service_total_pages:
        service_page = service_total_pages
    if order_page > order_total_pages:
        order_page = order_total_pages
    service_offset = (service_page - 1) * per_page
    order_offset = (order_page - 1) * per_page

    services = db.scalars(services_q.order_by(GroomingService.id.desc()).offset(service_offset).limit(per_page)).all()
    orders = db.scalars(orders_q.order_by(GroomingOrder.id.desc()).offset(order_offset).limit(per_page)).all()
    pets = db.scalars(pet_q.order_by(Pet.name.asc()).limit(500)).all()
    customers = db.scalars(customer_q.order_by(Customer.full_name.asc()).limit(500)).all()
    doctors = db.scalars(doctor_q.order_by(User.full_name.asc()).limit(500)).all()
    branches = _branches_for_user(user, db)
    edit_service = db.get(GroomingService, int(edit_service_id)) if edit_service_id else None
    if edit_service is not None and not _is_branch_allowed(user, int(edit_service.branch_id)):
        edit_service = None
    return _render(
        request,
        "grooming.html",
        user=user,
        services=services,
        orders=orders,
        edit_service=edit_service,
        pets=pets,
        customers=customers,
        doctors=doctors,
        branches=branches,
        filters={
            "q_service_name": q_service_name,
            "q_service_code": q_service_code,
            "q_order_status": q_order_status,
            "q_pet_name": q_pet_name,
            "q_customer_name": q_customer_name,
        },
        pagination={
            "service_page": service_page,
            "service_total_pages": service_total_pages,
            "service_total": service_total,
            "order_page": order_page,
            "order_total_pages": order_total_pages,
            "order_total": order_total,
            "per_page": per_page,
        },
    )


@app.post("/grooming/services")
def create_grooming_service(
    request: Request,
    branch_id: int = Form(...),
    code: str = Form(...),
    name: str = Form(...),
    category: str = Form("GROOMING"),
    duration_minutes: int = Form(30),
    price: float = Form(0),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["ADMIN", "INVENTORY_MANAGER"])
    if not _is_branch_allowed(user, branch_id):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    db.add(
        GroomingService(
            branch_id=branch_id,
            code=code.strip(),
            name=name.strip(),
            category=category.strip() or "GROOMING",
            duration_minutes=max(5, int(duration_minutes or 30)),
            price=max(0, float(price or 0)),
            is_active=True,
        )
    )
    db.commit()
    return RedirectResponse(url="/grooming", status_code=302)


@app.post("/grooming/services/{service_id}/update")
def update_grooming_service(
    service_id: int,
    request: Request,
    branch_id: int = Form(...),
    code: str = Form(...),
    name: str = Form(...),
    category: str = Form("GROOMING"),
    duration_minutes: int = Form(30),
    price: float = Form(0),
    is_active: str = Form("1"),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["ADMIN", "INVENTORY_MANAGER"])
    service = db.get(GroomingService, service_id)
    if service is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy dịch vụ")
    if not _is_branch_allowed(user, int(service.branch_id)) or not _is_branch_allowed(user, branch_id):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    service.branch_id = branch_id
    service.code = code.strip()
    service.name = name.strip()
    service.category = category.strip() or "GROOMING"
    service.duration_minutes = max(5, int(duration_minutes or 30))
    service.price = max(0, float(price or 0))
    service.is_active = is_active == "1"
    db.commit()
    return RedirectResponse(url="/grooming", status_code=302)


@app.post("/grooming/services/{service_id}/delete")
def delete_grooming_service(service_id: int, request: Request, db: Session = Depends(get_db)):
    user = _require_user(request, db)
    _require_roles(user, ["ADMIN", "INVENTORY_MANAGER"])
    service = db.get(GroomingService, service_id)
    if service is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy dịch vụ")
    if not _is_branch_allowed(user, int(service.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    in_use = (db.scalar(select(func.count(GroomingOrderItem.id)).where(GroomingOrderItem.service_id == service.id)) or 0) > 0
    if in_use:
        service.is_active = False
    else:
        db.delete(service)
    db.commit()
    return RedirectResponse(url="/grooming", status_code=302)


@app.post("/grooming/orders")
def create_grooming_order(
    request: Request,
    branch_id: int = Form(...),
    customer_id: int = Form(...),
    pet_id: int = Form(...),
    assigned_doctor_id: str = Form(""),
    scheduled_at: str = Form(""),
    note: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["DOCTOR", "ADMIN"])
    if not _is_branch_allowed(user, branch_id):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")

    customer = db.get(Customer, customer_id)
    pet = db.get(Pet, pet_id)
    if customer is None or pet is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy khách hàng hoặc thú cưng")
    if int(customer.branch_id) != int(branch_id) or int(pet.branch_id) != int(branch_id):
        raise HTTPException(status_code=400, detail="Dữ liệu không thuộc chi nhánh đã chọn")

    scheduled_dt = None
    if scheduled_at:
        try:
            scheduled_dt = datetime.fromisoformat(scheduled_at)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Thời gian hẹn không hợp lệ") from exc

    doctor_id_value = int(assigned_doctor_id) if assigned_doctor_id else None

    db.add(
        GroomingOrder(
            branch_id=branch_id,
            customer_id=customer_id,
            pet_id=pet_id,
            assigned_doctor_id=doctor_id_value,
            status="NEW",
            scheduled_at=scheduled_dt,
            note=note,
        )
    )
    db.commit()
    return RedirectResponse(url="/grooming", status_code=302)


@app.post("/grooming/orders/{order_id}/items")
def add_grooming_order_item(
    order_id: int,
    request: Request,
    service_id: int = Form(...),
    quantity: float = Form(1),
    unit_price: float = Form(0),
    note: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["DOCTOR", "ADMIN"])
    order = db.get(GroomingOrder, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu grooming")
    if not _is_branch_allowed(user, int(order.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    if order.status in {"DONE", "CANCELLED"}:
        raise HTTPException(status_code=400, detail="Phiếu đã kết thúc, không thể thêm dịch vụ")

    service = db.get(GroomingService, service_id)
    if service is None or int(service.branch_id) != int(order.branch_id):
        raise HTTPException(status_code=400, detail="Dịch vụ không hợp lệ")

    qty = max(0.1, float(quantity or 1))
    price = float(unit_price) if float(unit_price or 0) > 0 else float(service.price)
    db.add(
        GroomingOrderItem(
            branch_id=order.branch_id,
            order_id=order.id,
            service_id=service.id,
            quantity=qty,
            unit_price=price,
            line_total=qty * price,
            note=note,
        )
    )
    db.commit()
    return RedirectResponse(url="/grooming", status_code=302)


@app.post("/grooming/orders/{order_id}/status")
def update_grooming_status(order_id: int, request: Request, status: str = Form(...), db: Session = Depends(get_db)):
    user = _require_user(request, db)
    _require_roles(user, ["DOCTOR", "ADMIN"])
    order = db.get(GroomingOrder, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu grooming")
    if not _is_branch_allowed(user, int(order.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")

    allowed_status = {"NEW", "IN_PROGRESS", "DONE", "CANCELLED"}
    if status not in allowed_status:
        raise HTTPException(status_code=400, detail="Trạng thái grooming không hợp lệ")

    order.status = status
    now = datetime.utcnow()
    if status == "IN_PROGRESS" and order.started_at is None:
        order.started_at = now
    if status == "DONE":
        order.completed_at = now
    db.commit()
    return RedirectResponse(url="/grooming", status_code=302)


@app.get("/billing", response_class=HTMLResponse)
def billing_page(
    request: Request,
    invoice_page: int = Query(1, ge=1),
    q_invoice_id: str = Query(""),
    q_customer_name: str = Query(""),
    q_pet_name: str = Query(""),
    q_status: str = Query(""),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["ADMIN", "INVENTORY_MANAGER", "DOCTOR"])
    if not settings.legacy_billing_enabled:
        return RedirectResponse(url="/v2#v2-billing", status_code=302)
    allowed = _scope_branch_ids(user)
    per_page = 20

    invoice_q = select(Invoice).join(Customer, Customer.id == Invoice.customer_id).join(Pet, Pet.id == Invoice.pet_id, isouter=True)
    invoice_count_q = select(func.count(Invoice.id)).join(Customer, Customer.id == Invoice.customer_id).join(Pet, Pet.id == Invoice.pet_id, isouter=True)
    encounter_q = select(Encounter).where(Encounter.status == "OPEN")
    grooming_q = select(GroomingOrder).where(GroomingOrder.status == "DONE")
    customer_q = select(Customer)
    pet_q = select(Pet)
    if allowed is not None:
        if not allowed:
            invoice_q = invoice_q.where(false())
            invoice_count_q = invoice_count_q.where(false())
            encounter_q = encounter_q.where(false())
            grooming_q = grooming_q.where(false())
            customer_q = customer_q.where(false())
            pet_q = pet_q.where(false())
        else:
            invoice_q = invoice_q.where(Invoice.branch_id.in_(allowed))
            invoice_count_q = invoice_count_q.where(Invoice.branch_id.in_(allowed))
            encounter_q = encounter_q.where(Encounter.branch_id.in_(allowed))
            grooming_q = grooming_q.where(GroomingOrder.branch_id.in_(allowed))
            customer_q = customer_q.where(Customer.branch_id.in_(allowed))
            pet_q = pet_q.where(Pet.branch_id.in_(allowed))

    if q_invoice_id.strip().isdigit():
        invoice_q = invoice_q.where(Invoice.id == int(q_invoice_id.strip()))
        invoice_count_q = invoice_count_q.where(Invoice.id == int(q_invoice_id.strip()))
    if q_customer_name.strip():
        invoice_q = invoice_q.where(Customer.full_name.ilike(f"%{q_customer_name.strip()}%"))
        invoice_count_q = invoice_count_q.where(Customer.full_name.ilike(f"%{q_customer_name.strip()}%"))
    if q_pet_name.strip():
        invoice_q = invoice_q.where(Pet.name.ilike(f"%{q_pet_name.strip()}%"))
        invoice_count_q = invoice_count_q.where(Pet.name.ilike(f"%{q_pet_name.strip()}%"))
    if q_status.strip() in {"OPEN", "PARTIAL", "PAID", "CANCELLED"}:
        invoice_q = invoice_q.where(Invoice.status == q_status.strip())
        invoice_count_q = invoice_count_q.where(Invoice.status == q_status.strip())

    total = int(db.scalar(invoice_count_q) or 0)
    total_pages = _total_pages(total, per_page)
    if invoice_page > total_pages:
        invoice_page = total_pages
    offset = (invoice_page - 1) * per_page

    invoices = db.scalars(invoice_q.order_by(Invoice.id.desc()).offset(offset).limit(per_page)).all()
    encounters = db.scalars(encounter_q.order_by(Encounter.id.desc()).limit(200)).all()
    grooming_orders = db.scalars(grooming_q.order_by(GroomingOrder.id.desc()).limit(200)).all()
    customers = db.scalars(customer_q.order_by(Customer.full_name.asc()).limit(500)).all()
    pets = db.scalars(pet_q.order_by(Pet.name.asc()).limit(500)).all()
    branches = _branches_for_user(user, db)

    return _render(
        request,
        "billing.html",
        user=user,
        invoices=invoices,
        encounters=encounters,
        grooming_orders=grooming_orders,
        customers=customers,
        pets=pets,
        branches=branches,
        filters={
            "q_invoice_id": q_invoice_id,
            "q_customer_name": q_customer_name,
            "q_pet_name": q_pet_name,
            "q_status": q_status,
        },
        pagination={"invoice_page": invoice_page, "invoice_total_pages": total_pages, "invoice_total": total, "per_page": per_page},
    )


@app.post("/billing/invoices/manual")
def create_manual_invoice(
    request: Request,
    branch_id: int = Form(...),
    customer_id: int = Form(...),
    pet_id: str = Form(""),
    description: str = Form(...),
    quantity: float = Form(1),
    unit_price: float = Form(...),
    discount_amount: float = Form(0),
    note: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["ADMIN", "INVENTORY_MANAGER"])
    if not _is_branch_allowed(user, int(branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")

    qty = max(0.1, float(quantity or 1))
    price = max(0.0, float(unit_price or 0))
    line_total = qty * price
    pet_id_value = int(pet_id) if pet_id else None
    invoice = Invoice(
        branch_id=branch_id,
        customer_id=customer_id,
        pet_id=pet_id_value,
        status="OPEN",
        discount_amount=max(0.0, float(discount_amount or 0)),
        note=note,
        cashier_id=user.id,
    )
    db.add(invoice)
    db.flush()
    db.add(
        InvoiceItem(
            branch_id=branch_id,
            invoice_id=invoice.id,
            source_type="MANUAL",
            source_id=None,
            description=description,
            quantity=qty,
            unit_price=price,
            line_total=line_total,
        )
    )
    db.flush()
    db.refresh(invoice)
    _recalculate_invoice(invoice)
    db.commit()
    return RedirectResponse(url="/billing", status_code=302)


@app.post("/billing/invoices/from-encounter")
def create_invoice_from_encounter(
    request: Request,
    encounter_id: int = Form(...),
    discount_amount: float = Form(0),
    note: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["ADMIN", "INVENTORY_MANAGER", "DOCTOR"])

    encounter = db.get(Encounter, encounter_id)
    if encounter is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ khám")
    if not _is_branch_allowed(user, int(encounter.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")

    pet = encounter.pet
    if pet is None:
        raise HTTPException(status_code=400, detail="Hồ sơ khám chưa gắn thú cưng")
    customer = pet.customer
    if customer is None:
        raise HTTPException(status_code=400, detail="Thú cưng chưa có chủ nuôi")

    existing = db.scalar(select(Invoice).where(Invoice.encounter_id == encounter.id, Invoice.status != "CANCELLED"))
    if existing is not None:
        raise HTTPException(status_code=400, detail="Hồ sơ khám đã có hóa đơn")

    invoice = Invoice(
        branch_id=encounter.branch_id,
        customer_id=customer.id,
        pet_id=pet.id,
        encounter_id=encounter.id,
        status="OPEN",
        discount_amount=max(0.0, float(discount_amount or 0)),
        note=note,
        cashier_id=user.id,
    )
    db.add(invoice)
    db.flush()

    for prescription in encounter.prescriptions:
        for item in prescription.items:
            qty = float(item.quantity)
            if qty <= 0:
                continue
            unit_price = 0.0
            batches = _available_batches_fefo(db, int(encounter.branch_id), int(item.inventory_item_id))
            if batches:
                unit_price = float(batches[0].cost_price)
            if unit_price <= 0:
                unit_price = 10000.0
            db.add(
                InvoiceItem(
                    branch_id=encounter.branch_id,
                    invoice_id=invoice.id,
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
            invoice_id=invoice.id,
            source_type="ENCOUNTER",
            source_id=encounter.id,
            description=f"Phí khám: {encounter.visit_type}",
            quantity=1,
            unit_price=consultation_fee,
            line_total=consultation_fee,
        )
    )

    db.flush()
    db.refresh(invoice)
    _recalculate_invoice(invoice)
    db.commit()
    return RedirectResponse(url="/billing", status_code=302)


@app.post("/billing/invoices/from-grooming")
def create_invoice_from_grooming(
    request: Request,
    grooming_order_id: int = Form(...),
    discount_amount: float = Form(0),
    note: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["ADMIN", "INVENTORY_MANAGER", "DOCTOR"])

    order = db.get(GroomingOrder, grooming_order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu grooming")
    if not _is_branch_allowed(user, int(order.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    if order.status != "DONE":
        raise HTTPException(status_code=400, detail="Chỉ lập hóa đơn cho phiếu grooming đã hoàn tất")

    existing = db.scalar(select(Invoice).where(Invoice.grooming_order_id == order.id, Invoice.status != "CANCELLED"))
    if existing is not None:
        raise HTTPException(status_code=400, detail="Phiếu grooming đã có hóa đơn")

    invoice = Invoice(
        branch_id=order.branch_id,
        customer_id=order.customer_id,
        pet_id=order.pet_id,
        grooming_order_id=order.id,
        status="OPEN",
        discount_amount=max(0.0, float(discount_amount or 0)),
        note=note,
        cashier_id=user.id,
    )
    db.add(invoice)
    db.flush()

    for item in order.items:
        qty = float(item.quantity)
        unit_price = float(item.unit_price)
        db.add(
            InvoiceItem(
                branch_id=order.branch_id,
                invoice_id=invoice.id,
                source_type="GROOMING",
                source_id=item.id,
                description=f"Grooming: {item.service.name if item.service else 'Dịch vụ'}",
                quantity=qty,
                unit_price=unit_price,
                line_total=qty * unit_price,
            )
        )

    db.flush()
    db.refresh(invoice)
    _recalculate_invoice(invoice)
    db.commit()
    return RedirectResponse(url="/billing", status_code=302)


@app.post("/billing/invoices/{invoice_id}/payments")
def add_invoice_payment(
    invoice_id: int,
    request: Request,
    amount: float = Form(...),
    note: str = Form(""),
    db: Session = Depends(get_db),
):
    user = _require_user(request, db)
    _require_roles(user, ["ADMIN", "INVENTORY_MANAGER"])
    invoice = db.get(Invoice, invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hóa đơn")
    if not _is_branch_allowed(user, int(invoice.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    if invoice.status == "CANCELLED":
        raise HTTPException(status_code=400, detail="Hóa đơn đã hủy")

    pay_amount = float(amount or 0)
    if pay_amount <= 0:
        raise HTTPException(status_code=400, detail="Số tiền thu phải lớn hơn 0")

    remaining = max(0.0, float(invoice.total_amount) - float(invoice.paid_amount))
    if pay_amount > remaining:
        raise HTTPException(status_code=400, detail="Số tiền thu vượt quá số tiền còn lại")

    db.add(
        InvoicePayment(
            branch_id=invoice.branch_id,
            invoice_id=invoice.id,
            payment_method="CASH",
            amount=pay_amount,
            note=note,
            cashier_id=user.id,
        )
    )
    db.flush()
    db.refresh(invoice)
    _recalculate_invoice(invoice)
    db.commit()
    return RedirectResponse(url="/billing", status_code=302)


@app.post("/billing/invoices/{invoice_id}/cancel")
def cancel_invoice(invoice_id: int, request: Request, db: Session = Depends(get_db)):
    user = _require_user(request, db)
    _require_roles(user, ["ADMIN", "INVENTORY_MANAGER"])
    invoice = db.get(Invoice, invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hóa đơn")
    if not _is_branch_allowed(user, int(invoice.branch_id)):
        raise HTTPException(status_code=403, detail="Bạn không có quyền với chi nhánh này")
    if float(invoice.paid_amount) > 0:
        raise HTTPException(status_code=400, detail="Không thể hủy hóa đơn đã thu tiền")
    invoice.status = "CANCELLED"
    db.commit()
    return RedirectResponse(url="/billing", status_code=302)
