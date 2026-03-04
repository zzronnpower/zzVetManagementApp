# BLUEPRINT TRIỂN KHAI 3 PHASE

## Phase 1 - Foundation

- Dựng API v1 với JWT auth.
- Chuẩn hóa schema phân trang/filter.
- Giữ tương thích DB hiện có.

## Phase 2 - API nghiệp vụ

- CRUD + search + pagination cho:
  - branches
  - customers
  - pets
  - inventory items
- Áp dụng branch scope theo role.

## Phase 3 - Frontend mới mượt

- Trang `Web Admin V2` dùng fetch API, không reload toàn trang.
- Tìm kiếm và phân trang khách hàng theo thời gian thực.

## Test bắt buộc

- `tests/test_live_flows.py`
- `tests/test_api_v1.py`
- Loop chạy nhiều vòng, đảm bảo không flaky.
