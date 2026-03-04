# zzVetManagementApp

Phần mềm quản lý hệ thống phòng khám thú y đa chi nhánh cho thương hiệu:

`THÚ Y - SPA - GROOMING CÚN MIU`

## Công nghệ sử dụng

- FastAPI + Jinja templates
- PostgreSQL
- Docker Compose

## Chạy local với Docker

```bash
docker compose up -d --build
```

Mở web:

- http://localhost:8002/login

Tài khoản seed:

- `admin / admin123`
- `doctor / doctor123`
- `warehouse / warehouse123`

## Tính năng đã có (Giai đoạn 0-4 hiện tại)

- Đăng nhập session
- Quản lý chi nhánh (Admin)
- Quản lý khách hàng
- Quản lý chó/mèo
- Hồ sơ khám bệnh theo mẫu SOAP-lite
- Đính kèm tệp cho hồ sơ khám (nhiều tệp, mỗi tệp có ghi chú, giới hạn 10MB)
- Quản lý kho thuốc/vật tư theo lô, nhập/xuất kho
- Kê đơn thuốc trong hồ sơ khám và xuất kho tự động theo FEFO
- Đóng/mở đơn thuốc theo vòng đời nghiệp vụ
- Lên lịch y lệnh chích và xác nhận thực hiện/hủy (lưu người thực hiện, thời điểm)
- Quản lý danh mục dịch vụ SPA/Grooming
- Phiếu grooming theo thú cưng với luồng trạng thái vận hành
- Lập hóa đơn từ khám bệnh, grooming hoặc tạo thủ công
- Thu tiền mặt nhiều đợt, tự cập nhật trạng thái hóa đơn

## Kiểm thử

```bash
pytest tests/test_live_flows.py
```

Bộ test tích hợp mô phỏng end-to-end cho Giai đoạn 2, 3, 4 và đã được chạy lặp nhiều vòng để xác nhận ổn định.

## API v1 và Web Admin V2

- API-first mới: `/api/v1`
  - Đăng nhập API: `POST /api/v1/auth/login`
  - Danh sách/CRUD mẫu: branches, customers, pets, inventory items
- Màn hình V2 thử nghiệm (không full reload bảng dữ liệu):
  - `http://localhost:8002/v2`
- Trang báo cáo đầy đủ:
  - `http://localhost:8002/report`
- Trang chatlog đầy đủ:
  - `http://localhost:8002/chatlog-full`

## Lưu ý

- Import Excel được trì hoãn sang giai đoạn sau theo roadmap.
- Thanh toán hiện tại chỉ theo luồng tiền mặt (mở rộng QR/POS ở giai đoạn tiếp theo).
