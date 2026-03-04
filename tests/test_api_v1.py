from __future__ import annotations

from uuid import uuid4

import httpx


BASE_URL = "http://localhost:8002"


def _api_login() -> str:
    with httpx.Client(base_url=BASE_URL, timeout=30.0) as client:
        res = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        assert res.status_code == 200
        data = res.json()
        return data["access_token"]


def test_api_v1_customers_crud_and_search() -> None:
    token = _api_login()
    marker = uuid4().hex[:8]
    headers = {"Authorization": f"Bearer {token}"}

    with httpx.Client(base_url=BASE_URL, timeout=30.0) as client:
        branches = client.get("/api/v1/branches", headers=headers)
        assert branches.status_code == 200
        branch_id = branches.json()["items"][0]["id"]

        created = client.post(
            "/api/v1/customers",
            headers=headers,
            json={
                "branch_id": branch_id,
                "full_name": f"Khách API {marker}",
                "phone": f"0987{int(marker, 16) % 1000000:06d}",
                "email": f"{marker}@api.vn",
                "address": "Địa chỉ API",
                "notes": "test",
            },
        )
        assert created.status_code == 200
        customer_id = created.json()["id"]

        searched = client.get(f"/api/v1/customers?q_name={marker}", headers=headers)
        assert searched.status_code == 200
        assert any(item["id"] == customer_id for item in searched.json()["items"])

        updated = client.put(
            f"/api/v1/customers/{customer_id}",
            headers=headers,
            json={
                "branch_id": branch_id,
                "full_name": f"Khách API cập nhật {marker}",
                "phone": f"0987{int(marker, 16) % 1000000:06d}",
                "email": f"{marker}@api.vn",
                "address": "Địa chỉ API mới",
                "notes": "updated",
            },
        )
        assert updated.status_code == 200

        deleted = client.delete(f"/api/v1/customers/{customer_id}", headers=headers)
        assert deleted.status_code == 200


def test_api_v1_auth_me() -> None:
    token = _api_login()
    headers = {"Authorization": f"Bearer {token}"}
    with httpx.Client(base_url=BASE_URL, timeout=30.0) as client:
        me = client.get("/api/v1/auth/me", headers=headers)
        assert me.status_code == 200
        body = me.json()
        assert body["id"] > 0
        assert body["role"] in {"ADMIN", "DOCTOR", "INVENTORY_MANAGER"}


def test_api_v1_pets_and_inventory_endpoints() -> None:
    token = _api_login()
    marker = uuid4().hex[:8]
    headers = {"Authorization": f"Bearer {token}"}

    with httpx.Client(base_url=BASE_URL, timeout=30.0) as client:
        branches = client.get("/api/v1/branches", headers=headers)
        branch_id = branches.json()["items"][0]["id"]

        customer = client.post(
            "/api/v1/customers",
            headers=headers,
            json={
                "branch_id": branch_id,
                "full_name": f"Chủ nuôi API {marker}",
                "phone": f"0977{int(marker, 16) % 1000000:06d}",
                "email": f"owner-{marker}@api.vn",
                "address": "Địa chỉ test",
                "notes": "",
            },
        )
        assert customer.status_code == 200
        customer_id = customer.json()["id"]

        pet = client.post(
            "/api/v1/pets",
            headers=headers,
            json={
                "branch_id": branch_id,
                "customer_id": customer_id,
                "name": f"Boss API {marker}",
                "species": "cho",
                "breed": "Poodle",
                "sex": "Đực",
                "age_months": 12,
                "weight_kg": 6.5,
                "color": "Nâu",
                "medical_alerts": "",
            },
        )
        assert pet.status_code == 200
        pet_id = pet.json()["id"]

        pet_list = client.get(f"/api/v1/pets?q_name={marker}", headers=headers)
        assert pet_list.status_code == 200
        assert any(item["id"] == pet_id for item in pet_list.json()["items"])

        inv = client.post(
            "/api/v1/inventory/items",
            headers=headers,
            json={
                "branch_id": branch_id,
                "name": f"Thuốc API {marker}",
                "sku": f"API-{marker}",
                "unit": "lọ",
                "reorder_level": 10,
            },
        )
        assert inv.status_code == 200
        item_id = inv.json()["id"]

        inv_list = client.get(f"/api/v1/inventory/items?q_sku={marker}", headers=headers)
        assert inv_list.status_code == 200
        assert any(item["id"] == item_id for item in inv_list.json()["items"])

        client.delete(f"/api/v1/pets/{pet_id}", headers=headers)
        client.delete(f"/api/v1/customers/{customer_id}", headers=headers)
        client.delete(f"/api/v1/inventory/items/{item_id}", headers=headers)


def test_api_v1_encounters_crud_and_empty_branch_query() -> None:
    token = _api_login()
    marker = uuid4().hex[:8]
    headers = {"Authorization": f"Bearer {token}"}

    with httpx.Client(base_url=BASE_URL, timeout=30.0) as client:
        branches = client.get("/api/v1/branches", headers=headers)
        assert branches.status_code == 200
        branch_id = branches.json()["items"][0]["id"]

        customer = client.post(
            "/api/v1/customers",
            headers=headers,
            json={
                "branch_id": branch_id,
                "full_name": f"Chủ API hồ sơ khám {marker}",
                "phone": f"0908{int(marker, 16) % 1000000:06d}",
                "email": f"owner-enc-{marker}@api.vn",
                "address": "Địa chỉ test",
                "notes": "",
            },
        )
        assert customer.status_code == 200
        customer_id = customer.json()["id"]

        pet = client.post(
            "/api/v1/pets",
            headers=headers,
            json={
                "branch_id": branch_id,
                "customer_id": customer_id,
                "name": f"Pet hồ sơ {marker}",
                "species": "cho",
                "breed": "Pug",
                "sex": "Cái",
                "age_months": 20,
                "weight_kg": 7.2,
                "color": "Vàng",
                "medical_alerts": "",
            },
        )
        assert pet.status_code == 200
        pet_id = pet.json()["id"]

        encounter = client.post(
            "/api/v1/encounters",
            headers=headers,
            json={
                "branch_id": branch_id,
                "pet_id": pet_id,
                "doctor_id": None,
                "visit_type": "Khám tổng quát",
                "chief_complaint": f"ho-{marker}",
                "subjective": "S",
                "objective": "O",
                "assessment": "A",
                "plan": "P",
            },
        )
        assert encounter.status_code == 200
        encounter_id = encounter.json()["id"]

        searched = client.get(f"/api/v1/encounters?q_pet_name={marker}", headers=headers)
        assert searched.status_code == 200
        assert any(item["id"] == encounter_id for item in searched.json()["items"])

        updated = client.put(
            f"/api/v1/encounters/{encounter_id}",
            headers=headers,
            json={
                "doctor_id": None,
                "visit_type": "Khám lại",
                "status": "CLOSED",
                "chief_complaint": f"da-cap-nhat-{marker}",
                "subjective": "S2",
                "objective": "O2",
                "assessment": "A2",
                "plan": "P2",
            },
        )
        assert updated.status_code == 200
        assert updated.json()["status"] == "CLOSED"

        assert client.get("/api/v1/customers?q_branch_id=", headers=headers).status_code == 200
        assert client.get("/api/v1/pets?q_branch_id=", headers=headers).status_code == 200
        assert client.get("/api/v1/encounters?q_branch_id=", headers=headers).status_code == 200
        assert client.get("/api/v1/inventory/items?q_branch_id=", headers=headers).status_code == 200

        deleted = client.delete(f"/api/v1/encounters/{encounter_id}", headers=headers)
        assert deleted.status_code == 200
        client.delete(f"/api/v1/pets/{pet_id}", headers=headers)
        client.delete(f"/api/v1/customers/{customer_id}", headers=headers)


def test_api_v1_grooming_and_billing_flow() -> None:
    token = _api_login()
    marker = uuid4().hex[:8]
    headers = {"Authorization": f"Bearer {token}"}

    with httpx.Client(base_url=BASE_URL, timeout=30.0) as client:
        branches = client.get("/api/v1/branches", headers=headers)
        assert branches.status_code == 200
        branch_id = branches.json()["items"][0]["id"]

        customer = client.post(
            "/api/v1/customers",
            headers=headers,
            json={
                "branch_id": branch_id,
                "full_name": f"Khách groom {marker}",
                "phone": f"0911{int(marker, 16) % 1000000:06d}",
                "email": f"groom-{marker}@api.vn",
                "address": "Địa chỉ groom",
                "notes": "",
            },
        )
        assert customer.status_code == 200
        customer_id = customer.json()["id"]

        pet = client.post(
            "/api/v1/pets",
            headers=headers,
            json={
                "branch_id": branch_id,
                "customer_id": customer_id,
                "name": f"Pet groom {marker}",
                "species": "meo",
                "breed": "ALN",
                "sex": "Cái",
                "age_months": 10,
                "weight_kg": 3.2,
                "color": "Xám",
                "medical_alerts": "",
            },
        )
        assert pet.status_code == 200
        pet_id = pet.json()["id"]

        service = client.post(
            "/api/v1/grooming/services",
            headers=headers,
            json={
                "branch_id": branch_id,
                "code": f"GM-{marker}",
                "name": f"Tắm gội {marker}",
                "category": "GROOMING",
                "duration_minutes": 45,
                "price": 150000,
            },
        )
        assert service.status_code == 200
        service_id = service.json()["id"]

        order = client.post(
            "/api/v1/grooming/orders",
            headers=headers,
            json={
                "branch_id": branch_id,
                "customer_id": customer_id,
                "pet_id": pet_id,
                "assigned_doctor_id": None,
                "scheduled_at": None,
                "note": "",
            },
        )
        assert order.status_code == 200
        order_id = order.json()["id"]

        added_item = client.post(
            f"/api/v1/grooming/orders/{order_id}/items",
            headers=headers,
            json={
                "service_id": service_id,
                "quantity": 1,
                "unit_price": 150000,
                "note": "",
            },
        )
        assert added_item.status_code == 200

        done = client.put(
            f"/api/v1/grooming/orders/{order_id}/status",
            headers=headers,
            json={"status": "DONE"},
        )
        assert done.status_code == 200

        invoice = client.post(
            "/api/v1/billing/invoices/from-grooming",
            headers=headers,
            json={
                "grooming_order_id": order_id,
                "discount_amount": 0,
                "note": "",
            },
        )
        assert invoice.status_code == 200
        invoice_id = invoice.json()["id"]
        total_amount = float(invoice.json()["total_amount"])
        assert total_amount > 0

        paid = client.post(
            f"/api/v1/billing/invoices/{invoice_id}/payments",
            headers=headers,
            json={"amount": total_amount, "note": "Thu đủ"},
        )
        assert paid.status_code == 200
        assert paid.json()["status"] == "PAID"

        invoices = client.get(f"/api/v1/billing/invoices?q_invoice_id={invoice_id}", headers=headers)
        assert invoices.status_code == 200
        assert any(item["id"] == invoice_id for item in invoices.json()["items"])

        client.delete(f"/api/v1/grooming/services/{service_id}", headers=headers)


def test_api_v1_manual_invoice_and_cancel() -> None:
    token = _api_login()
    marker = uuid4().hex[:8]
    headers = {"Authorization": f"Bearer {token}"}

    with httpx.Client(base_url=BASE_URL, timeout=30.0) as client:
        branches = client.get("/api/v1/branches", headers=headers)
        assert branches.status_code == 200
        branch_id = branches.json()["items"][0]["id"]

        customer = client.post(
            "/api/v1/customers",
            headers=headers,
            json={
                "branch_id": branch_id,
                "full_name": f"Khách manual {marker}",
                "phone": f"0933{int(marker, 16) % 1000000:06d}",
                "email": f"manual-{marker}@api.vn",
                "address": "Địa chỉ manual",
                "notes": "",
            },
        )
        assert customer.status_code == 200
        customer_id = customer.json()["id"]

        invoice = client.post(
            "/api/v1/billing/invoices/manual",
            headers=headers,
            json={
                "branch_id": branch_id,
                "customer_id": customer_id,
                "pet_id": None,
                "description": f"Dịch vụ test {marker}",
                "quantity": 1,
                "unit_price": 80000,
                "discount_amount": 0,
                "note": "",
            },
        )
        assert invoice.status_code == 200
        invoice_id = invoice.json()["id"]

        cancelled = client.post(f"/api/v1/billing/invoices/{invoice_id}/cancel", headers=headers)
        assert cancelled.status_code == 200
        assert cancelled.json()["status"] == "CANCELLED"

        client.delete(f"/api/v1/customers/{customer_id}", headers=headers)


def test_api_v1_invoice_from_encounter_and_block_overpay() -> None:
    token = _api_login()
    marker = uuid4().hex[:8]
    headers = {"Authorization": f"Bearer {token}"}

    with httpx.Client(base_url=BASE_URL, timeout=30.0) as client:
        branches = client.get("/api/v1/branches", headers=headers)
        assert branches.status_code == 200
        branch_id = branches.json()["items"][0]["id"]

        customer = client.post(
            "/api/v1/customers",
            headers=headers,
            json={
                "branch_id": branch_id,
                "full_name": f"Khách encounter {marker}",
                "phone": f"0966{int(marker, 16) % 1000000:06d}",
                "email": f"enc-{marker}@api.vn",
                "address": "Địa chỉ encounter",
                "notes": "",
            },
        )
        assert customer.status_code == 200
        customer_id = customer.json()["id"]

        pet = client.post(
            "/api/v1/pets",
            headers=headers,
            json={
                "branch_id": branch_id,
                "customer_id": customer_id,
                "name": f"Pet encounter {marker}",
                "species": "cho",
                "breed": "Poodle",
                "sex": "Đực",
                "age_months": 18,
                "weight_kg": 5.8,
                "color": "Trắng",
                "medical_alerts": "",
            },
        )
        assert pet.status_code == 200
        pet_id = pet.json()["id"]

        encounter = client.post(
            "/api/v1/encounters",
            headers=headers,
            json={
                "branch_id": branch_id,
                "pet_id": pet_id,
                "doctor_id": None,
                "visit_type": "Khám kiểm tra",
                "chief_complaint": "",
                "subjective": "",
                "objective": "",
                "assessment": "",
                "plan": "",
            },
        )
        assert encounter.status_code == 200
        encounter_id = encounter.json()["id"]

        invoice = client.post(
            "/api/v1/billing/invoices/from-encounter",
            headers=headers,
            json={"encounter_id": encounter_id, "discount_amount": 0, "note": ""},
        )
        assert invoice.status_code == 200
        invoice_id = invoice.json()["id"]
        total_amount = float(invoice.json()["total_amount"])
        assert total_amount > 0

        overpay = client.post(
            f"/api/v1/billing/invoices/{invoice_id}/payments",
            headers=headers,
            json={"amount": total_amount + 1, "note": "quá tiền"},
        )
        assert overpay.status_code == 400


def test_api_v1_treatment_and_attachment_flow() -> None:
    token = _api_login()
    marker = uuid4().hex[:8]
    headers = {"Authorization": f"Bearer {token}"}

    with httpx.Client(base_url=BASE_URL, timeout=30.0) as client:
        branch_id = client.get("/api/v1/branches", headers=headers).json()["items"][0]["id"]

        customer = client.post(
            "/api/v1/customers",
            headers=headers,
            json={
                "branch_id": branch_id,
                "full_name": f"Khách điều trị {marker}",
                "phone": f"0955{int(marker, 16) % 1000000:06d}",
                "email": f"tx-{marker}@api.vn",
                "address": "Địa chỉ điều trị",
                "notes": "",
            },
        )
        assert customer.status_code == 200
        customer_id = customer.json()["id"]

        pet = client.post(
            "/api/v1/pets",
            headers=headers,
            json={
                "branch_id": branch_id,
                "customer_id": customer_id,
                "name": f"Pet điều trị {marker}",
                "species": "cho",
                "breed": "Pug",
                "sex": "Đực",
                "age_months": 16,
                "weight_kg": 7.0,
                "color": "Nâu",
                "medical_alerts": "",
            },
        )
        assert pet.status_code == 200
        pet_id = pet.json()["id"]

        inv = client.post(
            "/api/v1/inventory/items",
            headers=headers,
            json={
                "branch_id": branch_id,
                "name": f"Thuốc điều trị {marker}",
                "sku": f"TX-{marker}",
                "unit": "viên",
                "reorder_level": 0,
            },
        )
        assert inv.status_code == 200
        item_id = inv.json()["id"]

        encounter = client.post(
            "/api/v1/encounters",
            headers=headers,
            json={
                "branch_id": branch_id,
                "pet_id": pet_id,
                "doctor_id": None,
                "visit_type": "Khám da liễu",
                "chief_complaint": "",
                "subjective": "",
                "objective": "",
                "assessment": "",
                "plan": "",
            },
        )
        assert encounter.status_code == 200
        encounter_id = encounter.json()["id"]

        rx_added = client.post(
            f"/api/v1/encounters/{encounter_id}/prescriptions/items",
            headers=headers,
            json={
                "inventory_item_id": item_id,
                "dosage": "1 viên",
                "frequency": "2 lần/ngày",
                "duration_days": 5,
                "quantity": 10,
                "note": "",
            },
        )
        assert rx_added.status_code == 200

        rx_list = client.get(f"/api/v1/encounters/{encounter_id}/prescriptions/items", headers=headers)
        assert rx_list.status_code == 200
        assert any(i["inventory_item_id"] == item_id for i in rx_list.json()["items"])

        inj = client.post(
            f"/api/v1/encounters/{encounter_id}/injections",
            headers=headers,
            json={"inventory_item_id": item_id, "scheduled_at": None, "note": "Theo dõi"},
        )
        assert inj.status_code == 200
        injection_id = inj.json()["id"]

        performed = client.post(
            f"/api/v1/injections/{injection_id}/perform",
            headers=headers,
            json={"performed_quantity": 0, "note": "Đã thực hiện"},
        )
        assert performed.status_code == 200
        assert performed.json()["status"] == "DONE"

        files = {"file": ("test-api.txt", b"du lieu tep api", "text/plain")}
        uploaded = client.post(
            f"/api/v1/encounters/{encounter_id}/attachments",
            headers=headers,
            data={"note": "tep test"},
            files=files,
        )
        assert uploaded.status_code == 200
        attachment_id = uploaded.json()["id"]

        att_list = client.get(f"/api/v1/encounters/{encounter_id}/attachments", headers=headers)
        assert att_list.status_code == 200
        assert any(i["id"] == attachment_id for i in att_list.json()["items"])

        deleted = client.delete(f"/api/v1/attachments/{attachment_id}", headers=headers)
        assert deleted.status_code == 200

        client.delete(f"/api/v1/inventory/items/{item_id}", headers=headers)
        client.delete(f"/api/v1/customers/{customer_id}", headers=headers)


def test_api_v1_inventory_batches_and_issue_flow() -> None:
    token = _api_login()
    marker = uuid4().hex[:8]
    headers = {"Authorization": f"Bearer {token}"}

    with httpx.Client(base_url=BASE_URL, timeout=30.0) as client:
        branch_id = client.get("/api/v1/branches", headers=headers).json()["items"][0]["id"]

        item = client.post(
            "/api/v1/inventory/items",
            headers=headers,
            json={
                "branch_id": branch_id,
                "name": f"Item kho {marker}",
                "sku": f"BATCH-{marker}",
                "unit": "viên",
                "reorder_level": 0,
            },
        )
        assert item.status_code == 200
        item_id = item.json()["id"]

        received = client.post(
            "/api/v1/inventory/batches",
            headers=headers,
            json={
                "item_id": item_id,
                "batch_code": f"LO-{marker}",
                "expiry_date": None,
                "quantity_on_hand": 20,
                "cost_price": 5000,
                "note": "Nhập kho test",
            },
        )
        assert received.status_code == 200
        batch_id = received.json()["id"]

        batches = client.get(f"/api/v1/inventory/batches?q_batch_code={marker}", headers=headers)
        assert batches.status_code == 200
        assert any(i["id"] == batch_id for i in batches.json()["items"])

        issued = client.post(
            "/api/v1/inventory/txns/issue",
            headers=headers,
            json={"batch_id": batch_id, "quantity": 3, "note": "Xuất test"},
        )
        assert issued.status_code == 200

        txns = client.get("/api/v1/inventory/txns?q_txn_type=OUT", headers=headers)
        assert txns.status_code == 200
        assert any(int(i["batch_id"] or 0) == batch_id for i in txns.json()["items"])

        client.delete(f"/api/v1/inventory/items/{item_id}", headers=headers)
