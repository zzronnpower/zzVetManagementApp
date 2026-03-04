from __future__ import annotations

from datetime import datetime, timedelta
from uuid import uuid4

import httpx
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.models import (
    Branch,
    Customer,
    Encounter,
    GroomingOrder,
    GroomingService,
    InjectionPlan,
    Invoice,
    InventoryBatch,
    InventoryItem,
    InventoryTxn,
    Pet,
    Prescription,
    User,
)


BASE_URL = "http://localhost:8002"
DB_URL = "postgresql+psycopg2://vetapp:vetapp@localhost:5433/vet_management"


def _login_admin() -> httpx.Client:
    client = httpx.Client(base_url=BASE_URL, follow_redirects=False, timeout=20.0)
    res = client.post("/login", data={"username": "admin", "password": "admin123"})
    assert res.status_code == 302
    return client


def test_seed_contains_requested_doctors() -> None:
    required = {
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
    }
    engine = create_engine(DB_URL, future=True)
    with Session(engine) as db:
        found = {u.full_name for u in db.scalars(select(User).where(User.role == "DOCTOR")).all()}
    assert required.issubset(found)


def test_phase2_phase3_phase4_end_to_end() -> None:
    marker = uuid4().hex[:8]
    engine = create_engine(DB_URL, future=True)
    with Session(engine) as db:
        branch = db.scalar(select(Branch).order_by(Branch.id.asc()))
        assert branch is not None
        doctor = db.scalar(select(User).where(User.role == "DOCTOR", User.branch_id == branch.id).order_by(User.id.asc()))
        assert doctor is not None
        customer = Customer(
            branch_id=branch.id,
            full_name=f"Khách test {marker}",
            phone=f"0988{int(marker, 16) % 1000000:06d}",
            email=f"{marker}@test.vn",
            address="Địa chỉ test",
            notes="",
        )
        db.add(customer)
        db.flush()
        pet = Pet(
            branch_id=branch.id,
            customer_id=customer.id,
            name=f"Boss {marker}",
            species="cho",
            breed="Poodle",
            sex="Đực",
            age_months=24,
            weight_kg=7.5,
            color="Nâu",
            medical_alerts="",
        )
        db.add(pet)
        db.flush()

        item = InventoryItem(
            branch_id=branch.id,
            name=f"Thuốc test {marker}",
            sku=f"TEST-{marker}",
            unit="lọ",
            reorder_level=1,
            is_active=True,
        )
        db.add(item)
        db.flush()

        b1 = InventoryBatch(
            branch_id=branch.id,
            item_id=item.id,
            batch_code=f"B1-{marker}",
            expiry_date=datetime.utcnow().date() + timedelta(days=5),
            quantity_on_hand=2,
            cost_price=10000,
        )
        b2 = InventoryBatch(
            branch_id=branch.id,
            item_id=item.id,
            batch_code=f"B2-{marker}",
            expiry_date=datetime.utcnow().date() + timedelta(days=20),
            quantity_on_hand=4,
            cost_price=11000,
        )
        db.add_all([b1, b2])
        db.commit()
        branch_id = branch.id
        doctor_id = doctor.id
        customer_id = customer.id
        pet_id = pet.id
        item_id = item.id

    client = _login_admin()

    # Tao ho so kham
    res = client.post(
        "/encounters",
        data={
            "branch_id": branch_id,
            "pet_id": pet_id,
            "doctor_id": doctor_id,
            "visit_type": "Khám bệnh",
            "chief_complaint": "Test",
            "subjective": "Test",
            "objective": "Test",
            "assessment": "Test",
            "plan": "Test",
        },
    )
    assert res.status_code == 302

    with Session(engine) as db:
        encounter = db.scalar(select(Encounter).where(Encounter.pet_id == pet_id).order_by(Encounter.id.desc()))
        assert encounter is not None
        encounter_id = encounter.id

    # Ke don FEFO khong chon lo
    res = client.post(
        f"/encounters/{encounter_id}/prescriptions/items",
        data={
            "inventory_item_id": item_id,
            "dosage": "1 viên",
            "frequency": "2 lần/ngày",
            "duration_days": 5,
            "quantity": 3,
            "note": "Test FEFO",
            "issue_batch_id": "",
        },
    )
    assert res.status_code == 302

    with Session(engine) as db:
        txns = list(
            db.scalars(
                select(InventoryTxn).where(
                    InventoryTxn.item_id == item.id,
                    InventoryTxn.txn_type == "OUT_RX",
                    InventoryTxn.note.like(f"%{encounter_id}%"),
                )
            ).all()
        )
        assert sum(float(t.quantity) for t in txns) >= 3.0
        prescription = db.scalar(select(Prescription).where(Prescription.encounter_id == encounter_id).order_by(Prescription.id.desc()))
        assert prescription is not None
        prescription_id = prescription.id

    res = client.post(f"/prescriptions/{prescription_id}/close")
    assert res.status_code == 302
    res = client.post(f"/prescriptions/{prescription_id}/reopen")
    assert res.status_code == 302

    # Tao y lenh chich va thuc hien
    res = client.post(
        f"/encounters/{encounter_id}/injections",
        data={"inventory_item_id": item_id, "scheduled_at": "", "note": "Test inj"},
    )
    assert res.status_code == 302
    with Session(engine) as db:
        inj = db.scalar(select(InjectionPlan).where(InjectionPlan.encounter_id == encounter_id).order_by(InjectionPlan.id.desc()))
        assert inj is not None
        injection_id = inj.id

    res = client.post(
        f"/injections/{injection_id}/perform",
        data={"performed_quantity": 1, "issue_batch_id": "", "note": "Đã chích"},
    )
    assert res.status_code == 302
    with Session(engine) as db:
        inj = db.get(InjectionPlan, injection_id)
        assert inj is not None
        assert inj.status == "DONE"
        assert inj.performed_by_id is not None

    # Phase 3: grooming
    with Session(engine) as db:
        svc = GroomingService(
            branch_id=branch_id,
            code=f"SVC-{marker}",
            name=f"Tắm test {marker}",
            category="GROOMING",
            duration_minutes=30,
            price=150000,
            is_active=True,
        )
        db.add(svc)
        db.commit()
        svc_id = svc.id

    res = client.post(
        "/grooming/orders",
        data={
            "branch_id": branch_id,
            "customer_id": customer_id,
            "pet_id": pet_id,
            "assigned_doctor_id": doctor_id,
            "scheduled_at": "",
            "note": "Test grooming",
        },
    )
    assert res.status_code == 302
    with Session(engine) as db:
        order = db.scalar(select(GroomingOrder).where(GroomingOrder.pet_id == pet_id).order_by(GroomingOrder.id.desc()))
        assert order is not None
        order_id = order.id

    res = client.post(
        f"/grooming/orders/{order_id}/items",
        data={"service_id": svc_id, "quantity": 1, "unit_price": 150000, "note": ""},
    )
    assert res.status_code == 302
    res = client.post(f"/grooming/orders/{order_id}/status", data={"status": "DONE"})
    assert res.status_code == 302

    # Phase 4: billing
    res = client.post(
        "/billing/invoices/from-grooming",
        data={"grooming_order_id": order_id, "discount_amount": 10000, "note": ""},
    )
    assert res.status_code == 302

    with Session(engine) as db:
        invoice = db.scalar(select(Invoice).where(Invoice.grooming_order_id == order_id).order_by(Invoice.id.desc()))
        assert invoice is not None
        assert float(invoice.total_amount) > 0
        total = float(invoice.total_amount)
        invoice_id = invoice.id

    res = client.post(f"/billing/invoices/{invoice_id}/payments", data={"amount": total / 2, "note": "đợt 1"})
    assert res.status_code == 302
    res = client.post(f"/billing/invoices/{invoice_id}/payments", data={"amount": total - (total / 2), "note": "đợt 2"})
    assert res.status_code == 302

    with Session(engine) as db:
        invoice = db.get(Invoice, invoice_id)
        assert invoice is not None
        assert invoice.status == "PAID"


def test_billing_loop_stability() -> None:
    client = _login_admin()
    engine = create_engine(DB_URL, future=True)
    with Session(engine) as db:
        branch = db.scalar(select(Branch).order_by(Branch.id.asc()))
        assert branch is not None
        customer = db.scalar(select(Customer).where(Customer.branch_id == branch.id).order_by(Customer.id.asc()))
        assert customer is not None
        branch_id = branch.id
        customer_id = customer.id

    for i in range(8):
        res = client.post(
            "/billing/invoices/manual",
            data={
                "branch_id": branch_id,
                "customer_id": customer_id,
                "pet_id": "",
                "description": f"Loop test {i}",
                "quantity": 1,
                "unit_price": 50000 + i * 1000,
                "discount_amount": 0,
                "note": "",
            },
        )
        assert res.status_code == 302

    with Session(engine) as db:
        invoices = list(db.scalars(select(Invoice).order_by(Invoice.id.desc()).limit(8)).all())
        assert len(invoices) == 8
        for inv in invoices:
            remaining = float(inv.total_amount) - float(inv.paid_amount)
            if remaining <= 0:
                continue
            pay_res = client.post(f"/billing/invoices/{inv.id}/payments", data={"amount": remaining, "note": "full"})
            assert pay_res.status_code == 302

    with Session(engine) as db:
        paid_count = db.scalar(select(func.count(Invoice.id)).where(Invoice.status == "PAID"))
        assert int(paid_count or 0) > 0
