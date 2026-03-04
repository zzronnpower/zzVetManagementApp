# KIẾN TRÚC MỤC TIÊU

## Mục tiêu

- API-first để frontend không phụ thuộc render server.
- UI mượt: filter/pagination/sort không reload toàn trang.
- Tách lớp rõ: router -> service -> repository -> model.

## Thành phần

- Backend hiện tại: `app/` (SSR + nghiệp vụ đầy đủ).
- Backend API mới: `backend_api/` (`/api/v1`) cho auth + CRUD + filter + pagination.
- Frontend thử nghiệm v2: `app/templates/v2.html` + `app/static/v2.js` (không full reload).

## Chuẩn API v1

- Endpoint prefix: `/api/v1`
- Auth: `POST /api/v1/auth/login` trả JWT access/refresh
- Danh sách trả về chuẩn:
  - `items`
  - `page`
  - `page_size`
  - `total`
  - `total_pages`

## Bảo mật

- JWT Bearer cho API.
- RBAC theo vai trò và chi nhánh.

## Lộ trình tiếp theo

1. Mở rộng API v1 cho encounters/grooming/billing/inventory txns.
2. Tạo frontend `web-admin` riêng (Next.js).
3. Cắt dần khỏi SSR cũ sau khi đủ tính năng.
