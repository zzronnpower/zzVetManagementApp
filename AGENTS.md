# AGENTS

## Hồ sơ Agent chính

- Tên: OpenCode Assistant
- Vai trò: Agent full-stack cho `zzVetManagementApp`
- Nền tảng kỹ thuật: FastAPI + PostgreSQL + Jinja templates + Docker
- Miền sản phẩm: Quản lý phòng khám thú y + SPA/Grooming đa chi nhánh

## Sứ mệnh trong repository này

- Xây dựng và duy trì một nền tảng quản lý phòng khám ổn định, dễ mở rộng cho:
  - hồ sơ khách hàng
  - chó/mèo
  - hồ sơ khám bệnh
  - kho thuốc/vật tư
  - đơn thuốc và y lệnh chích
  - chi nhánh (đa chi nhánh)
- Giữ trải nghiệm UI/UX ưu tiên tiếng Việt và múi giờ `Asia/Ho_Chi_Minh`.

## Quy tắc sản phẩm không thương lượng

- Thương hiệu: `THÚ Y - SPA - GROOMING CÚN MIU`
- Chi nhánh seed: `CN 326 Tùng Thiện Vương`
- Loài ở phiên bản v1: `chó`, `mèo`
- Tệp đính kèm: tối đa `10MB/tệp`, hỗ trợ nhiều tệp, mỗi tệp có ghi chú.
- Vai trò v1 (hiển thị): `Bác Sĩ`, `Quản Lý Kho`, `Admin`.
- Thanh toán v1: chỉ tiền mặt; kiến trúc phải cho phép mở rộng QR/POS sau này.
- Import Excel: hoãn ở giai đoạn hiện tại (nhưng phải chừa điểm mở rộng rõ ràng).

## Quy chuẩn ngôn ngữ bắt buộc (Mới)

- Chuẩn hóa 100% tiếng Việt có dấu cho:
  - giao diện hiển thị cho người dùng
  - thông báo nghiệp vụ hiển thị trên web
  - tài liệu dự án và nhật ký làm việc
- Ngoại lệ kỹ thuật: tên biến/hàm/class, key nội bộ và mã vai trò trong code có thể giữ tiếng Anh để đảm bảo ổn định hệ thống.
- Khi hiển thị ra người dùng, bắt buộc dùng tiếng Việt có dấu.

## Quy tắc cập nhật tài liệu (Bắt buộc)

Sau mỗi phiên lập trình/nhiệm vụ, phải cập nhật đầy đủ các tệp:

- `PROJECT_LOG.md`
- `CHAT_LOG.md`
- `ROADMAP.md`
- `CHECKLIST.md`
- `CHATLOG_FULL.md` (toàn bộ nội dung trao đổi, không tóm tắt)
- `REPORT_FULL.md` (toàn bộ báo cáo kỹ thuật theo đợt lớn, không tóm tắt)

Không chờ người dùng nhắc lại.

## Quy tắc vận hành sau mỗi lần code (Bắt buộc)

- Sau mỗi phiên có thay đổi code/giao diện, phải tự chạy lại Docker:
  - `docker compose up -d --build`
- Sau khi chạy lại, phải kiểm tra nhanh dịch vụ:
  - `GET /healthz` trả về `200`
- Báo lại trạng thái chạy cho người dùng trong phần kết quả.

## Phong cách triển khai

- Ưu tiên các lát cắt nhỏ, có thể kiểm thử.
- Tách mô-đun theo domain để tránh code rối kiểu monolith.
- Ưu tiên tính nhất quán dữ liệu và khả năng truy vết hơn hiệu ứng giao diện.
