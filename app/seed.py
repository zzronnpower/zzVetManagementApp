import random
import unicodedata
from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import settings
from .models import (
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
from .security import hash_password


def _slugify(text: str) -> str:
    plain = unicodedata.normalize("NFD", text)
    plain = "".join(c for c in plain if unicodedata.category(c) != "Mn")
    plain = plain.lower().replace("đ", "d")
    allowed = "abcdefghijklmnopqrstuvwxyz0123456789"
    chars = [c if c in allowed else "_" for c in plain]
    return "".join(chars).strip("_")


def _ensure_user(db: Session, username: str, full_name: str, role: str, branch_id: int | None, password: str) -> User:
    user = db.scalar(select(User).where(User.username == username))
    if user is None:
        user = User(
            username=username,
            full_name=full_name,
            role=role,
            password_hash=hash_password(password),
            branch_id=branch_id,
            is_active=True,
        )
        db.add(user)
        db.flush()
        return user

    user.full_name = full_name
    user.role = role
    user.branch_id = branch_id if branch_id is not None else user.branch_id
    user.is_active = True
    return user


def _ensure_branch(db: Session, code: str, name: str, address: str, phone: str) -> Branch:
    branch = db.scalar(select(Branch).where(Branch.code == code))
    if branch is None:
        branch = Branch(code=code, name=name, address=address, phone=phone, is_active=True)
        db.add(branch)
        db.flush()
        return branch
    branch.name = name
    branch.address = address
    branch.phone = phone
    branch.is_active = True
    return branch


def _seed_bulk_demo_data(db: Session, branches: list[Branch]) -> None:
    rng = random.Random(20260302)

    doctor_names = [
        "Tấn Đạt",
        "Trung Hiếu",
        "Mai Thy",
        "Đông Nhựt",
        "Thu Hồng",
        "Thanh Hà",
        "Minh Đăng",
        "Các Hữu",
        "Thanh Phong",
        "Thoại My",
        "Mộng Thùy",
    ]
    for idx, name in enumerate(doctor_names):
        username = f"doctor_{_slugify(name)}"
        branch = branches[idx % len(branches)]
        _ensure_user(db, username, name, "DOCTOR", branch.id, "doctor123")

    for idx, branch in enumerate(branches, start=1):
        _ensure_user(db, f"warehouse_{idx}", f"Quản lý kho {branch.name}", "INVENTORY_MANAGER", branch.id, "warehouse123")

    existing_customers = db.scalar(select(func.count(Customer.id))) or 0
    if existing_customers < 120:
        family_names = ["Nguyễn", "Trần", "Lê", "Phạm", "Huỳnh", "Phan", "Vũ", "Đỗ", "Bùi", "Đặng"]
        middle_names = ["Minh", "Anh", "Ngọc", "Hoàng", "Gia", "Thanh", "Thu", "Quốc", "Hữu", "Mỹ"]
        given_names = ["Hà", "Lan", "Vy", "Đạt", "Hiếu", "Thảo", "Hương", "Dương", "Khang", "Linh"]
        streets = ["Lê Đại Hành", "Nguyễn Tri Phương", "3/2", "Ngô Gia Tự", "Trần Hưng Đạo", "Hoàng Sa"]

        for i in range(220):
            branch = branches[i % len(branches)]
            full_name = f"{rng.choice(family_names)} {rng.choice(middle_names)} {rng.choice(given_names)}"
            phone = f"09{rng.randint(10000000, 99999999)}"
            email = f"khach{i+1}@cunmiu.vn"
            address = f"{rng.randint(10, 999)} {rng.choice(streets)}, Quận {rng.randint(1, 12)}"
            existing = db.scalar(select(Customer).where(Customer.phone == phone))
            if existing is not None:
                continue
            db.add(
                Customer(
                    branch_id=branch.id,
                    full_name=full_name,
                    phone=phone,
                    email=email,
                    address=address,
                    notes="Khách hàng seed tự động",
                )
            )
        db.flush()

    customers = list(db.scalars(select(Customer).order_by(Customer.id.asc()).limit(500)).all())
    if (db.scalar(select(func.count(Pet.id))) or 0) < 250:
        pet_names = ["Milu", "Bông", "Mướp", "Tom", "Bim", "Mochi", "Nâu", "Sushi", "Cáo", "Mít"]
        breeds_dog = ["Poodle", "Pug", "Shiba", "Corgi", "Phốc sóc", "Chihuahua"]
        breeds_cat = ["Mèo ta", "ALN", "Munchkin", "Ba Tư", "British Shorthair"]
        for idx, c in enumerate(customers[:260]):
            species = "cho" if idx % 2 == 0 else "meo"
            breed = rng.choice(breeds_dog if species == "cho" else breeds_cat)
            db.add(
                Pet(
                    branch_id=c.branch_id,
                    customer_id=c.id,
                    name=f"{rng.choice(pet_names)} {idx+1}",
                    species=species,
                    breed=breed,
                    sex="Đực" if idx % 2 == 0 else "Cái",
                    age_months=rng.randint(6, 120),
                    weight_kg=round(rng.uniform(2.5, 18.0), 2),
                    color=rng.choice(["Trắng", "Đen", "Vàng", "Xám", "Tam thể"]),
                    medical_alerts="",
                )
            )
        db.flush()

    inventory_seed = [
        ("Amoxicillin 250mg", "THUOC"),
        ("Cefalexin 500mg", "THUOC"),
        ("Thuốc nhỏ mắt", "THUOC"),
        ("Vitamin tổng hợp", "THUOC"),
        ("Dung dịch sát khuẩn", "VAT_TU"),
        ("Găng tay y tế", "VAT_TU"),
        ("Kim tiêm 5ml", "VAT_TU"),
        ("Băng gạc y tế", "VAT_TU"),
        ("Sữa tắm khử mùi", "GROOM"),
        ("Dầu xả lông mượt", "GROOM"),
    ]
    for branch in branches:
        item_count = db.scalar(select(func.count(InventoryItem.id)).where(InventoryItem.branch_id == branch.id)) or 0
        if item_count >= 20:
            continue
        for idx in range(30):
            base_name, group = inventory_seed[idx % len(inventory_seed)]
            sku = f"{group}-{branch.code}-{idx+1:03d}"
            item = db.scalar(select(InventoryItem).where(InventoryItem.branch_id == branch.id, InventoryItem.sku == sku))
            if item is not None:
                continue
            item = InventoryItem(
                branch_id=branch.id,
                name=f"{base_name} #{idx+1}",
                sku=sku,
                unit="lọ" if "THUOC" in group else "cái",
                reorder_level=15,
                is_active=True,
            )
            db.add(item)
            db.flush()

            for bidx in range(3):
                qty = round(rng.uniform(15, 80), 2)
                expiry = date.today() + timedelta(days=rng.randint(20, 420))
                batch = InventoryBatch(
                    branch_id=branch.id,
                    item_id=item.id,
                    batch_code=f"{sku}-L{bidx+1}",
                    expiry_date=expiry,
                    quantity_on_hand=qty,
                    cost_price=round(rng.uniform(12000, 80000), 2),
                )
                db.add(batch)
                db.flush()
                db.add(
                    InventoryTxn(
                        branch_id=branch.id,
                        item_id=item.id,
                        batch_id=batch.id,
                        txn_type="IN",
                        quantity=qty,
                        note="Seed dữ liệu mẫu",
                        user_id=None,
                    )
                )
        db.flush()

    doctors = list(db.scalars(select(User).where(User.role == "DOCTOR").order_by(User.id.asc())).all())
    pets = list(db.scalars(select(Pet).order_by(Pet.id.asc()).limit(500)).all())
    items = list(db.scalars(select(InventoryItem).order_by(InventoryItem.id.asc())).all())

    if (db.scalar(select(func.count(Encounter.id))) or 0) < 180:
        for idx, pet in enumerate(pets[:320]):
            doctor_candidates = [d for d in doctors if int(d.branch_id or 0) == int(pet.branch_id)]
            doctor = doctor_candidates[idx % len(doctor_candidates)] if doctor_candidates else (doctors[idx % len(doctors)] if doctors else None)
            encounter = Encounter(
                branch_id=pet.branch_id,
                pet_id=pet.id,
                doctor_id=doctor.id if doctor else None,
                visit_type=rng.choice(["Khám bệnh", "Tái khám", "Tiêm phòng"]),
                status="OPEN" if idx % 5 != 0 else "CLOSED",
                chief_complaint="Biếng ăn, mệt mỏi",
                subjective="Ăn ít hơn bình thường",
                objective="Nhiệt độ tăng nhẹ",
                assessment="Nghi nhiễm khuẩn nhẹ",
                plan="Theo dõi và dùng thuốc 3-5 ngày",
            )
            db.add(encounter)
            db.flush()

            branch_items = [i for i in items if int(i.branch_id) == int(encounter.branch_id)]
            if not branch_items:
                continue
            selected_items = branch_items[:2]
            rx = Prescription(
                branch_id=encounter.branch_id,
                encounter_id=encounter.id,
                doctor_id=encounter.doctor_id,
                status="OPEN" if idx % 4 != 0 else "CLOSED",
                note="Đơn thuốc mẫu",
            )
            db.add(rx)
            db.flush()

            for med in selected_items:
                qty = round(rng.uniform(1, 4), 2)
                db.add(
                    PrescriptionItem(
                        branch_id=encounter.branch_id,
                        prescription_id=rx.id,
                        encounter_id=encounter.id,
                        inventory_item_id=med.id,
                        dosage="1 viên",
                        frequency="2 lần/ngày",
                        duration_days=rng.randint(3, 7),
                        quantity=qty,
                        note="Sau ăn",
                    )
                )

            inj_item = branch_items[2] if len(branch_items) > 2 else branch_items[0]
            status = "PLANNED"
            performed_by = None
            performed_at = None
            if idx % 6 == 0:
                status = "DONE"
                performed_by = encounter.doctor_id
                performed_at = datetime.utcnow() - timedelta(days=rng.randint(1, 15))
            elif idx % 11 == 0:
                status = "CANCELLED"

            db.add(
                InjectionPlan(
                    branch_id=encounter.branch_id,
                    encounter_id=encounter.id,
                    inventory_item_id=inj_item.id,
                    scheduled_at=datetime.utcnow() + timedelta(days=rng.randint(1, 14)),
                    status=status,
                    note="Y lệnh mẫu",
                    performed_by_id=performed_by,
                    performed_at=performed_at,
                )
            )
        db.flush()

    for branch in branches:
        service_count = db.scalar(select(func.count(GroomingService.id)).where(GroomingService.branch_id == branch.id)) or 0
        if service_count >= 8:
            continue
        service_definitions = [
            ("TAM_CO_BAN", "Tắm cơ bản", 95000, 45),
            ("VE_SINH_TAI", "Vệ sinh tai", 50000, 20),
            ("CAT_MONG", "Cắt móng", 35000, 15),
            ("CAT_TIA_LONG", "Cắt tỉa lông", 180000, 60),
            ("GOI_CAO_CAP", "Gội cao cấp", 140000, 50),
            ("KHU_MUI", "Khử mùi", 70000, 25),
            ("THAO_GO_ROI", "Tháo gỡ rối", 90000, 35),
            ("COMBO_SPA", "Combo SPA", 290000, 90),
        ]
        for code, name, price, duration in service_definitions:
            exists = db.scalar(select(GroomingService).where(GroomingService.branch_id == branch.id, GroomingService.code == code))
            if exists is not None:
                continue
            db.add(
                GroomingService(
                    branch_id=branch.id,
                    code=code,
                    name=name,
                    category="GROOMING",
                    duration_minutes=duration,
                    price=price,
                    is_active=True,
                )
            )
        db.flush()

    grooming_services = list(db.scalars(select(GroomingService).order_by(GroomingService.id.asc())).all())
    if (db.scalar(select(func.count(GroomingOrder.id))) or 0) < 120:
        for idx, pet in enumerate(pets[:160]):
            customer = pet.customer
            if customer is None:
                continue
            branch_services = [s for s in grooming_services if int(s.branch_id) == int(pet.branch_id)]
            if not branch_services:
                continue
            doctor_candidates = [d for d in doctors if int(d.branch_id or 0) == int(pet.branch_id)]
            assigned = doctor_candidates[idx % len(doctor_candidates)] if doctor_candidates else None
            status = rng.choice(["NEW", "IN_PROGRESS", "DONE", "DONE", "CANCELLED"])
            order = GroomingOrder(
                branch_id=pet.branch_id,
                customer_id=customer.id,
                pet_id=pet.id,
                assigned_doctor_id=assigned.id if assigned else None,
                status=status,
                scheduled_at=datetime.utcnow() + timedelta(days=rng.randint(-7, 10)),
                started_at=datetime.utcnow() + timedelta(days=rng.randint(-6, 10)) if status in {"IN_PROGRESS", "DONE"} else None,
                completed_at=datetime.utcnow() + timedelta(days=rng.randint(-5, 10)) if status == "DONE" else None,
                note="Phiếu grooming mẫu",
            )
            db.add(order)
            db.flush()

            service_count = rng.randint(1, 3)
            for service in branch_services[:service_count]:
                qty = 1
                price = float(service.price)
                db.add(
                    GroomingOrderItem(
                        branch_id=order.branch_id,
                        order_id=order.id,
                        service_id=service.id,
                        quantity=qty,
                        unit_price=price,
                        line_total=qty * price,
                        note="",
                    )
                )
        db.flush()

    encounters = list(db.scalars(select(Encounter).order_by(Encounter.id.asc()).limit(260)).all())
    grooming_orders = list(db.scalars(select(GroomingOrder).where(GroomingOrder.status == "DONE").order_by(GroomingOrder.id.asc()).limit(220)).all())
    if (db.scalar(select(func.count(Invoice.id))) or 0) < 180:
        for encounter in encounters[:120]:
            pet = encounter.pet
            if pet is None or pet.customer is None:
                continue
            exists = db.scalar(select(Invoice).where(Invoice.encounter_id == encounter.id))
            if exists is not None:
                continue
            invoice = Invoice(
                branch_id=encounter.branch_id,
                customer_id=pet.customer.id,
                pet_id=pet.id,
                encounter_id=encounter.id,
                status="OPEN",
                subtotal=0,
                discount_amount=0,
                total_amount=0,
                paid_amount=0,
                note="Hóa đơn khám mẫu",
                cashier_id=None,
            )
            db.add(invoice)
            db.flush()
            fee = rng.choice([100000, 120000, 150000])
            db.add(
                InvoiceItem(
                    branch_id=invoice.branch_id,
                    invoice_id=invoice.id,
                    source_type="ENCOUNTER",
                    source_id=encounter.id,
                    description=f"Phí khám {encounter.visit_type}",
                    quantity=1,
                    unit_price=fee,
                    line_total=fee,
                )
            )
            invoice.subtotal = fee
            invoice.total_amount = fee
            paid = rng.choice([0, fee / 2, fee])
            if paid > 0:
                db.add(
                    InvoicePayment(
                        branch_id=invoice.branch_id,
                        invoice_id=invoice.id,
                        payment_method="CASH",
                        amount=paid,
                        note="Thu tiền seed",
                        cashier_id=None,
                    )
                )
                invoice.paid_amount = paid
            invoice.status = "PAID" if paid >= fee else ("PARTIAL" if paid > 0 else "OPEN")

        for order in grooming_orders[:120]:
            exists = db.scalar(select(Invoice).where(Invoice.grooming_order_id == order.id))
            if exists is not None:
                continue
            invoice = Invoice(
                branch_id=order.branch_id,
                customer_id=order.customer_id,
                pet_id=order.pet_id,
                grooming_order_id=order.id,
                status="OPEN",
                subtotal=0,
                discount_amount=0,
                total_amount=0,
                paid_amount=0,
                note="Hóa đơn grooming mẫu",
                cashier_id=None,
            )
            db.add(invoice)
            db.flush()

            subtotal = 0.0
            for item in order.items:
                line_total = float(item.line_total)
                subtotal += line_total
                db.add(
                    InvoiceItem(
                        branch_id=invoice.branch_id,
                        invoice_id=invoice.id,
                        source_type="GROOMING",
                        source_id=item.id,
                        description=f"Grooming: {item.service.name if item.service else 'Dịch vụ'}",
                        quantity=item.quantity,
                        unit_price=item.unit_price,
                        line_total=item.line_total,
                    )
                )
            invoice.subtotal = subtotal
            invoice.total_amount = subtotal
            paid = rng.choice([0, subtotal / 2, subtotal])
            if paid > 0:
                db.add(
                    InvoicePayment(
                        branch_id=invoice.branch_id,
                        invoice_id=invoice.id,
                        payment_method="CASH",
                        amount=paid,
                        note="Thu tiền seed",
                        cashier_id=None,
                    )
                )
                invoice.paid_amount = paid
            invoice.status = "PAID" if paid >= subtotal else ("PARTIAL" if paid > 0 else "OPEN")


def seed_initial_data(db: Session) -> None:
    main_branch = _ensure_branch(
        db,
        "CN326TTV",
        settings.default_branch_name,
        "326 Tùng Thiện Vương, P.14, Q.8, TP.HCM",
        "0909000001",
    )
    branch_2 = _ensure_branch(
        db,
        "CNQ11LTT",
        "CN Lý Thường Kiệt",
        "45 Lý Thường Kiệt, Quận 11, TP.HCM",
        "0909000002",
    )
    branch_3 = _ensure_branch(
        db,
        "CNTPTD",
        "CN Thủ Đức",
        "102 Võ Văn Ngân, TP. Thủ Đức, TP.HCM",
        "0909000003",
    )
    branches = [main_branch, branch_2, branch_3]

    _ensure_user(db, "admin", "Quản trị hệ thống", "ADMIN", main_branch.id, "admin123")
    _ensure_user(db, "doctor", "Bác sĩ mặc định", "DOCTOR", main_branch.id, "doctor123")
    _ensure_user(db, "warehouse", "Quản lý kho mặc định", "INVENTORY_MANAGER", main_branch.id, "warehouse123")

    if settings.seed_bulk_demo:
        _seed_bulk_demo_data(db, branches)

    db.commit()
